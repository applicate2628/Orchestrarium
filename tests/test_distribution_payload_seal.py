import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

DIST = Path(__file__).resolve().parents[1] / "scripts" / "distribution"
sys.path.insert(0, str(DIST))
from build import payload_seal, verify_payload_seal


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
