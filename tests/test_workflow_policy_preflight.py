import json
import contextlib
import hashlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import skill_workflow_probe as probe


class PolicyPreflightTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {key: case for key, case in probe.load_matrix_cases().items() if "policy_key" in case}

    def test_serialized_frames_match_both_normal_arms(self):
        case = self.rows["shared-invariant-sibling-acceptance"]
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            rel, prefix = probe.POLICY_UNITS["invariant"]
            path = root / rel
            path.parent.mkdir()
            rule = prefix + " Authorized owner quotation."
            path.write_bytes((rule + "\r\nA historical shared line not part of the rule.\r\n").encode())
            seen = []
            def opened(request, timeout):
                seen.append(json.loads(request.data)["messages"])
                event = b'data: {"choices":[{"delta":{"content":"test double"},"finish_reason":"stop"}]}'
                return contextlib.nullcontext([event, b"data: [DONE]"])
            report = probe.policy_preflight([case], root)
            with patch.object(probe, "build_opener") as opener:
                opener.return_value.open.side_effect = opened
                normal = probe.policy_pair(case, lambda messages: probe.ask(
                    "http://127.0.0.1:1/v1/chat/completions", "offline-fixture", messages, None
                ), root)
                self.assertEqual(opener.return_value.open.call_count, 2)
            self.assertTrue(all(v["response"] == "complete" for v in normal["arms"].values()))
            row, = report["cases"]
            self.assertEqual(row["state"], "ready")
            self.assertEqual(row["source"].removeprefix("./"), rel)
            self.assertEqual(row["source_sha256"], hashlib.sha256(path.read_bytes()).hexdigest())
            self.assertEqual(row["excerpt_sha256"], hashlib.sha256(rule.encode()).hexdigest())
            self.assertEqual(row["arm_order"], normal["arm_order"])
            for name, messages in zip(normal["arm_order"], seen):
                expected = hashlib.sha256(json.dumps(messages, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
                self.assertEqual(row["message_sha256"][name], expected)
            self.assertNotEqual(row["message_sha256"]["baseline"], row["message_sha256"]["workflow"])
            self.assertFalse(report["provider_called"])
            self.assertNotIn("answer", json.dumps(report))

    def test_missing_and_duplicate_anchors_are_reported_without_hiding_ready_case(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            shared, one = probe.POLICY_UNITS["invariant"]
            plan, duplicate = probe.POLICY_UNITS["preferences"]
            for rel, data in [(shared, one + " Current rule.\n"), (plan, duplicate + " A.\n\n" + duplicate + " B.\n")]:
                path = root / rel
                path.parent.mkdir(exist_ok=True)
                path.write_text(data, encoding="utf-8")
            ids = ("settings-user-choice", "shared-invariant-sibling-acceptance", "ui-busy-layout")
            report = probe.policy_preflight([self.rows[k] for k in ids], root)
            self.assertEqual([r["id"] for r in report["cases"]], list(ids))
            self.assertEqual([r["state"] for r in report["cases"]], ["ambiguous-anchor", "ready", "missing-anchor"])
            self.assertEqual(report["ready"], 1)
            for r in report["cases"]:
                if r["state"] != "ready":
                    self.assertNotIn("message_sha256", r)

    def test_cli_preflight_requires_no_endpoint_and_writes_no_files(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            args = ["skill_workflow_probe.py", "--policy-preflight", "work-item-custody", "--policy-root", td]
            with patch.object(sys, "argv", args), patch.object(probe, "ask", side_effect=AssertionError("provider called")), contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual(probe.main(), 0)
            self.assertEqual(list(root.iterdir()), [])
            result = json.loads(out.getvalue())
            self.assertFalse(result["provider_called"])
            self.assertEqual(result["cases"][0]["state"], "unavailable-source")
            self.assertEqual(result["ready"], 0)
