"""Bundled launch preflight uses installer arguments before retaining or dispatching."""
import importlib.util
import io
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class BundleIntentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.addClassCleanup(sys.path.__setitem__, slice(None), sys.path.copy())
        cls.launcher = load("lifetime_launcher_test", ROOT / "scripts/distribution/launch.py")
        cls.installer = load("lifetime_installer_test", ROOT / "install.py")

    def launch(self, args, lifetime=()):
        launcher = self.launcher
        exe, entry = Path(sys.executable), ROOT / "install.py"
        err, out = io.StringIO(), io.StringIO()
        with (patch.object(launcher, "resolve_launch", return_value=(exe, entry)),
              patch.object(launcher, "_distribution_module", return_value=self.installer),
              patch.object(launcher, "retain_bundle", return_value=(exe, entry)) as retain,
              patch.object(launcher, "_exec_child", return_value=0) as dispatch,
              redirect_stderr(err), redirect_stdout(out)):
            status = launcher.main([*lifetime, *args])
        self.last_stdout = out.getvalue()
        return status, retain.call_count, dispatch.call_count, err.getvalue()

    @property
    def lifetimes(self):
        return ((), ("--retain-to", str(ROOT / "never-created")), ("--permanent-runtime",))

    def test_preview_forms_share_lifetime_independence(self):
        for args in (["--clients", "codex", "--global", "--uninstall"],
                     ["--clients", "codex", "--global", "--materialize-legacy-skills"],
                     ["--clients", "codex", "--reviewed-hook-snapshot", "input.json",
                      "--reviewed-hook-snapshot-sha256", "a" * 64],
                     ["--sdk-setup", "codex", "--sdk-venv", "worker"]):
            for lifetime in self.lifetimes:
                with self.subTest(args=args, lifetime=lifetime):
                    self.assertEqual(self.launch(args, lifetime)[:3], (0, 0, 1))

    def test_parse_errors_report_owner_without_retention_or_dispatch(self):
        for args, token in (
            (["--clients", "codex", "--global", "--uninstall", "--not-a-real-option"], "--not-a-real-option"),
            (["--clients", "codex", "--", "--uninstall"], "--uninstall"),
            (["--sdk-setup", "codex", "--apply"], "--sdk-venv"),
            (["--clients", "unknown-client"], "unknown-client"),
            (["--clients", "codex", "--global", "--apply"], "--apply requires"),
            (["--clients", "codex", "--reviewed-hook-snapshot", "input", "--reviewed-hook-snapshot-sha256",
              "a" * 64, "--apply", "--dry-run"], "separate explicit Codex"),
            (["--clients", "codex", "claude", "--global", "--no-such-argument"], "--no-such-argument"),
        ):
            for lifetime in self.lifetimes:
                with self.subTest(args=args, lifetime=lifetime):
                    status, retained, dispatched, message = self.launch(args, lifetime)
                    self.assertEqual((status, retained, dispatched), (2, 0, 0))
                    self.assertIn(token, message)

    def test_potential_writes_still_require_explicit_lifetime(self):
        for args in (["--clients", "codex", "--target=--uninstall"],
                     ["--clients", "codex", "--global", "--uninstall", "--apply"],
                     ["--global", "--uninstall"],
                     ["--sdk-setup", "codex", "--sdk-venv", "worker", "--apply"]):
            with self.subTest(args=args):
                self.assertEqual(self.launch(args)[:3], (2, 0, 0))
                self.assertEqual(self.launch(args, self.lifetimes[1])[:3], (0, 1, 1))
                self.assertEqual(self.launch(args, self.lifetimes[2])[:3], (0, 0, 1))

    def test_shared_hook_preview_still_requires_the_permanent_runtime(self):
        args = ["--clients", "codex", "--global", "--shared-hook-runtime", "--dry-run"]
        self.assertEqual(self.launch(args)[:3], (2, 0, 0))
        self.assertEqual(self.launch(args, self.lifetimes[1])[:3], (2, 0, 0))
        self.assertEqual(self.launch(args, self.lifetimes[2])[:3], (0, 0, 1))

    def test_missing_owner_reports_dependency_and_never_retains_or_dispatches(self):
        missing = ModuleNotFoundError("no module", name="installation.missing_rules")
        for lifetime in self.lifetimes:
            with self.subTest(lifetime=lifetime), patch.object(self.installer, "bundle_intent", side_effect=missing):
                code, retained, dispatched, message = self.launch(["--clients", "codex", "--uninstall"], lifetime)
                self.assertEqual((code, retained, dispatched), (2, 0, 0))
                self.assertIn("installation.missing_rules", message)

    def test_provider_only_refusal_precedes_retention(self):
        args = ["--clients", "antigravity", "--global", "--replace-codex-document", "a" * 64 + ":0:1"]
        for lifetime in self.lifetimes:
            with self.subTest(lifetime=lifetime):
                code, retained, dispatched, err = self.launch(args, lifetime)
                self.assertEqual((code, retained, dispatched), (1, 0, 0))
                self.assertIn("Antigravity projection", err)

    def test_static_sdk_refusals_preserve_native_output(self):
        for lifetime in self.lifetimes:
            with self.subTest(lifetime=lifetime):
                code, retained, dispatched, err = self.launch(
                    ["--sdk-setup", "grok", "--sdk-venv", "worker", "--apply"], lifetime)
                self.assertEqual((code, retained, dispatched), (2, 0, 0))
                self.assertEqual(self.last_stdout.rstrip(), self.installer.setup_guidance("grok", None))
                self.assertIn("No verified agent SDK package", err)
                code, retained, dispatched, err = self.launch(
                    ["--sdk-setup", "codex", "--sdk-venv=", "--apply"], lifetime)
                self.assertEqual((code, retained, dispatched), (2, 0, 0))
                self.assertIn("Specify --sdk-venv", err)

    def test_independent_client_previews_still_dispatch_in_original_order(self):
        args = ["--clients", "claude", "codex", "--global", "--dry-run",
                "--replace-codex-document", "a" * 64 + ":0:1"]
        for lifetime in self.lifetimes:
            with self.subTest(lifetime=lifetime):
                self.assertEqual(self.launch(args, lifetime)[:3], (0, 0, 1))
        out = io.StringIO()
        with (patch.object(self.installer, "_run_production", side_effect=[0, 1]) as call,
              redirect_stdout(out)):
            self.assertEqual(self.installer.main(args), 1)
        self.assertEqual([c.args[0] for c in call.call_args_list], ["codex", "claude"])
        self.assertIn("codex: PREVIEW COMPLETE (0)", out.getvalue())
        self.assertIn("claude: STOPPED (1)", out.getvalue())

    def test_selected_snapshot_completion_describes_actual_effect(self):
        args = ["--clients", "codex", "--reviewed-hook-snapshot", "input.json",
                "--reviewed-hook-snapshot-sha256", "a" * 64]
        for extra, label in [([], "PREVIEW COMPLETE"), (["--apply"], "COMPLETE")]:
            with self.subTest(extra=extra):
                out = io.StringIO()
                with patch.object(self.installer, "_run_production", return_value=0), redirect_stdout(out):
                    self.assertEqual(self.installer.main([*args, *extra]), 0)
                self.assertEqual(out.getvalue().strip(), f"codex: {label} (0)")

    def test_missing_classifier_callable_is_a_clean_refusal(self):
        for lifetime in self.lifetimes:
            with (self.subTest(lifetime=lifetime), patch.object(self.installer, "bundle_intent", None)):
                code, retained, dispatched, err = self.launch(["--clients", "codex", "--uninstall"], lifetime)
                self.assertEqual((code, retained, dispatched), (2, 0, 0))
                self.assertIn("bundle_intent", err)

    def test_mixed_implicit_preview_uses_same_no_copy_path(self):
        args = ["--clients", "codex", "claude", "--reviewed-hook-snapshot", "input",
                "--reviewed-hook-snapshot-sha256", "a" * 64]
        for lifetime in self.lifetimes:
            with self.subTest(lifetime=lifetime):
                self.assertEqual(self.launch(args, lifetime)[:3], (0, 0, 1))
        out = io.StringIO()
        with (patch.object(self.installer, "_run_production", side_effect=[0, 2]) as call,
              redirect_stdout(out)):
            self.assertEqual(self.installer.main(args), 2)
        self.assertEqual([c.args[0] for c in call.call_args_list], ["codex", "claude"])
        self.assertIn("codex: PREVIEW COMPLETE (0)", out.getvalue())
        self.assertIn("claude: STOPPED (2)", out.getvalue())

    def test_all_refused_or_mixed_possible_write_is_not_dispatched(self):
        for tail, expected, reason in [
            (["--global", "--apply"], 2, "--apply requires"),
            (["--global", "--replace-codex-document", "a" * 64 + ":0:1"],
             1, "E_CODEX_DOCUMENT_SELECTION_INVALID"),
        ]:
            for lifetime in self.lifetimes:
                with self.subTest(tail=tail, lifetime=lifetime):
                    code, retained, dispatched, err = self.launch(["--clients", "codex", "claude", *tail], lifetime)
                    self.assertEqual((code, retained, dispatched), (expected, 0, 0))
                    self.assertIn(reason, err)
