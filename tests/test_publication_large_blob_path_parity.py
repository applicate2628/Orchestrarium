"""An alias or storage boundary changes neither detector evidence nor coverage."""
from contextlib import contextmanager
from pathlib import Path
import unittest
from unittest.mock import patch

import pytest
import test_publication_native_effects as native


@pytest.mark.usefixtures("isolated_standalone_review_modules")
class TestHeldBlobAliases(unittest.TestCase):
    object_format = "sha1"
    setUp = native.TestNativePublicationEffects.setUp
    git = native.TestNativePublicationEffects.git
    in_root = native.TestNativePublicationEffects.in_root
    payload = native.TestNativePublicationEffects.payload

    def test_held_aliases_preserve_exact_history_and_findings(self):
        mod = self.module
        scratch = self.root.parent / "isolated-stage"
        scratch.mkdir()
        uses = []
        @contextmanager
        def owner():
            uses.append("enter")
            try:
                yield scratch
            finally:
                self.assertEqual(list(scratch.iterdir()), [])
                uses.append("exit")

        def compare(suffix, expected_kind):
            body = b"clean public row\n" * 100 + suffix
            for name in ("alias-1.txt", "alias-2.txt"):
                (self.root / name).write_bytes(body)
            (self.root / "next.txt").write_text("different ordinary body\n", encoding="utf-8")
            self.git("add", "alias-1.txt", "alias-2.txt", "next.txt")
            self.git("commit", "-qm", "synthetic duplicate path case")
            tip = self.git("rev-parse", "HEAD").decode().strip()
            previous = self.git("rev-parse", "HEAD^").decode().strip()
            payload = self.payload([(b"refs/heads/main", tip, b"refs/heads/main", previous)])
            with self.in_root():
                def scan():
                    return mod._scan_native_push(payload, lambda _line: (), receipt_coverage=True)
                with patch.object(mod, "__injected_blob_stage_owner__", owner, create=True):
                    reference = scan()
                    with patch.object(mod, "_MAX_BLOB_BYTES", 1024):
                        staged = scan()
            self.assertEqual(reference.kind, expected_kind, reference)
            self.assertEqual(staged.kind, expected_kind, staged)
            self.assertEqual(mod._format_outcome(staged), mod._format_outcome(reference))
            self.assertEqual(staged.history, reference.history)
            self.assertEqual(staged.findings, reference.findings)
        compare(b"last benign line\n", "clean")
        compare(b"token=" + b"aB9" * 16 + b"\n", "findings")
        self.assertEqual(uses, ["enter", "exit", "enter", "exit"])
