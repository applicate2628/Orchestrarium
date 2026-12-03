"""Cleanup diagnostics preserve the first typed failure without granting authority."""
import asyncio
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


class TestPublicationCleanupDiagnostics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1] / "scripts/universal-hooks/scripts"
        sys.path.insert(0, str(root))
        try:
            for role, file in (("scan", "check-publication-safety.py"),
                               ("gate", "check-git-push-gate.py")):
                spec = importlib.util.spec_from_file_location(f"cleanup_diagnostic_{role}", root / file)
                module = importlib.util.module_from_spec(spec)
                sys.modules[spec.name] = module
                spec.loader.exec_module(module)
                setattr(cls, role, module)
        finally:
            sys.path.pop(0)

    def assertCause(self, refusal, reason, prior):
        self.assertEqual((refusal.failure_id, refusal.phase, refusal.reason),
                         ("PS-MSG-REAP", "cleanup", f"{reason}-after-{prior.lower()}"))
        line = f"publication-safety: refusing id={refusal.failure_id} reason={refusal.reason} phase={refusal.phase}"
        rendered = self.gate._ScannerRefusalDenied("PGG-SCAN-REFUSAL", line)
        self.assertEqual(rendered.detail, f" Initial scanner failure: id={prior}.")

    def test_selection_retains_prior_with_or_without_input(self):
        s = self.scan
        prior = s._refusal("PS-MSG-READ-TIMEOUT", "deadline")
        self.assertCause(s._selection_reap_refusal(prior), "selection-child", prior.failure_id)
        self.assertEqual(s._selection_reap_refusal(None).reason, "selection-child")

    def test_range_refusal_and_missing_certificate_do_not_erase_prior(self):
        s = self.scan
        prior = s._refusal("PS-MSG-READ-TIMEOUT", "deadline")
        pending = s.ScanOutcome("refusal", "range", refusal=prior)
        for cleanup, reason in ((s._refusal("PS-MSG-REAP", "unreaped"), "unreaped"),
                                (None, "certificate")):
            result = s._finalize_range_outcome(pending, cleanup)
            self.assertEqual(result.kind, "refusal")
            self.assertCause(result.refusal, reason, prior.failure_id)
        nested = s._finalize_range_outcome(pending, s._refusal("PS-MSG-REAP", "unreaped"))
        carried = s._finalize_range_outcome(nested, s._refusal("PS-MSG-REAP", "unexpected"))
        self.assertCause(carried.refusal, "unexpected", prior.failure_id)
        clean = s._finalize_range_outcome(s.ScanOutcome("clean", "range"), None)
        self.assertEqual((clean.kind, clean.refusal.reason), ("refusal", "certificate"))

    def test_excluded_tag_reader_preserves_prior_failure(self):
        s = self.scan
        prior = s._refusal("PS-MSG-FRAME", "tag-target")

        class Reader:
            state = s.ReaderState.SPAWN_FAILED
            reap_certificate = None

            def __init__(self, **kwargs):
                pass

            async def start(self):
                return prior

            async def finalize(self):
                return s._refusal("PS-MSG-REAP", "unreaped")

        with patch.object(s, "_AsyncGitObjectReader", Reader):
            outcome = asyncio.run(s._verify_excluded_tag_targets({}, None, s.time.monotonic() + 1))
        self.assertCause(outcome, "unreaped", prior.failure_id)

    def test_gate_does_not_echo_unrecognized_reason_or_code(self):
        g = self.gate
        for reason, phase in (("unreaped-after-unknown", "cleanup"),
                              ("unexpected-token-after-ps-msg-read", "cleanup"),
                              ("unreaped-after-ps-msg-read", "reader")):
            denial = g._ScannerRefusalDenied("PGG-SCAN-REFUSAL",
                f"publication-safety: refusing id=PS-MSG-REAP reason={reason} phase={phase}")
            self.assertEqual(denial.detail, "")


if __name__ == "__main__":
    unittest.main()
