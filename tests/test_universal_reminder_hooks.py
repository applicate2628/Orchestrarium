"""Regression tests for SessionStart and UserPromptSubmit reminder payloads."""

from __future__ import annotations

import ast
import errno
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

REPO_ROOT = Path(__file__).resolve().parent.parent
MCP_HOOK = REPO_ROOT / "scripts" / "universal-hooks" / "hooks" / "check-mcp-momentum.py"
MCP_POLICY = REPO_ROOT / "scripts" / "universal-hooks" / "scripts" / "mcp_continuity_policy.py"
MCP_REMINDER_PY = REPO_ROOT / "scripts" / "universal-hooks" / "scripts" / "mcp-usage-reminder.py"
TURN_ANCHOR_PY = REPO_ROOT / "scripts" / "universal-hooks" / "scripts" / "turn-anchor-reminder.py"


def _load_policy(name: str):
    spec = importlib.util.spec_from_file_location(name, MCP_POLICY)
    assert spec is not None and spec.loader is not None
    policy = importlib.util.module_from_spec(spec)
    with patch.object(sys, "path", [str(MCP_POLICY.parent), *sys.path]):
        spec.loader.exec_module(policy)
    return policy


def run_hook(script: Path, envelope: dict) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(script)],
        input=json.dumps(envelope, ensure_ascii=False),
        capture_output=True,
        text=True,
        encoding="utf-8",
    )


class McpContinuityContract(unittest.TestCase):
    def test_codex_search_audit_source_is_retired(self) -> None:
        self.assertFalse(MCP_HOOK.exists(), "retired Codex audit source is still live")

    def test_one_policy_source_and_exactly_two_thin_python_consumers(self) -> None:
        self.assertTrue(MCP_POLICY.is_file(), "missing canonical MCP continuity policy")
        canon_root = REPO_ROOT / "scripts" / "universal-hooks"
        consumers: set[Path] = set()
        for candidate in (*canon_root.glob("scripts/*.py"), *canon_root.glob("hooks/*.py")):
            tree = ast.parse(candidate.read_text(encoding="utf-8"))
            if any(
                isinstance(node, ast.ImportFrom)
                and node.module == "mcp_continuity_policy"
                for node in ast.walk(tree)
            ):
                consumers.add(candidate)
        self.assertEqual(consumers, {MCP_REMINDER_PY, TURN_ANCHOR_PY})

        forbidden_restatements = (
            "[MCP / tools reminder",
            "[mcp-momentum AUDIT]",
            "CODE_INTEL_HINTS",
            "CODE_PATTERN_RE",
            "SHELL_TREE_SEARCH_RE",
            '"work-items/"',
            '".reports/"',
            '".plans/"',
            '".scratch/"',
        )
        for consumer in consumers:
            text = consumer.read_text(encoding="utf-8")
            with self.subTest(consumer=consumer.name):
                for fragment in forbidden_restatements:
                    self.assertNotIn(fragment, text)

    def test_mcp_usage_reminder_matches_policy_owned_text_and_shape(self) -> None:
        policy = _load_policy("mcp_continuity_policy_session_start_test")
        for source in ("startup", "compact"):
            with self.subTest(source=source):
                python_result = run_hook(
                    MCP_REMINDER_PY, {"hookEventName": "SessionStart", "source": source}
                )
                self.assertEqual(python_result.returncode, 0, python_result.stderr)
                self.assertEqual(python_result.stderr, "")
                payload = json.loads(python_result.stdout)
                self.assertEqual(set(payload), {"hookSpecificOutput"})
                output = payload["hookSpecificOutput"]
                self.assertEqual(set(output), {"hookEventName", "additionalContext"})
                self.assertEqual(output["hookEventName"], "SessionStart")
                self.assertEqual(output["additionalContext"], policy.SESSION_START_CONTEXT)
                for marker in (
                    "discover connected MCP/tools at runtime",
                    "confirm fresh",
                    "Use another path only if refresh fails",
                ):
                    self.assertIn(marker, output["additionalContext"])


