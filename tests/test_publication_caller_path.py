"""The standalone path is relative to the directory that invoked the scanner."""
import contextlib
import io
import os
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SCANNER = ROOT / "scripts/universal-hooks/scripts/check-publication-safety.py"


class ScannerCallerPathTests(unittest.TestCase):
    def _run(self, args, *, child_file=True):
        main = runpy.run_path(str(SCANNER))["main"]
        scope = main.__globals__
        with tempfile.TemporaryDirectory(dir=ROOT) as temp:
            repository = Path(temp)
            caller = repository / "subdirectory"
            caller.mkdir()
            (repository / "note.txt").write_bytes(b"root note")
            intended = caller / "note.txt"
            if child_file:
                intended.write_bytes(b"caller note")
            if args == ["absolute"]:
                args = ["--path", str(intended)]
            detector = scope["_scan_content_blobs"]
            chosen = []

            def capture(mode, paths, blobs, *positional, **named):
                chosen.extend(blobs[name] for name in paths)
                return detector(mode, paths, blobs, *positional, **named)

            before = Path.cwd()
            try:
                os.chdir(caller)
                with patch.dict(scope, {
                    "_repo_root": lambda: repository,
                    "_path_finder": lambda _: lambda _: False,
                    "_scan_content_blobs": capture,
                }), contextlib.redirect_stdout(io.StringIO()) as stdout, contextlib.redirect_stderr(io.StringIO()):
                    result = main(args)
                return result, chosen, stdout.getvalue()
            finally:
                os.chdir(before)

    def test_relative_argument_cannot_be_rebased_on_repo_root(self):
        for args in (["--path", "note.txt"], ["note.txt"], ["absolute"], ["--path", "."]):
            with self.subTest(args=args):
                result, chosen, stdout = self._run(args)
                self.assertEqual((result, chosen), (0, [b"caller note"]))
                self.assertNotIn("receipt=", stdout)

    def test_missing_argument_does_not_scan_same_name_in_repo_root(self):
        result, chosen, stdout = self._run(["--path", "note.txt"], child_file=False)
        self.assertEqual((result, chosen, stdout), (2, [], ""))
