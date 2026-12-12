from __future__ import annotations

import hashlib
import json
import shutil
import tempfile
import tomllib
import unittest
from pathlib import Path

from _module_loading_support import load_module

ROOT = Path(__file__).resolve().parents[1]
OLD, CURRENT = "gpt-6.2-astra", "gpt-6.3-astra"
ROLES = ("algorithm-scientist", "computational-scientist")
AUTH = {"taskClass": "critical-design", "scope": "native science fixture", "approvalReference": "synthetic"}


class AstraStockDefaultsTests(unittest.TestCase):
    def setUp(self):
        self.resolver = load_module(ROOT / "scripts/resolve-agents-mode.py", "astra_stock_default_fixture")

    def describe(self, role, observations=None, root=ROOT):
        return self.resolver.describe_ordinary_native_role_options(role, "critical-design", {
            "explicitModelControl": True, "explicitReasoningEffortControl": True, **(observations or {}),
        }, repo_root=root)

    def resolve(self, desc, **kwargs):
        return self.resolver.resolve_ordinary_native_dispatch(
            desc, caller_rationale="synthetic fixture", approved_execution_scope={"read": True}, **kwargs,
        )

    def test_all_astra_profiles_and_native_scientists_default_to_63(self):
        agents = ROOT / "src.codex/agents"
        raw_policy = (ROOT / "shared/role-routing-policy.v1.json").read_bytes()
        policy = json.loads(raw_policy)
        manifest = json.loads((agents / "orchestrarium-role-manifest.json").read_bytes())
        self.assertEqual(manifest["policySha256"], hashlib.sha256(raw_policy).hexdigest())
        for name in ("medium", "high", "xhigh", "max"):
            with self.subTest(profile=name):
                self.assertEqual(policy["profiles"][f"astra-{name}"]["codexModel"], CURRENT)
                self.assertEqual(policy["profiles"][f"astra-{name}"]["effort"], name)
        for role in ROLES:
            with self.subTest(role=role):
                raw_role = (agents / f"{role}.toml").read_bytes()
                self.assertEqual(manifest["roles"][role]["sha256"], hashlib.sha256(raw_role).hexdigest())
                self.assertEqual(tomllib.loads(raw_role.decode("utf-8"))["model"], CURRENT)
                desc = self.describe(role)
                self.assertEqual(desc["defaultModel"], CURRENT)
                self.assertEqual(desc["options"][0]["hostCapability"], "capability-unknown")

    def test_exact_older_host_or_explicit_older_request_keeps_prior_owner(self):
        role = ROLES[0]
        old = {"reportedModelEfforts": {OLD: ["high"]}}
        both = {"reportedModelEfforts": {OLD: ["high"], CURRENT: ["high"]}}
        desc = self.describe(role, old)
        self.assertEqual(desc["defaultModel"], OLD)
        resolved = self.resolve(desc, astra_task_authorization=AUTH)
        self.assertEqual(resolved["invocation"]["model"], OLD)
        desc = self.describe(role, both)
        self.assertEqual(desc["defaultModel"], CURRENT)
        legacy = self.resolve(desc, astra_task_authorization=AUTH)
        self.assertEqual(legacy["status"], "denied")
        self.assertNotIn("invocation", legacy)
        current = self.resolve(desc, astra_task_authorization={**AUTH, "model": CURRENT})
        self.assertEqual(current["invocation"]["model"], CURRENT)
        explicit = self.resolve(desc, requested_model=OLD, requested_effort="high",
                                preference_deviation_reason="authorized exact older tuple",
                                astra_task_authorization=AUTH)
        self.assertEqual(explicit["invocation"]["model"], OLD)
        unpaired = self.describe(role, {"reportedModels": [OLD], "reportedEfforts": ["high"]})
        self.assertEqual(unpaired["status"], "denied")

    def test_installer_preserves_existing_older_role_and_router_honors_its_pin(self):
        installer = load_module(ROOT / "scripts/production_installer.py", "astra_stock_installer_fixture")
        with tempfile.TemporaryDirectory(prefix="orche-astra-stock-default-") as folder:
            work = Path(folder)
            stock = ROOT / "src.codex/agents"
            target = work / "installed" / "agents"
            target.mkdir(parents=True)
            role = ROLES[0]
            old_path = target / f"{role}.toml"
            default = (stock / old_path.name).read_bytes()
            old = default.replace(b'model = "gpt-6.3-astra"', b'model = "gpt-6.2-astra"')
            old_path.write_bytes(old)
            saved = old_path.read_bytes()
            plan = installer._preflight_codex_native_roles(ROOT, stock, target, target.parent / "config.toml")
            row = {r.relative_path.stem: r for r in plan.role_files}
            self.assertTrue(row[role].configured)
            self.assertEqual(row[role].payload, saved)
            self.assertEqual(old_path.read_bytes(), saved)
            self.assertEqual(tomllib.loads(row[ROLES[1]].payload.decode("utf-8"))["model"], CURRENT)
            fixture = work / "source"
            agents = fixture / "src.codex/agents"
            shutil.copytree(stock, agents)
            (agents / old_path.name).write_bytes(saved)
            (fixture / "shared").mkdir()
            shutil.copyfile(ROOT / "shared/role-routing-policy.v1.json", fixture / "shared/role-routing-policy.v1.json")
            unknown = self.describe(role, root=fixture)
            self.assertEqual(unknown["defaultModel"], OLD)
            self.assertEqual(unknown["configurationProvenance"]["selectedControlSource"], "role-configuration")
            exact = next(o for o in unknown["options"] if (o["model"], o["effort"]) == (OLD, "high"))
            self.assertEqual(exact["hostCapability"], "capability-unknown")
            both = {"reportedModelEfforts": {OLD: ["high"], CURRENT: ["high"]}}
            resolved = self.resolve(self.describe(role, both, fixture), astra_task_authorization=AUTH)
            self.assertEqual(resolved["invocation"]["model"], OLD)
            only_current = self.describe(role, {"reportedModelEfforts": {CURRENT: ["high"]}}, fixture)
            denied = self.resolve(only_current, user_approved_launch=True)
            self.assertEqual(denied["status"], "denied")
            self.assertNotIn("invocation", denied)
