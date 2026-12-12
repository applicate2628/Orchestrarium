"""Scanner compatibility with retained Windows bundle declarations."""
import builtins
import hashlib
import json
import os
from pathlib import Path
import runpy
import tempfile
from types import SimpleNamespace
import unittest


ROOT = Path(__file__).resolve().parents[1]
WIRE = ROOT / "scripts/universal-hooks/scripts/publication_match_wire.py"
LAUNCHER = ROOT / "scripts/distribution/launch.py"
MATCHER = "native/orche-publication-match.exe"
COPY = "native/orche-retained-copy.dll"
COPY_NOTICES = "native/RETAINED-COPY-NOTICES.txt"
MATCHER_BYTES = b"ordinary matcher fixture bytes; never executed"
EVIDENCE_BYTES = b"{}\n"


def windows_matcher():
    if os.name == "nt":
        return runpy.run_path(str(WIRE))["retained_matcher"]

    # Exercise real JSON, path, ordinary-file and hash checks on fixture files.
    # On other hosts only the wire module's platform gate is simulated.
    def import_for_wire(name, *args, **kwargs):
        found = builtins.__import__(name, *args, **kwargs)
        return SimpleNamespace(name="nt", path=found.path) if name == "os" else found

    return runpy.run_path(str(WIRE), init_globals={
        "__builtins__": {**vars(builtins), "__import__": import_for_wire},
    })["retained_matcher"]


class RetainedMatcherManifestTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.package = Path(temporary.name).resolve(strict=True)
        self.python = self.package / "python/python.exe"
        self.matcher = self.package / MATCHER
        self.python.parent.mkdir()
        self.python.write_bytes(b"fixture interpreter; never executed")
        self.matcher.parent.mkdir()
        self.matcher.write_bytes(MATCHER_BYTES)
        (self.package / "runtime-evidence.json").write_bytes(EVIDENCE_BYTES)
        self.bind = windows_matcher()
        self.owner_manifest = runpy.run_path(str(LAUNCHER))["_manifest"]
        self.owner_manifest.__globals__["current_target"] = lambda: "windows-x64"

    def declaration(self, version, matcher):
        data = {
            "schemaVersion": version, "product": "Orche", "target": "windows-x64",
            "python": "python/python.exe", "entry": "app/install.py", "release": "fixture",
            "runtimeProfile": "cpython-stdlib-only", "runtimeEvidence": "runtime-evidence.json",
            "runtimeEvidenceSha256": hashlib.sha256(EVIDENCE_BYTES).hexdigest(),
        }
        if version == 6:
            data["retainedCopy"] = {
                "path": COPY, "sha256": "1" * 64,
                "notices": COPY_NOTICES, "noticesSha256": "2" * 64,
            }
        if matcher:
            data["publicationMatcher"] = {
                "path": MATCHER, "sha256": hashlib.sha256(MATCHER_BYTES).hexdigest(),
            }
            data["publicationMatcherNoticesSha256"] = "3" * 64
        return data

    def write(self, data):
        (self.package / "bundle.json").write_text(json.dumps(data), encoding="utf-8")

    def test_accepts_each_stock_declaration_and_only_returns_a_declared_matcher(self):
        for version, matcher in ((3, False), (4, True), (6, False), (6, True)):
            with self.subTest(version=version, matcher=matcher):
                data = self.declaration(version, matcher)
                self.write(data)
                self.assertEqual(self.owner_manifest(self.package), data)
                self.assertEqual(self.bind(self.python), self.matcher if matcher else None)

    def test_version_six_without_a_matcher_does_not_need_native_members(self):
        self.matcher.unlink()
        self.matcher.parent.rmdir()
        self.write(self.declaration(6, False))
        self.assertIsNone(self.bind(self.python))

    def test_version_six_without_a_matcher_still_requires_a_valid_copy_declaration(self):
        data = self.declaration(6, False)
        data["retainedCopy"]["sha256"] = "wrong"
        self.write(data)
        with self.assertRaises(ValueError):
            self.owner_manifest(self.package)
        with self.assertRaises(ValueError):
            self.bind(self.python)

    def test_broken_selected_matcher_cannot_fall_back(self):
        for version in (4, 6):
            with self.subTest(version=version):
                self.write(self.declaration(version, True))
                self.matcher.write_bytes(b"changed ordinary fixture bytes")
                with self.assertRaisesRegex(ValueError, "retained matcher digest mismatch"):
                    self.bind(self.python)
                self.matcher.unlink()
                with self.assertRaises(FileNotFoundError):
                    self.bind(self.python)

    def test_legacy_version_four_validation_is_unchanged(self):
        self.write({
            "schemaVersion": 4, "target": "windows-x64", "product": "Orche",
            "python": "python/python.exe", "entry": "app/install.py",
            "publicationMatcher": {"path": MATCHER,
                                   "sha256": hashlib.sha256(MATCHER_BYTES).hexdigest()},
        })
        self.assertEqual(self.bind(self.python), self.matcher)

    def test_version_six_malformed_declarations_fail_like_the_launcher_owner(self):
        cases = {
            "missing retained-copy record": lambda d: d.pop("retainedCopy"),
            "wrong target": lambda d: d.update(target="linux-x64"),
            "wrong retained-copy path": lambda d: d["retainedCopy"].update(path="native/other.dll"),
            "invalid retained-copy digest": lambda d: d["retainedCopy"].update(sha256="wrong"),
            "wrong retained-copy notice path": lambda d: d["retainedCopy"].update(notices="unknown"),
            "invalid retained-copy notice digest": lambda d: d["retainedCopy"].update(noticesSha256=7),
            "float schema version": lambda d: d.update(schemaVersion=6.0),
            "extra manifest field": lambda d: d.update(extra=True),
            "notice without matcher": lambda d: d.pop("publicationMatcher"),
            "matcher without notice": lambda d: d.pop("publicationMatcherNoticesSha256"),
            "malformed matcher notice digest": lambda d: d.update(publicationMatcherNoticesSha256="x"),
            "malformed matcher digest": lambda d: d["publicationMatcher"].update(sha256="x"),
            "wrong matcher path": lambda d: d["publicationMatcher"].update(path="native/other.exe"),
        }
        for label, mutate in cases.items():
            with self.subTest(label=label):
                data = self.declaration(6, True)
                mutate(data)
                self.write(data)
                with self.assertRaises(ValueError):
                    self.owner_manifest(self.package)
                with self.assertRaises(ValueError):
                    self.bind(self.python)
