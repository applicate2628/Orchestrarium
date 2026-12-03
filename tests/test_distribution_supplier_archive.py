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
from build import archive_committed_source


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