class TestTurnAnchorEmitsValidContext(unittest.TestCase):
    """The hook's whole job is to emit a UserPromptSubmit additionalContext payload every
    turn. If the JSON is malformed the harness drops it silently, so the payload shape is
    the contract."""

    def test_turn_anchor_uses_policy_owned_continuation_context_without_tool_choice(self) -> None:
        self.assertTrue(MCP_POLICY.is_file(), f"missing {MCP_POLICY}")
        policy = _load_policy("mcp_continuity_policy_turn_anchor_test")
        result = subprocess.run(
            [sys.executable, str(TURN_ANCHOR_PY)],
            input="",
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(context, policy.TURN_ANCHOR_CONTEXT)
        for marker in (
            "Root Lead",
            "after compaction or a side question",
            "keep the admitted primary outcome and next authorized action explicit",
            "continue the next ready primary action in the same turn",
            "continue ready primary work without waiting for the side result",
            "Fast independent side completion is fine",
            "preserve the side owner's resume point and hold only dependent actions",
            "Explicit user stop, pause, cancel, or reprioritization wins",
            "Native Goal PAUSED remains held for its user/native owner",
            "Earlier progress is not completion",
            "Under the current default",
            "provider and leaf agents",
            "do not spawn or recursively launch wrappers",
            "mandatory gates",
        ):
            self.assertIn(marker, context)
        for duplicate_tool_choice in (
            "discover fitting runtime MCP/tools",
            "status/freshness",
            "sync/update/reindex",
            "reported project/index identity",
            "Use fallback only if refresh fails",
        ):
            self.assertNotIn(duplicate_tool_choice, context)

    def test_python_emits_wellformed_userpromptsubmit_context(self) -> None:
        result = subprocess.run(
            [sys.executable, str(TURN_ANCHOR_PY)],
            input="", capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, "must fail open / exit 0")
        payload = json.loads(result.stdout)
        out = payload["hookSpecificOutput"]
        self.assertEqual(out["hookEventName"], "UserPromptSubmit")
        self.assertIn("Root Lead", out["additionalContext"])
        self.assertIn("provider and leaf agents", out["additionalContext"])
        self.assertIn("do not spawn or recursively launch wrappers", out["additionalContext"])

    def test_root_pre_final_decision_covers_ready_incident_and_stop_exceptions(self) -> None:
        result = subprocess.run(
            [sys.executable, str(TURN_ANCHOR_PY)],
            input="", capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        context = json.loads(result.stdout)["hookSpecificOutput"]["additionalContext"]
        scenarios = {
            "resume after compaction or a side question": (
                "after compaction or a side question, keep the admitted primary outcome",
                "For brief side questions, status, and clarifications, answer briefly in commentary",
                "continue the next ready primary action in the same turn",
                "continue ready primary work without waiting for the side result",
            ),
            "terminal conditions remain exact": (
                "Stop only when complete, explicitly stopped",
                "all remaining authorized work is concretely blocked",
            ),
            "one block does not freeze independent work": (
                "hold only dependent actions",
                "useful independent ready work",
            ),
            "root-only useful delegation": (
                "Delegate useful ready work by task to the matching specialist",
                "Root owns dispatch",
                "provider and leaf agents",
                "do not spawn or recursively launch wrappers",
            ),
            "scoped lanes and gates": (
                "Give each lane only needed tools and context",
                "keep mandatory gates",
            ),
            "cleanup preserves user state": (
                "settle every owned process/resource",
                "remove temporary or dead alternatives",
                "preserve pre-existing user state",
                "ambiguous ownership as a destructive-action blocker",
            ),
            "standalone questions remain terminal": (
                "A standalone question with no active task may end normally",
            ),
        }
        for scenario, fragments in scenarios.items():
            with self.subTest(scenario=scenario):
                for fragment in fragments:
                    self.assertIn(fragment, context)

    def test_policy_contexts_omit_repeated_manuals_but_keep_required_checks(self) -> None:
        policy = _load_policy("compact_mcp_policy_test")
        combined = policy.SESSION_START_CONTEXT + "\n" + policy.TURN_ANCHOR_CONTEXT
        for removed_manual in (
            "Non-normative interface example only",
            "Non-normative workflow example",
            "Graphify follows",
            "CodeGraph follows",
            "because a once-per-session reminder is overwritten",
        ):
            self.assertNotIn(removed_manual, combined)
        for required in (
            "MCP/tools",
            "status/freshness",
            "sync/update/reindex",
            "mandatory gates",
            "preserve pre-existing user state",
        ):
            self.assertIn(required, combined)

    def test_missing_policy_dependency_fails_open(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            isolated_hook = Path(td) / TURN_ANCHOR_PY.name
            shutil.copyfile(TURN_ANCHOR_PY, isolated_hook)
            result = subprocess.run(
                [sys.executable, str(isolated_hook)],
                input="",
                capture_output=True,
                text=True,
                encoding="utf-8",
            )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertEqual(result.stderr, "")

    def test_turn_anchor_never_exits_two(self) -> None:
        for stdin_text in ("", "not json", "x" * 1_000_000):
            with self.subTest(size=len(stdin_text)):
                result = subprocess.run(
                    [sys.executable, str(TURN_ANCHOR_PY)],
                    input=stdin_text,
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertNotEqual(result.returncode, 2)
                self.assertEqual(result.stderr, "")
                payload = json.loads(result.stdout)
                self.assertEqual(
                    payload["hookSpecificOutput"]["hookEventName"],
                    "UserPromptSubmit",
                )
                result.stdout.encode("ascii")

class ReminderCliBoundary(unittest.TestCase):
    def test_both_reminders_finish_when_the_stdout_reader_has_gone(self) -> None:
        env = os.environ.copy()
        env.pop("PYTHONUNBUFFERED", None)
        for script in (TURN_ANCHOR_PY, MCP_REMINDER_PY):
            for flag in ((), ("-u",)):
                with self.subTest(script=script.name, flag=flag):
                    reader, writer = os.pipe()
                    os.close(reader)  # No reader exists even before startup.
                    with os.fdopen(writer, "wb") as stream:
                        result = subprocess.run(
                            [sys.executable, "-B", *flag, str(script)], env=env,
                            stdin=subprocess.DEVNULL, stdout=stream,
                            stderr=subprocess.PIPE, timeout=10, check=False,
                        )
                    self.assertEqual((result.returncode, result.stderr), (0, b""))

    def test_both_reminders_emit_exact_context_with_stdin_still_open(self) -> None:
        policy = _load_policy("reminder_cli_pipe_contexts")
        env = {**os.environ, "PYTHONIOENCODING": "cp437"}
        for script, event, message, ascii_only in (
            (TURN_ANCHOR_PY, "UserPromptSubmit", policy.TURN_ANCHOR_CONTEXT, True),
            (MCP_REMINDER_PY, "SessionStart", policy.SESSION_START_CONTEXT, False),
        ):
            with self.subTest(script=script.name):
                reader, writer = os.pipe()
                with os.fdopen(reader, "rb") as stream, os.fdopen(writer, "wb"):
                    result = subprocess.run(
                        [sys.executable, "-B", str(script)], env=env, stdin=stream,
                        capture_output=True, timeout=10, check=False,
                    )
                self.assertEqual((result.returncode, result.stderr), (0, b""))
                expected = json.dumps({"hookSpecificOutput": {
                    "hookEventName": event,
                    "additionalContext": message,
                }}, ensure_ascii=ascii_only, separators=(",", ":")) + os.linesep
                self.assertEqual(result.stdout, expected.encode("utf-8"))


    def test_reminder_pipe_settlement_surfaces_unrelated_error_without_closing(self) -> None:
        owner_path = MCP_POLICY.with_name("hook_common.py")
        spec = importlib.util.spec_from_file_location("reminder_stdout_owner", owner_path)
        assert spec is not None and spec.loader is not None
        owner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(owner)

        reader, writer = os.pipe()
        with os.fdopen(reader, "rb"), os.fdopen(writer, "wb") as sink:
            error = OSError(errno.EIO, "unrelated pipe flush failure")
            with patch.object(sink, "flush", side_effect=error):
                with self.assertRaises(OSError) as raised:
                    owner.finish_advisory_cli_stdout(sink)
            self.assertIs(raised.exception, error)
            self.assertFalse(sink.closed)

    def test_reminder_pipe_settlement_leaves_regular_files_alone(self) -> None:
        owner_path = MCP_POLICY.with_name("hook_common.py")
        spec = importlib.util.spec_from_file_location("reminder_stdout_owner", owner_path)
        assert spec is not None and spec.loader is not None
        owner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(owner)

        with tempfile.TemporaryFile() as target:
            with patch.object(target, "flush", side_effect=OSError(errno.EINVAL, "not a pipe")) as flush:
                owner.finish_advisory_cli_stdout(target)
            flush.assert_not_called()
            self.assertFalse(target.closed)


    def test_older_support_module_does_not_hide_a_healthy_reminder(self) -> None:
        # Only the optional CLI settlement symbol is absent; the old policy
        # imports and both existing output producers remain available.
        without_finish = MCP_POLICY.with_name("hook_common.py").read_text(encoding="utf-8")
        without_finish += "\nglobals().pop('finish_advisory_cli_stdout', None)\n"
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "hook_common.py").write_text(without_finish, encoding="utf-8")
            shutil.copyfile(MCP_POLICY, root / MCP_POLICY.name)
            for script in (MCP_REMINDER_PY, TURN_ANCHOR_PY):
                with self.subTest(script=script.name):
                    target = root / script.name
                    shutil.copyfile(script, target)
                    unchanged = run_hook(script, {})
                    mixed = run_hook(target, {})
                    self.assertTrue(unchanged.stdout)
                    self.assertEqual((mixed.returncode, mixed.stdout, mixed.stderr),
                                     (0, unchanged.stdout, ""))

    def test_standalone_does_not_swallow_unrelated_advisory_cleanup_error(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            shutil.copyfile(MCP_POLICY, root / MCP_POLICY.name)
            text = MCP_POLICY.with_name("hook_common.py").read_text(encoding="utf-8")
            text += "\ndef finish_advisory_cli_stdout(out):\n    raise OSError('sentinel unrelated cleanup failure')\n"
            (root / "hook_common.py").write_text(text, encoding="utf-8")
            for script in (MCP_REMINDER_PY, TURN_ANCHOR_PY):
                with self.subTest(script=script.name):
                    target = root / script.name
                    shutil.copyfile(script, target)
                    result = run_hook(target, {})
                    self.assertNotEqual(result.returncode, 0)
                    self.assertIn("sentinel unrelated cleanup failure", result.stderr)


if __name__ == "__main__":
    unittest.main()
