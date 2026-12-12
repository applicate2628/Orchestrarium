"""The acquisition inventory binds a whole Git blob without retaining its body."""
import asyncio
import contextlib
import hashlib
import importlib.util
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCANNER = ROOT / "scripts/universal-hooks/scripts/check-publication-safety.py"
spec = importlib.util.spec_from_file_location("_orche_inventory_test_scanner", SCANNER)
scanner = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = scanner
spec.loader.exec_module(scanner)


class StreamedBlobInventoryTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which("git"), "native Git")
    def test_blob_inventory_verifies_all_raw_bytes_and_keeps_the_following_frame(self):
        with tempfile.TemporaryDirectory() as root:
            for fmt in (scanner._SHA1_OBJECT_FORMAT, scanner._SHA256_OBJECT_FORMAT):
                with self.subTest(format=fmt.name):
                    repo = Path(root) / fmt.name
                    subprocess.run(["git", "init", "-q", "--template=",
                                    "--object-format=" + fmt.name, str(repo)], check=True)
                    with contextlib.chdir(repo):
                        chunk = b"a" * 65536
                        size = len(chunk) * 1024 + 1
                        expected_raw = hashlib.sha256()
                        with subprocess.Popen(["git", "hash-object", "-w", "--stdin"],
                                              stdin=subprocess.PIPE, stdout=subprocess.PIPE) as git:
                            for _ in range(1024):
                                git.stdin.write(chunk)
                                expected_raw.update(chunk)
                            git.stdin.write(b"\0")
                            git.stdin.close()
                            expected_raw.update(b"\0")
                            oid = git.stdout.read().decode("ascii").strip()
                            self.assertEqual(git.wait(), 0)
                        following = subprocess.check_output(
                            ["git", "hash-object", "-w", "--stdin"], input=b"following").decode().strip()

                        async def check():
                            reader = scanner._AsyncGitObjectReader(buffered=True)
                            self.assertIsNone(await reader.start())
                            try:
                                reader.plan_acquisition(((oid, None), (following, "blob")))
                                with patch.object(scanner, "BytesIO", side_effect=AssertionError("body buffer")):
                                    result = await reader.read(oid, None, blob_index_format=fmt)
                                self.assertIsInstance(result, scanner._VerifiedBlobInventory)
                                self.assertEqual((result.returned_oid, result.size,
                                                  result.content_sha256, result.binary),
                                                 (oid, size, expected_raw.digest(), True))
                                self.assertFalse(hasattr(result, "raw"))
                                next_frame = await reader.read(following, "blob")
                                self.assertEqual(next_frame.raw, b"following")
                                reader.finish_acquisition()
                            finally:
                                self.assertIsNone(await scanner._finalize_reader(reader))
                        asyncio.run(check())

    def test_nonstock_reader_cannot_substitute_an_inventory_for_verified_bytes(self):
        oid = "0" * 40

        class Reader:
            async def read(self, object_id, expected_type, *, scan_deadline):
                return scanner._VerifiedBlobInventory(object_id, 0, bytes(32), False)

        class WrappedReader(scanner._AsyncGitObjectReader):
            async def read(self, object_id, expected_type, **options):
                return scanner._VerifiedBlobInventory(object_id, 0, bytes(32), False)

        async def check(factory):
            owned = scanner._HistoryProcesses(factory(), factory)
            return await owned.read(oid, None, blob_index_format=scanner._SHA1_OBJECT_FORMAT)

        for factory in (Reader, WrappedReader):
            with self.subTest(transport=factory.__name__):
                result = asyncio.run(check(factory))
                self.assertIsInstance(result, scanner.Refusal)
                self.assertEqual(result.reason, "object-content-identity")

    def test_malformed_inventory_frame_never_returns_binding(self):
        good = b"original"
        oid = hashlib.sha1(b"blob 8\0" + good).hexdigest()
        header = (oid + " blob 8\n").encode("ascii")
        class Sink:
            def write(self, data):
                pass
            async def drain(self):
                pass

        async def read(wire):
            output = asyncio.StreamReader()
            output.feed_data(wire)
            output.feed_eof()
            reader = scanner._AsyncGitObjectReader()
            reader._state = scanner.ReaderState.ACTIVE
            reader._process = type("OneStream", (), {"stdout": output, "stdin": Sink()})()
            with patch.object(scanner, "_READ_CHUNK_BYTES", 3):
                result = await reader.read(oid, None, blob_index_format=scanner._SHA1_OBJECT_FORMAT)
            self.assertIsInstance(result, scanner.Refusal)
            self.assertTrue(reader._poisoned)
            return result.reason

        for data, delimiter, reason in ((b"altered!", b"\n", "object-content-identity"),
                                        (good, b"x", "record-delimiter"),
                                        (good[:-1], b"", "short-read")):
            with self.subTest(reason=reason):
                self.assertEqual(asyncio.run(read(header + data + delimiter)), reason)


if __name__ == "__main__":
    unittest.main()
