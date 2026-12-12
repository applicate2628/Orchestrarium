"""A per-path classifier can borrow only the exact bytes verified by its Git pipe owner."""
import asyncio
import contextlib
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCANNER = ROOT / "scripts/universal-hooks/scripts/check-publication-safety.py"
spec = importlib.util.spec_from_file_location("_orche_raw_stage_test_scanner", SCANNER)
scanner = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = scanner
spec.loader.exec_module(scanner)
GIT = shutil.which("git")


class RawBlobStageTests(unittest.TestCase):
    @unittest.skipUnless(GIT, "native Git")
    def test_stage_binds_large_and_empty_git_blobs_without_a_body_buffer(self):
        with tempfile.TemporaryDirectory() as root:
            for fmt in (scanner._SHA1_OBJECT_FORMAT, scanner._SHA256_OBJECT_FORMAT):
                with self.subTest(format=fmt.name):
                    repo = Path(root) / fmt.name
                    scratch = Path(root) / (fmt.name + "-scratch")
                    scratch.mkdir()
                    subprocess.run([GIT, "init", "-q", "--template=",
                                    "--object-format=" + fmt.name, str(repo)], check=True)
                    with contextlib.chdir(repo):
                        chunk = b"a" * 65536
                        end = b"\xff\r\n\0"
                        expected_raw = hashlib.sha256()
                        with subprocess.Popen([GIT, "hash-object", "-w", "--stdin"],
                                              stdin=subprocess.PIPE, stdout=subprocess.PIPE) as git:
                            for _ in range(1024):
                                git.stdin.write(chunk)
                                expected_raw.update(chunk)
                            git.stdin.write(end)
                            git.stdin.close()
                            expected_raw.update(end)
                            oid = git.stdout.read().decode("ascii").strip()
                            self.assertEqual(git.wait(), 0)
                        empty = subprocess.check_output(
                            [GIT, "hash-object", "-w", "--stdin"], input=b"",
                        ).decode("ascii").strip()

                        async def check():
                            reader = scanner._AsyncGitObjectReader(buffered=True)
                            self.assertIsNone(await reader.start())
                            try:
                                async with scanner._HistoryProcesses(reader, type(reader)) as owner:
                                    with patch.object(scanner, "BytesIO", side_effect=AssertionError("body buffer")):
                                        async with owner.read_blob_stage(
                                            oid, object_format=fmt, scratch_root=scratch,
                                        ) as stage:
                                            self.assertNotIsInstance(stage, scanner.Refusal)
                                            self.assertEqual((stage.returned_oid, stage.size,
                                                              stage.content_sha256, stage.binary),
                                                             (oid, len(chunk) * 1024 + len(end),
                                                              expected_raw.digest(), True))
                                            self.assertEqual(stage.object_type, "blob")
                                            self.assertFalse(hasattr(stage, "path"))
                                            self.assertFalse(hasattr(stage, "raw"))
                                            if os.name == "nt":
                                                names = list(scratch.iterdir())
                                                self.assertEqual(len(names), 1)
                                                with self.assertRaises(PermissionError):
                                                    os.close(os.open(names[0], os.O_RDONLY | os.O_BINARY))
                                            else:
                                                self.assertEqual(list(scratch.iterdir()), [])
                                            with stage.open_view() as raw:
                                                self.assertFalse(raw.writable())
                                                with self.assertRaises(io.UnsupportedOperation):
                                                    raw.write(b"x")
                                                actual = hashlib.sha256()
                                                for data in iter(lambda: raw.read(len(chunk)), b""):
                                                    actual.update(data)
                                                self.assertEqual(actual.digest(), expected_raw.digest())
                                                self.assertEqual(raw.seek(-len(end), os.SEEK_END),
                                                                 stage.size - len(end))
                                                outer_offset = raw.tell()
                                                with stage.open_view() as inner:
                                                    self.assertEqual(inner.read(2), b"aa")
                                                    self.assertEqual(inner.tell(), 2)
                                                self.assertEqual(raw.tell(), outer_offset)
                                                self.assertEqual(raw.read(len(end)), end)
                                            with stage.open_view() as raw:
                                                self.assertEqual(raw.tell(), 0)
                                                self.assertEqual(raw.read(5), b"aaaaa")
                                            await owner.suspend()
                                            borrowed = stage.open_view()
                                            cursor = borrowed.__enter__()
                                        try:
                                            with self.assertRaises(ValueError):
                                                cursor.read(1)
                                        finally:
                                            borrowed.__exit__(None, None, None)
                                        self.assertEqual(list(scratch.iterdir()), [])
                                        async with owner.read_blob_stage(
                                            empty, object_format=fmt, scratch_root=scratch,
                                        ) as stage:
                                            self.assertNotIsInstance(stage, scanner.Refusal)
                                            self.assertEqual((stage.size, stage.binary), (0, False))
                                            self.assertEqual(stage.content_sha256, hashlib.sha256(b"").digest())
                                            with stage.open_view() as raw:
                                                self.assertEqual(raw.read(1), b"")
                                    self.assertEqual(list(scratch.iterdir()), [])
                            finally:
                                self.assertIsNone(await scanner._finalize_reader(reader))
                        asyncio.run(check())

    def test_frame_and_storage_errors_never_present_a_partial_stage(self):
        good = b"original"
        oid = hashlib.sha1(b"blob 8\0" + good).hexdigest()
        header = (oid + " blob 8\n").encode("ascii")

        class Sink:
            def write(self, data):
                pass

            async def drain(self):
                pass

        async def read(scratch, wire, failure):
            source = asyncio.StreamReader()
            source.feed_data(wire)
            source.feed_eof()
            reader = scanner._AsyncGitObjectReader()
            reader._state = scanner.ReaderState.ACTIVE
            reader._process = type("Fixture", (), {"stdout": source, "stdin": Sink()})()
            owner = scanner._HistoryProcesses(reader, type(reader))
            storage = (patch.object(scanner, "_write_raw_stage_chunk", side_effect=OSError("fixture"))
                       if failure == "blob-stage-storage" else contextlib.nullcontext())
            with storage, patch.object(scanner, "_READ_CHUNK_BYTES", 3):
                async with owner.read_blob_stage(
                    oid, object_format=scanner._SHA1_OBJECT_FORMAT, scratch_root=scratch,
                ) as result:
                    self.assertIsInstance(result, scanner.Refusal)
                    self.assertEqual(result.reason, failure)
            self.assertEqual(list(scratch.iterdir()), [])
            self.assertEqual((await reader.read(oid, "blob")).reason, "reader-state")

        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch)
            for data, delimiter, failure in ((b"altered!", b"\n", "object-content-identity"),
                                             (good, b"x", "record-delimiter"),
                                             (good[:-1], b"", "short-read"),
                                             (good, b"\n", "blob-stage-storage")):
                with self.subTest(failure=failure):
                    asyncio.run(read(root, header + data + delimiter, failure))

    def test_missing_owner_scratch_never_falls_back_and_does_not_consume_the_pipe(self):
        reader = scanner._AsyncGitObjectReader()
        owner = scanner._HistoryProcesses(reader, type(reader))

        async def check():
            with patch.object(scanner.tempfile, "gettempdir", side_effect=AssertionError("fallback")):
                async with owner.read_blob_stage(
                    "0" * 40, object_format=scanner._SHA1_OBJECT_FORMAT,
                    scratch_root=Path("relative-unadmitted"),
                ) as result:
                    self.assertIsInstance(result, scanner.Refusal)
                    self.assertEqual(result.reason, "blob-stage-storage")
            self.assertIs(reader.state, scanner.ReaderState.CREATED)

        asyncio.run(check())

    def test_stage_cursor_handles_short_storage_writes_without_skipping(self):
        captured = bytearray()

        class Storage:
            def write(self, piece):
                captured.extend(piece[:2])
                return min(2, len(piece))

        scanner._write_raw_stage_chunk(Storage(), b"abc\0def")
        self.assertEqual(captured, b"abc\0def")


    def test_same_size_wrong_storage_bytes_never_reach_a_held_view(self):
        raw = b"small fixture"
        oid = hashlib.sha1(b"blob 13\0" + raw).hexdigest()
        frame = (oid + " blob 13\n").encode("ascii") + raw + b"\n"

        class Sink:
            def write(self, data):
                pass

            async def drain(self):
                pass

        async def check(root):
            pipe = asyncio.StreamReader()
            pipe.feed_data(frame)
            pipe.feed_eof()
            reader = scanner._AsyncGitObjectReader()
            reader._state = scanner.ReaderState.ACTIVE
            reader._process = type("Fixture", (), {"stdin": Sink(), "stdout": pipe})()
            owner = scanner._HistoryProcesses(reader, type(reader))
            with patch.object(scanner, "_write_raw_stage_chunk", side_effect=lambda file, chunk: file.write(b"?" * len(chunk))):
                async with owner.read_blob_stage(
                    oid, object_format=scanner._SHA1_OBJECT_FORMAT, scratch_root=root,
                ) as result:
                    self.assertIsInstance(result, scanner.Refusal)
                    self.assertEqual(result.reason, "blob-stage-content-identity")
            self.assertEqual(list(root.iterdir()), [])

        with tempfile.TemporaryDirectory() as leaf:
            asyncio.run(check(Path(leaf)))


if __name__ == "__main__":
    unittest.main()
