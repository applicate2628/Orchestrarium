"""Protect the detached ledger context image when rows share mutable inputs."""
import importlib.util
import json
import sys
import unittest
from dataclasses import replace
from pathlib import Path
from types import MappingProxyType
from unittest.mock import patch


class CurrentContextSnapshotTest(unittest.TestCase):
    def test_reobserves_shared_nested_event_without_changing_retained_snapshot(self):
        path = Path(__file__).resolve().parents[1] / "scripts" / "validate-work-item-state.py"
        spec = importlib.util.spec_from_file_location("ledger_context_snapshot_validator", path)
        assert spec and spec.loader
        validator = importlib.util.module_from_spec(spec)
        with patch.dict(sys.modules, {spec.name: validator}):
            spec.loader.exec_module(validator)

        evidence = [{"ref": "first"}]
        event = MappingProxyType({"evidence": evidence})
        digest = "a" * 64
        owner = validator.RuntimeLedgerRowV1(
            event, 1, digest, digest, digest, "raw", validator._NO_LEDGER_AUTHORITY
        )
        ctx = validator.LedgerValidationContextV1(
            "work-items/active/context/agent-runs.jsonl",
            (owner, replace(owner, raw_line_ordinal=2)),
            None, validator.LedgerCompatibilityObservationV1("inactive", (), ()),
            (), (), object(),
        )
        original_copy = validator._current_object
        calls = 0

        def detach_and_edit(source):
            nonlocal calls
            result = original_copy(source)
            if source is event:
                calls += 1
                if calls == 1:
                    evidence[0]["ref"] = "second"
            return result

        def refs(image):
            return [row[0]["evidence"][0]["ref"] for row in json.loads(image)[1]]

        with patch.object(validator, "_current_object", side_effect=detach_and_edit):
            retained = validator._current_context_image(ctx)
        self.assertEqual(calls, 2)
        self.assertEqual(refs(retained), ["first", "second"])

        evidence[0]["ref"] = "third"
        self.assertEqual(refs(validator._current_context_image(ctx)), ["third", "third"])
        self.assertEqual(refs(retained), ["first", "second"])

        class NonCanonicalString(str):
            pass

        evidence[0]["ref"] = NonCanonicalString("third")
        with self.assertRaisesRegex(TypeError, "current projection requires JSON objects and arrays"):
            validator._current_context_image(ctx)
        evidence[0]["ref"] = "third"
        evidence[0][1] = "nonstring key"
        with self.assertRaisesRegex(TypeError, "current projection requires string object keys"):
            validator._current_context_image(ctx)


if __name__ == "__main__":
    unittest.main()
