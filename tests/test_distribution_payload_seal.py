"Inert CLI checks for the independently pinned detached package seal."

import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


BUILDER = Path(__file__).resolve().parents[1] / "scripts" / "distribution" / "build.py"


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
