import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

DIST = Path(__file__).resolve().parents[1] / "scripts" / "distribution"
sys.path.insert(0, str(DIST))
from build import payload_seal, verify_payload_seal, verify_payload_seal_file


class BundlePayloadSealTest(unittest.TestCase):
    def test_exact_tree_only(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]) as tmp:
            root = Path(tmp)
            (root / "bundle.json").write_bytes(b"{}")
            (root / "app").mkdir()
            entry = root / "app" / "install.py"
            entry.write_bytes(b"original")
            seal = payload_seal(root)
            pin = hashlib.sha256(seal).hexdigest()
            verify_payload_seal(root, seal, pin)
            with self.assertRaises(ValueError):
                verify_payload_seal(root, seal, "0" * 64)
            entry.write_bytes(b"modified")
            with self.assertRaises(ValueError):
                verify_payload_seal(root, seal, pin)
            entry.write_bytes(b"original")
            (root / "unexpected").mkdir()
            with self.assertRaises(ValueError):
                verify_payload_seal(root, seal, pin)

    def test_receiver_cli_is_read_only_and_rejects_foreign_seal(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]) as tmp:
            staging = Path(tmp)
            root = staging / "bundle"
            root.mkdir()
            (root / "bundle.json").write_bytes(b"{}")
            tool = [sys.executable, "-B", str(DIST / "build.py")]
            seal = subprocess.check_output(tool + ["seal-payload", str(root)])
            detached = staging / "payload-seal.json"
            detached.write_bytes(seal)
            pin = hashlib.sha256(seal).hexdigest()
            check = tool + ["verify-payload", str(root), str(detached)]
            good = subprocess.run(check + [pin], capture_output=True)
            self.assertEqual(good.returncode, 0, good.stderr)
            self.assertEqual(list(root.iterdir()), [root / "bundle.json"])
            (root / "bundle.json").write_bytes(b'{"different":true}')
            bad = subprocess.run(check + [pin], capture_output=True)
            self.assertNotEqual(bad.returncode, 0)

    def test_hard_links_do_not_establish_tree_or_receipt_ownership(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]) as tmp:
            staging = Path(tmp)
            root = staging / "bundle"
            root.mkdir()
            (root / "bundle.json").write_bytes(b"{}")
            external = staging / "external.txt"
            external.write_bytes(b"outside")
            seal = payload_seal(root)
            pin = hashlib.sha256(seal).hexdigest()
            (root / "candidate.txt").hardlink_to(external)
            with self.assertRaisesRegex(ValueError, "ordinary single-link"):
                payload_seal(root)
            (root / "candidate.txt").unlink()
            outside_seal = staging / "outside-seal.json"
            outside_seal.write_bytes(seal)
            detached = staging / "payload-seal.json"
            detached.hardlink_to(outside_seal)
            bad = subprocess.run([sys.executable, "-B", str(DIST / "build.py"),
                                  "verify-payload", str(root), str(detached), pin],
                                 capture_output=True)
            self.assertNotEqual(bad.returncode, 0)
            self.assertIn(b"ordinary single-link", bad.stderr)

    def test_invalid_pin_is_refused_before_payload_or_receipt_read(self):
        with patch("build.payload_seal", side_effect=AssertionError("payload read")):
            with patch("build.os.open", side_effect=AssertionError("receipt read")):
                with self.assertRaisesRegex(ValueError, "pinned lowercase SHA-256"):
                    verify_payload_seal_file(Path("unused-root"), Path("unused-seal"), "not-a-pin")

    def test_wrong_kind_and_wrong_size_are_refused_before_open(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]) as tmp:
            staging = Path(tmp)
            root = staging / "bundle"
            root.mkdir()
            (root / "bundle.json").write_bytes(b"{}")
            seal = payload_seal(root)
            pin = hashlib.sha256(seal).hexdigest()
            directory = staging / "directory"
            directory.mkdir()
            sparse = staging / "wrong-size.json"
            with sparse.open("wb") as stream:
                stream.truncate(len(seal) + 65536)
            with patch("build.os.open", side_effect=AssertionError("opening unadmitted receipt")):
                with self.assertRaisesRegex(ValueError, "ordinary single-link"):
                    verify_payload_seal_file(root, directory, pin)
                with self.assertRaisesRegex(ValueError, "wrong exact size"):
                    verify_payload_seal_file(root, sparse, pin)
