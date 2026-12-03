"""Closed scanner diagnostics; real gate imports, no Git push or fixture tree."""
import contextlib
import importlib.util
import io
import json
from pathlib import Path
import sys
import time
from types import SimpleNamespace
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
OWNER = ROOT / "scripts/universal-hooks/scripts/check-git-push-gate.py"


def load_owner():
    sys.path.insert(0, str(OWNER.parent))
    try:
        spec = importlib.util.spec_from_file_location("refusal_diagnostic_gate", OWNER)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


class TestRefusalDiagnostics(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gate = load_owner()

    def test_unbound_remote_names_the_supported_next_action(self):
        gate = self.gate
        envelope = gate.PreflightResult(
            "DEFER", "PFP-DENY-KNOWN", "RENDER_DENY",
            failure_id="PGG-REMOTE-EXECUTION-UNBOUND",
        )
        with mock.patch.object(gate, "evaluate_heavy") as heavy, contextlib.redirect_stdout(io.StringIO()) as out:
            gate.compose_gate_result(envelope)
        heavy.assert_not_called()
        hook = json.loads(out.getvalue())["hookSpecificOutput"]
        self.assertEqual(hook["permissionDecision"], "deny")
        reason = hook["permissionDecisionReason"]
        self.assertIn("already admitted local terminal on the target machine", reason)
        self.assertIn("--target-local-push --dry-run", reason)
        self.assertIn("NAMED_REMOTE FULL_SOURCE_OID refs/heads/DESTINATION_BRANCH", reason)
        self.assertIn("Do not retry through the same remote carrier", reason)
        self.assertIn("A successful dry-run is not permission to push", reason)

    def test_field_orders_and_line_endings(self):
        g = self.gate
        for identifier in g._ScannerRefusalDenied._IDS:
            for fields in ("reason=deadline phase=reader", "phase=reader reason=deadline"):
                for ending in ("", "\n", "\r\n"):
                    with self.subTest(identifier=identifier, fields=fields, ending=ending):
                        exc = g._ScannerRefusalDenied("PGG-SCAN-REFUSAL",
                            f"publication-safety: refusing id={identifier} {fields}{ending}")
                        self.assertEqual(exc.failure_id, "PGG-SCAN-REFUSAL")
                        guidance = (
                            " The history check did not complete within its time budget; the stage is not known."
                            if identifier == "PS-MSG-READ-TIMEOUT" else ""
                        )
                        self.assertEqual(g._format_scanner_refusal(exc),
                            f" Scanner diagnostic: id={identifier}.{guidance}")

    def test_range_refusal_explains_verified_failure_without_exposing_raw_input(self):
        g = self.gate
        for reason, remedy in (
            ("remote-binding", "configured push destination"),
            ("remote-ref-type", "receiver ref types and peeled tags"),
            ("object-format", "repository object format"),
            ("graft-overlay", "ordinary complete Git history"),
            ("source", "exact local source commit"),
            ("selection-child", "local Git history read"),
            ("tag-destination-exists", "tag destination and receiver state"),
        ):
            for ordering in (f"phase=selection reason={reason}", f"reason={reason} phase=selection"):
                with self.subTest(reason=reason, ordering=ordering):
                    exc = g._ScannerRefusalDenied("PGG-SCAN-REFUSAL",
                        f"publication-safety: refusing id=PS-MSG-RANGE {ordering}")
                    self.assertEqual(exc.failure_id, "PGG-SCAN-REFUSAL")
                    self.assertIn(f"Range reason: {reason}.", g._format_scanner_refusal(exc))
                    self.assertIn(remedy, g._format_scanner_refusal(exc))
        for fields in ("phase=selection reason=uncatalogued-private-token",
                       "phase=reader reason=remote-binding"):
            exc = g._ScannerRefusalDenied("PGG-SCAN-REFUSAL",
                f"publication-safety: refusing id=PS-MSG-RANGE {fields}")
            self.assertEqual(g._format_scanner_refusal(exc), " Scanner diagnostic: id=PS-MSG-RANGE.")

    def test_redaction_and_unknown_ids(self):
        g = self.gate
        line = "publication-safety: refusing id=PS-MSG-LIMIT reason=limit phase=reader"
        for text in ("", line + "\nprivate", "private\n" + line, line + "\n" + line,
                     line + "\n\n", line + "\r", line + "\x00",
                     line.replace("PS-MSG-LIMIT", "PS-UNKNOWN"),
                     line.replace("reason=limit", "reason=/private/path"),
                     line.replace("phase=reader", "reason=reader"),
                     line.replace("reason=limit", "phase=limit"),
                     line + " extra=private"):
            with self.subTest(text=text):
                exc = g._ScannerRefusalDenied("PGG-SCAN-REFUSAL", text)
                self.assertEqual(g._format_scanner_refusal(exc), "")
                self.assertNotIn("private", repr(exc.__dict__))
        self.assertEqual(g._format_scanner_refusal(g.PrRouteDenied("PGG-SCAN-REFUSAL")), "")

    def test_correlated_refusal_keeps_failure_and_id(self):
        g = self.gate
        good = b"publication-safety: refusing id=PS-MSG-READ-TIMEOUT reason=deadline phase=reader\r\n"
        findings = (b"PS-FINDING-COMMIT-MESSAGE kind=commit-message field=message line=3 class=machine-path\n"
                    b"PS-FINDING-CONTENT kind=history-blob line=5 class=generic-secret\n"
                    b"PS-FINDING-CONTENT kind=private_kind line=6 class=private_class\n"
                    b"publication-safety scan found potential tracked-content leak markers\n")
        for route, prefix in (("generic", "PGG"), ("strict", "PRG")):
            for code, output, expected in ((2, good, "PS-MSG-READ-TIMEOUT"),
                    (2, good + b"private", None), (1, b"", None),
                    (1, findings, None), (1, findings + b"private", None)):
                with self.subTest(route=route, code=code, expected=expected):
                    binding = g.PushScanBinding(route, "origin", "refs/heads/main", "1" * 40, "1" * 40)
                    interpreter = g._interpreter_identity()
                    root = g.PathComponentIdentity(".", "directory", (1,))
                    closure = g.CanonicalSourceClosure(g.SOURCE_LAYOUTS[0], root, (root,), (),
                        "a" * 64, (2,), "b" * 64, interpreter,
                        g.RootLocatorIdentity("gate.py", ".", "directory", (1,), None, ".", (1,), "gate.py", (2,)))
                    pending = g.PendingScanInvocation("invocation", "attempt", binding, closure,
                        interpreter, ("python", "-I"), object(), created_tick=time.monotonic(),
                        authorization_deadline=time.monotonic() + 10)
                    supervisor = g.ChildSupervisor(SimpleNamespace(pid=41), attempt_seconds=0.01)
                    tick = time.monotonic()
                    streams = tuple(g.GateTransportObservation(name, "owned", True, None, tick)
                        for name in ("stdin", "stdout", "stderr"))
                    certificate = g.GateSettlementCertificate(supervisor.supervisor_id, 41, code,
                        streams, (), (), 1, tick + 1e-6)
                    settlement = g.GateSettlement(g.GateSettlementState.SETTLED, certificate, True)
                    pending.child_identity = 41
                    pending.supervisor = supervisor
                    pending.settlement = settlement
                    pending.state = g.PendingState.SETTLED
                    launched = g.LaunchedScanInvocation(pending, 41, supervisor, pending.invocation_id,
                        pending.attempt_id, binding, pending.exact_argv, pending.result_slot)
                    record = g.TrustedExecutionRecord(pending, launched, pending.result_slot, True,
                        code, b"", output, settlement, closure, interpreter, "trusted")
                    with self.assertRaises(g.PrRouteDenied) as raised:
                        pending.correlate_and_consume_once(launched, (record,), closure, interpreter,
                            binding, certificate.verified_at_monotonic_tick + 1e-4)
                    exc = raised.exception
                    self.assertEqual(exc.failure_id, prefix + ("-SCAN-REFUSAL" if code == 2 else "-SCAN-FINDING"))
                    self.assertEqual(getattr(exc, "scanner_id", None), expected)
                    if code == 2:
                        self.assertIsInstance(exc, g._ScannerRefusalDenied)
                    self.assertEqual(pending.state, g.PendingState.FAILED)
                    self.assertIsNone(pending.consumption_id)
                    if code == 1:
                        self.assertEqual(g._format_scanner_refusal(exc),
                            " Scanner finding sample: commit-message machine-path=1; history-blob other=1; other-object other=1."
                            if output == findings else "")
                        self.assertNotIn("generic-secret", repr(exc.__dict__))
                    self.assertNotIn("private", repr(exc.__dict__))

    def test_native_and_tool_surfaces_still_deny(self):
        g = self.gate
        exc = g._ScannerRefusalDenied("PGG-SCAN-REFUSAL",
            "publication-safety: refusing id=PS-INPUT-REFUSAL phase=input reason=unexpected\r\n")
        errors = io.StringIO()
        with mock.patch.object(g, "_normalize_repository_workdir", side_effect=exc), contextlib.redirect_stderr(errors):
            self.assertEqual(g._native_pre_push_main(["origin", "destination"]), 2)
        self.assertIn("Scanner diagnostic: id=PS-INPUT-REFUSAL.", errors.getvalue())
        output = io.StringIO()
        preflight = SimpleNamespace(outcome="DEFER", continuation="EVALUATE_HEAVY",
                                    failure_id=None, workdir_diagnostic=None)
        with mock.patch.object(g, "validate_preflight_result", return_value=preflight), mock.patch.object(g, "evaluate_heavy", side_effect=exc), contextlib.redirect_stdout(output):
            self.assertEqual(g.compose_gate_result(preflight), 0)
        decision = json.loads(output.getvalue())["hookSpecificOutput"]
        self.assertEqual(decision["permissionDecision"], "deny")
        self.assertIn("Scanner diagnostic: id=PS-INPUT-REFUSAL.", decision["permissionDecisionReason"])
        self.assertNotIn("unexpected", output.getvalue() + errors.getvalue())


if __name__ == "__main__":
    unittest.main()
