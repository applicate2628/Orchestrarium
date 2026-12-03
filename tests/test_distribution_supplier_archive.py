"""Native Git receipt tests for producer source admission."""
import io
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile
import unittest

DIST = Path(__file__).resolve().parents[1] / "scripts" / "distribution"
sys.path.insert(0, str(DIST))
from build import archive_committed_source, _check_portable_archive_paths


class SupplierArchiveTest(unittest.TestCase):
    def test_commit_export_ignores_machine_state_but_keeps_committed_attributes(self):
        with tempfile.TemporaryDirectory(dir=DIST.parents[1]) as tmp:
            root = Path(tmp)
            repo = root / "repo"
            repo.mkdir()

            def git(*args):
                return subprocess.check_output(["git", "-C", str(repo), *args])

            git("init", "-q", "--template=")
            git("config", "user.name", "Archive Test")
            git("config", "user.email", "archive@example.invalid")
            git("config", "core.autocrlf", "false")
            (repo / "normal.txt").write_bytes(b"original\n")
            (repo / "explicit.txt").write_bytes(b"explicit\n")
            (repo / "excluded.txt").write_bytes(b"excluded\n")
            (repo / ".gitattributes").write_bytes(
                b"explicit.txt text eol=crlf\nexcluded.txt export-ignore\n")
            git("add", "--", ".gitattributes", "normal.txt", "explicit.txt", "excluded.txt")
            git("commit", "-qm", "Create source")
            commit = git("rev-parse", "HEAD").decode().strip()
            first = root / "first.tar"
            archive_committed_source(repo, commit, first)
            (repo / "normal.txt").write_bytes(b"dirty\r\n")
            (repo / "untracked.txt").write_bytes(b"untracked\n")
            git("config", "core.autocrlf", "true")
            (repo / ".git" / "info").mkdir(exist_ok=True)
            (repo / ".git" / "info" / "attributes").write_bytes(b"normal.txt export-ignore\n")
            second = root / "second.tar"
            archive_committed_source(repo, commit, second)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            with tarfile.open(fileobj=io.BytesIO(first.read_bytes())) as archive:
                self.assertEqual(archive.extractfile("normal.txt").read(), b"original\n")
                self.assertEqual(archive.extractfile("explicit.txt").read(), b"explicit\r\n")
                self.assertNotIn("excluded.txt", archive.getnames())
                self.assertNotIn("untracked.txt", archive.getnames())
            with self.assertRaises((ValueError, FileExistsError)):
                archive_committed_source(repo, commit, second)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            with self.assertRaises(ValueError):
                archive_committed_source(repo, "HEAD", root / "ref.tar")
            with self.assertRaises((ValueError, subprocess.CalledProcessError)):
                archive_committed_source(repo, "0" * len(commit), root / "missing.tar")
            self.assertFalse((root / "missing.tar").exists())

    def test_sha256_source_requires_full_storage_id(self):
        with tempfile.TemporaryDirectory(dir=DIST.parents[1]) as tmp:
            root = Path(tmp)
            repo = root / "repo"
            repo.mkdir()
            git = lambda *args: subprocess.check_output(["git", "-C", str(repo), *args])
            git("init", "-q", "--template=", "--object-format=sha256")
            (repo / "source.txt").write_bytes(b"source\n")
            git("add", "--", "source.txt")
            git("-c", "user.name=Archive Test", "-c", "user.email=archive@example.invalid",
                "commit", "--allow-empty", "-qm", "Create SHA-256 source")
            oid = git("rev-parse", "HEAD").decode().strip()
            self.assertEqual(len(oid), 64)
            archive_committed_source(repo, oid, root / "full.tar")
            with self.assertRaisesRegex(ValueError, "storage format"):
                archive_committed_source(repo, oid[:40], root / "abbrev.tar")
            self.assertFalse((root / "abbrev.tar").exists())

    def test_only_exported_format_substitutions_are_refused(self):
        with tempfile.TemporaryDirectory(dir=DIST.parents[1]) as tmp:
            root = Path(tmp)
            repo = root / "repo"
            repo.mkdir()
            git = lambda *args: subprocess.check_output(["git", "-C", str(repo), *args])
            git("init", "-q", "--template=")
            (repo / "subst.txt").write_bytes(b"$Format:%ar %h$\n")
            def save(attributes):
                (repo / ".gitattributes").write_bytes(attributes)
                git("add", "--", ".gitattributes", "subst.txt")
                git("-c", "user.name=Archive Test", "-c", "user.email=archive@example.invalid",
                    "commit", "-qm", "Update archive attributes")
                return git("rev-parse", "HEAD").decode().strip()
            ignored = save(b"subst.txt export-subst export-ignore\n")
            archive_committed_source(repo, ignored, root / "ignored.tar")
            active = save(b"subst.txt export-subst\n")
            with self.assertRaisesRegex(ValueError, "export-subst"):
                archive_committed_source(repo, active, root / "active.tar")
            self.assertFalse((root / "active.tar").exists())

    def test_windows_case_collision_is_refused_before_extraction(self):
        with io.BytesIO() as stream:
            with tarfile.open(fileobj=stream, mode="w:") as produced:
                for path in ("Content/first.txt", "content/second.txt"):
                    member = tarfile.TarInfo(path)
                    produced.addfile(member)
            stream.seek(0)
            with tarfile.open(fileobj=stream) as produced:
                with self.assertRaisesRegex(ValueError, "collide on Windows"):
                    _check_portable_archive_paths(produced)

    def test_macos_normalizes_aliases_but_admits_distinct_paths(self):
        def check(paths):
            with io.BytesIO() as stream:
                with tarfile.open(fileobj=stream, mode="w:") as produced:
                    for path in paths:
                        produced.addfile(tarfile.TarInfo(path))
                stream.seek(0)
                with tarfile.open(fileobj=stream) as produced:
                    return _check_portable_archive_paths(produced, windows=False, macos=True)

        with self.assertRaisesRegex(ValueError, "collide on macOS"):
            check(("Caf\u00e9/first.txt", "Cafe\u0301/second.txt"))
        with self.assertRaisesRegex(ValueError, "collide on macOS"):
            check(("Content/first.txt", "content/second.txt"))
        self.assertEqual(check(("Caf\u00e9/first.txt", "Other/second.txt")),
                         {"Caf\u00e9", "Caf\u00e9/first.txt", "Other", "Other/second.txt"})

    def test_windows_console_aliases_are_refused(self):
        for path in ("CONIN$", "data/ConOut$.txt"):
            with self.subTest(path=path), io.BytesIO() as stream:
                with tarfile.open(fileobj=stream, mode="w:") as produced:
                    produced.addfile(tarfile.TarInfo(path))
                stream.seek(0)
                with tarfile.open(fileobj=stream) as produced:
                    with self.assertRaisesRegex(ValueError, "nonportable Windows"):
                        _check_portable_archive_paths(produced)
