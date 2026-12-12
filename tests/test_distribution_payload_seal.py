"""In-process and command-line checks for the detached package seal."""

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


BUILDER = DIST / "build.py"


class DetachedPayloadSealCliTests(unittest.TestCase):
    def test_settled_payload_bytes_and_membership_are_verified_without_changes(self):
        def supplier(*args):
            return subprocess.run(
                [sys.executable, "-I", "-B", str(BUILDER), *map(str, args)],
                capture_output=True, check=False, timeout=30,
            )

        with tempfile.TemporaryDirectory(prefix="orche-payload-seal-") as temp:
            staging = Path(temp).resolve(strict=True)
            bundle = staging / "bundle"
            bundle.mkdir()
            (bundle / "empty").mkdir()
            files = {"bundle.json": b"{}\n", "member.txt": b"ordinary fixture\n"}
            for name, data in files.items():
                (bundle / name).write_bytes(data)
            modes = {name: (bundle / name).lstat().st_mode for name in ("empty", *files)}

            def file_row(name, data):
                digest = hashlib.sha256(data).hexdigest().encode("ascii")
                executable = b"true" if modes[name] & 0o111 else b"false"
                return b'["file","%s",%s]' % (digest, executable)

            def canonical_detached(member_bytes):
                # The known v1 wire frame, including order, spacing and final LF.
                return (
                    b'{"members":{"bundle.json":%s,"empty":["directory"],"member.txt":%s},'
                    b'"schema":"orche-bundle-payload-seal.v1"}\n'
                    % (file_row("bundle.json", files["bundle.json"]),
                       file_row("member.txt", member_bytes))
                )

            detached = staging / "payload.seal"

            def assert_unchanged(expected_files, seal_bytes):
                self.assertEqual(detached.read_bytes(), seal_bytes)
                self.assertEqual({p.name for p in bundle.iterdir()}, {"empty", *files})
                self.assertEqual(list((bundle / "empty").iterdir()), [])
                for name, mode in modes.items():
                    self.assertEqual((bundle / name).lstat().st_mode, mode)
                for name, data in expected_files.items():
                    self.assertEqual((bundle / name).read_bytes(), data)

            expected = canonical_detached(files["member.txt"])
            pin = hashlib.sha256(expected).hexdigest()
            emitted = supplier("seal-payload", bundle)
            self.assertEqual((emitted.returncode, emitted.stderr), (0, b""))
            self.assertEqual(emitted.stdout, expected)
            detached.write_bytes(expected)

            exact = supplier("verify-payload", bundle, detached, pin)
            self.assertEqual((exact.returncode, exact.stderr), (0, b""))
            self.assertEqual(exact.stdout.decode().splitlines(),
                             ["Orche: full payload seal verified; no installation started."])
            assert_unchanged(files, expected)

            other_member = b"Ordinary fixture\n"
            other_seal = canonical_detached(other_member)
            other_pin = hashlib.sha256(other_seal).hexdigest()
            self.assertEqual(len(other_seal), len(expected))
            self.assertNotEqual(other_seal, expected)
            self.assertNotEqual(other_pin, pin)
            rejection_cases = (
                ("same-size differing seal", pin, other_seal, None,
                 b"Detached payload seal differs from the verified payload"),
                ("digest of a different seal", other_pin, other_seal, None,
                 b"independently pinned seal"),
                ("unrelated suffix", pin, expected + b"extra\n", None,
                 b"wrong exact size"),
                ("different member bytes", pin, expected, other_member,
                 b"independently pinned seal"),
            )
            for label, requested_pin, seal_bytes, replacement, reason in rejection_cases:
                with self.subTest(label=label):
                    detached.write_bytes(seal_bytes)
                    expected_files = dict(files)
                    if replacement is not None:
                        expected_files["member.txt"] = replacement
                        (bundle / "member.txt").write_bytes(replacement)
                    refusal = supplier("verify-payload", bundle, detached, requested_pin)
                    self.assertEqual((refusal.returncode, refusal.stdout), (1, b""))
                    self.assertIn(reason, refusal.stderr)
                    assert_unchanged(expected_files, seal_bytes)
