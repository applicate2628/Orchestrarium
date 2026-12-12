"""Pure receipt-manifest qualification; no installer or physical logic executes.

Only two AST-isolated pure functions are compiled. Finalizer assertions inspect
syntax and do not establish transaction, filesystem, or installation behavior.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
from pathlib import Path, PurePosixPath, PureWindowsPath
import unittest

SOURCE = Path(__file__).resolve().parents[1] / "scripts" / "production_installer.py"
PURE_NAMES = {"_canonical_lead_expected_manifest", "_tree_manifest_sha256"}


def _source_tree():
    return ast.parse(SOURCE.read_bytes())


def _function(tree, name):
    return next(node for node in tree.body
                if isinstance(node, ast.FunctionDef) and node.name == name)


def _calls(node, name):
    return [item for item in ast.walk(node)
            if isinstance(item, ast.Call)
            and ((isinstance(item.func, ast.Name) and item.func.id == name)
                 or (isinstance(item.func, ast.Attribute)
                     and item.func.attr == name))]


class ExpectedLeadManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tree = _source_tree()
        nodes = [_function(tree, name) for name in sorted(PURE_NAMES)]
        module = ast.fix_missing_locations(ast.Module(body=[
            ast.ImportFrom(module="__future__",
                           names=[ast.alias(name="annotations")], level=0),
            *nodes,
        ], type_ignores=[]))
        scope = {"hashlib": hashlib, "json": json, "re": re}
        exec(compile(module, "<pure-receipt-manifest>", "exec"), scope)
        cls.expected = staticmethod(scope["_canonical_lead_expected_manifest"])
        cls.digest = staticmethod(scope["_tree_manifest_sha256"])

    def test_unchanged_manifest_is_sorted_tuple(self):
        manifest = (("z/file", "z"), ("a/file", "a"))
        self.assertEqual(self.expected(manifest, PurePosixPath("/skills/lead")),
                         (("a/file", "a"), ("z/file", "z")))

    def test_empty_manifest(self):
        self.assertEqual(self.expected((), PurePosixPath("/skills/lead")), ())

    def test_bound_inside_removal_only(self):
        lead = PurePosixPath("/skills/lead")
        manifest = (("keep", "k"), ("scripts/retired.py", "a" * 64))
        self.assertEqual(self.expected(
            manifest, lead, ((lead / "scripts/retired.py", "a" * 64),)),
            (("keep", "k"),))

    def test_outside_removals_are_ignored(self):
        lead = PurePosixPath("/skills/lead")
        manifest = (("keep", "k"),)
        reclaimed = ((PurePosixPath("/other/keep"), "wrong"),
                     (PurePosixPath("/skills/lead-other/keep"), "wrong"))
        self.assertEqual(self.expected(manifest, lead, reclaimed), manifest)

    def test_wrong_digest_refused(self):
        lead = PurePosixPath("/skills/lead")
        with self.assertRaisesRegex(
                ValueError, "^E_MUTABLE_PATH_POSTCONDITION: unbound Lead reclamation$"):
            self.expected((("retired", "a" * 64),), lead,
                          ((lead / "retired", "b" * 64),))

    def test_matching_but_malformed_reclamation_digest_refused(self):
        lead = PurePosixPath("/skills/lead")
        for digest in ("r", "g" * 64, "a" * 63, "A" * 64, None):
            with self.subTest(digest=digest):
                with self.assertRaisesRegex(ValueError, "unbound Lead reclamation"):
                    self.expected((("retired", digest),), lead,
                                  ((lead / "retired", digest),))

    def test_missing_member_refused(self):
        lead = PurePosixPath("/skills/lead")
        with self.assertRaisesRegex(ValueError, "unbound Lead reclamation"):
            self.expected((("keep", "k"),), lead, ((lead / "missing", "a" * 64),))

    def test_duplicate_removal_refused(self):
        lead = PurePosixPath("/skills/lead")
        removal = (lead / "retired", "a" * 64)
        with self.assertRaisesRegex(ValueError, "unbound Lead reclamation"):
            self.expected((("retired", "a" * 64),), lead, (removal, removal))

    def test_success_does_not_modify_inputs(self):
        lead = PurePosixPath("/skills/lead")
        manifest = [["z", "z"], ["retired", "a" * 64], ["a", "a"]]
        reclaimed = [(lead / "retired", "a" * 64)]
        snapshot = [row[:] for row in manifest]
        removals = reclaimed[:]
        self.expected(manifest, lead, reclaimed)
        self.assertEqual(manifest, snapshot)
        self.assertEqual(reclaimed, removals)

    def test_refusal_does_not_modify_inputs(self):
        lead = PurePosixPath("/skills/lead")
        manifest = [["first", "f" * 64], ["keep", "k"]]
        reclaimed = [(lead / "first", "f" * 64), (lead / "absent", "a" * 64)]
        snapshot = [row[:] for row in manifest]
        removals = reclaimed[:]
        with self.assertRaises(ValueError):
            self.expected(manifest, lead, reclaimed)
        self.assertEqual(manifest, snapshot)
        self.assertEqual(reclaimed, removals)

    def test_windows_relative_keys_use_forward_slashes(self):
        lead = PureWindowsPath("Q:/synthetic/skills/lead")
        self.assertEqual(self.expected(
            (("scripts/retired.py", "a" * 64), ("keep", "k")), lead,
            ((lead / "scripts" / "retired.py", "a" * 64),
             (PureWindowsPath("R:/elsewhere/keep"), "wrong"))),
            (("keep", "k"),))

    def test_path_flavors_preserve_their_case_rules(self):
        windows = PureWindowsPath("Q:/synthetic/Lead")
        self.assertEqual(self.expected(
            (("old", "a" * 64),), windows,
            ((PureWindowsPath("q:/SYNTHETIC/lead/old"), "a" * 64),)), ())
        posix = PurePosixPath("/synthetic/Lead")
        self.assertEqual(self.expected(
            (("old", "a" * 64),), posix,
            ((PurePosixPath("/synthetic/lead/old"), "a" * 64),)),
            (("old", "a" * 64),))

    def test_digest_uses_existing_tagged_json_encoding(self):
        for members in ((), (("a", "a" * 64),),
                        (("nested/\u00e9", "b" * 64), ("z", "c" * 64))):
            with self.subTest(members=members):
                encoded = json.dumps(
                    ["orchestrarium.tree-manifest.sha256.v2", members],
                    ensure_ascii=True, separators=(",", ":")).encode("ascii")
                self.assertEqual(self.digest(members),
                                 hashlib.sha256(encoded).hexdigest())

    def test_digest_preserves_member_order_and_boundaries(self):
        first = (("a", "bc"), ("d", "ef"))
        self.assertNotEqual(self.digest(first), self.digest(tuple(reversed(first))))
        self.assertNotEqual(self.digest((("a", "bc"),)),
                            self.digest((("ab", "c"),)))


class FinalizerStaticWiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.node = _function(_source_tree(), "_finalize_canonical_lead_receipt")

    def test_dry_run_returns_before_manifest_work(self):
        executable = [n for n in self.node.body
                      if not (isinstance(n, ast.Expr)
                              and isinstance(n.value, ast.Constant))]
        first = executable[0]
        self.assertIsInstance(first, ast.If)
        self.assertEqual(ast.unparse(first.test), "owner.dry_run")
        self.assertIsInstance(first.body[0], ast.Return)

    def test_expected_manifest_uses_pure_helper(self):
        calls = _calls(self.node, "_canonical_lead_expected_manifest")
        self.assertEqual(len(calls), 1)
        self.assertEqual([ast.unparse(arg) for arg in calls[0].args],
                         ["plan.stage.manifest", "lead", "reclaimed"])

    def test_lead_uses_shared_admitted_reader(self):
        calls = _calls(self.node, "_admitted_tree_manifest")
        self.assertEqual(len(calls), 1)
        self.assertEqual(ast.unparse(calls[0]),
                         "_admitted_tree_manifest(owner.transaction, lead, ignore_runtime_cache=True)")
        for name in ("_stage_tree_manifest", "_admitted_mutation_image",
                     "_image_file_bytes"):
            self.assertEqual(_calls(self.node, name), [])

    def test_every_hash_uses_the_compared_actual_manifest(self):
        hashes = _calls(self.node, "_tree_manifest_sha256")
        self.assertTrue(hashes)
        self.assertTrue(all(ast.unparse(call) == "_tree_manifest_sha256(actual)" for call in hashes))
        self.assertEqual(len(hashes[0].args), 1)
        actual = hashes[0].args[0]
        self.assertIsInstance(actual, ast.Name)
        self.assertEqual(actual.id, "actual")
        comparisons = [n for n in ast.walk(self.node)
                       if isinstance(n, ast.Compare)
                       and any(isinstance(op, ast.NotEq) for op in n.ops)
                       and any(isinstance(v, ast.Name) and v.id == actual.id
                               for v in [n.left, *n.comparators])]
        self.assertEqual(len(comparisons), 1)
        for call in hashes:
            self.assertLess(comparisons[0].lineno, call.lineno)
        self.assertEqual(_calls(self.node, "_tree_sha256"), [])
        scans = _calls(self.node, "_admitted_tree_manifest")
        self.assertEqual(len(scans), 1)
        assignment = next(n for n in self.node.body
                          if isinstance(n, ast.Assign) and n.value is scans[0])
        self.assertEqual([ast.unparse(t) for t in assignment.targets], ["actual"])
        for scan in scans:
            keywords = {kw.arg: kw.value for kw in scan.keywords}
            self.assertEqual(ast.literal_eval(keywords["ignore_runtime_cache"]), True)

    def test_receipt_writer_tail_is_retained(self):
        for name in ("_lead_receipt_bytes",
                     "create_file", "replace_exact_file"):
            self.assertEqual(len(_calls(self.node, name)), 1, name)
        currentness = _calls(self.node, "_assert_lead_receipt_current")
        self.assertEqual(len(currentness), 2)
        self.assertTrue(all(ast.unparse(call) ==
            "_assert_lead_receipt_current(plan.lead_receipt, receipt_path, owner.transaction)"
            for call in currentness))
        self.assertLess(currentness[0].lineno, _calls(self.node, "create_file")[0].lineno)
        self.assertGreater(currentness[1].lineno, _calls(self.node, "replace_exact_file")[0].lineno)
        text = ast.unparse(self.node)
        self.assertIn("published is None or published[0] != payload", text)
        self.assertIn("E_CANONICAL_LEAD_RECEIPT_DRIFT: receipt publication", text)
        self.assertIn("prior_receipt = plan.lead_receipt.observed", text)
        self.assertIn("relative = target.relative_to(owner.anchor) / _LEAD_RECEIPT_NAME", text)
        self.assertIn("owner.create_file(relative, payload)", text)
        self.assertIn(
            "owner.replace_exact_file(relative, hashlib.sha256(prior_receipt[0]).hexdigest(), payload)",
            text)


class AdmittedManifestStaticWiringTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = _source_tree()
        cls.node = _function(cls.tree, "_admitted_tree_manifest")
        cls.apply = _function(cls.tree, "_apply_canonical_skills_plan")

    def test_shared_reader_has_exact_gating_and_single_traversal(self):
        # Parse the approved body only. Never compile or invoke this reader.
        expected = ast.parse("""
storage_path = Path(os.path.abspath(path))
read_file = None
if transaction.enabled:
    image = _admitted_mutation_image(transaction, storage_path)
    read_file = lambda member: transaction._image_file_bytes(member, image.get(member))
return _stage_tree_manifest(storage_path, ignore_runtime_cache=ignore_runtime_cache, read_file=read_file)
""")
        body = [n for n in self.node.body
                if not (isinstance(n, ast.Expr)
                        and isinstance(n.value, ast.Constant)
                        and isinstance(n.value.value, str))]
        self.assertEqual([ast.dump(n) for n in body],
                         [ast.dump(n) for n in expected.body])
        args = self.node.args
        self.assertEqual([a.arg for a in args.args], ["transaction", "path"])
        self.assertEqual([a.arg for a in args.kwonlyargs], ["ignore_runtime_cache"])
        self.assertEqual([ast.literal_eval(n) for n in args.kw_defaults], [False])
        self.assertEqual(args.defaults, [])
        self.assertEqual(args.posonlyargs, [])
        self.assertIsNone(args.vararg)
        self.assertIsNone(args.kwarg)

    def test_admitted_reader_consumers(self):
        consumers = [(node.name, call) for node in self.tree.body
                     if isinstance(node, ast.FunctionDef)
                     for call in _calls(node, "_admitted_tree_manifest")]
        self.assertEqual(sorted(name for name, _ in consumers),
                         ["_apply_canonical_skills_plan",
                          "_finalize_canonical_lead_receipt",
                          "_same_transaction_lead_update",
                          "_selected_lead_prior_files"])

    def test_ordinary_tuple_branch_and_selection_bypasses(self):
        loop = next(n for n in ast.walk(self.apply)
                    if isinstance(n, ast.For)
                    and ast.unparse(n.iter) == "plan.nonlead_expected")
        expected = ast.parse("""
for name, digest in plan.nonlead_expected:
    member = next((skill for skill in plan.skills if skill.name == name and skill.managed_after is not None), None)
    if member is not None:
        _assert_canonical_member_state(member, target / name, after=True, transaction=owner.transaction)
        continue
    if plan.member_selection is not None:
        continue
    if isinstance(digest, tuple):
        if _admitted_tree_manifest(owner.transaction, target / name, ignore_runtime_cache=True) != digest:
            raise ValueError(f"E_MUTABLE_PATH_POSTCONDITION: non-Lead {name}")
    else:
        raise ValueError("E_LEGACY_TREE_WITNESS_UNAVAILABLE: " + name)
""").body[0]
        self.assertEqual(ast.dump(loop), ast.dump(expected))
        calls = _calls(self.apply, "_admitted_tree_manifest")
        self.assertEqual(len(calls), 1)
        for name in ("_stage_tree_manifest", "_admitted_mutation_image"):
            self.assertEqual(_calls(self.apply, name), [])
        container = next(n for n in ast.walk(self.apply)
                         if isinstance(n, ast.If) and loop in n.body)
        self.assertEqual(ast.unparse(container.test), "not owner.dry_run")
        self.assertEqual(_calls(loop, "_image_file_bytes"), [])

        # Only the selected file effect can read a witnessed, unstaged source.
        skill_loop = next(n for n in self.apply.body if isinstance(n, ast.For)
                          and ast.unparse(n.iter) == "plan.skills")
        managed = next(n for n in skill_loop.body if isinstance(n, ast.If)
                       and ast.unparse(n.test) == "skill.managed_before is not None")
        selection = next(n for n in managed.body if isinstance(n, ast.For)
                         and ast.unparse(n.iter) == "skill.selection")
        bindings = [n for n in ast.walk(self.apply) if isinstance(n, ast.Assign)
                    and any(ast.unparse(t) == "source_nodes" for t in n.targets)]
        self.assertEqual([ast.unparse(n) for n in bindings], [
            "source_nodes = dict(skill.source_witnesses) if plan.stage is None else None",
        ])
        self.assertIn(bindings[0], managed.body)
        self.assertLess(bindings[0].lineno, selection.lineno)
        selected = ast.parse("""
for relative, value in skill.selection:
    if value == "directory" or before.get(relative) == value:
        continue
    _assert_canonical_member_state(skill, target / skill.name, after=False, transaction=owner.transaction)
    member = relative_root / relative
    if value is None:
        if before.get(relative) != "directory":
            owner.remove_exact_file(member, before[relative])
    else:
        source = skill.source / relative
        payload = (source.read_bytes() if source_nodes is None else
                   _InstallTransaction._image_file_bytes(source, source_nodes.get(source)))
        if relative in before:
            owner.migrate_exact_file(member, before[relative], payload, retention_parent=target_relative.parent)
        else:
            owner.create_file(member, payload)
""").body[0]
        self.assertEqual(ast.dump(selection), ast.dump(selected))
        self.assertEqual(_calls(self.apply, "_image_file_bytes"),
                         _calls(selection, "_image_file_bytes"))

        transaction = next(n for n in self.tree.body if isinstance(n, ast.ClassDef)
                           and n.name == "_InstallTransaction")
        reader = _function(transaction, "_image_file_bytes")
        checked_read = ast.parse("""
if node is None or node.kind != "file":
    raise ValueError("E_ROLLBACK_RESTORE_BLOCKED_BY_IDENTITY: unknown image file")
with _InstallTransaction._copy_reference(member, node) as (descriptor, _bound):
    payload = _InstallTransaction._descriptor_bytes(descriptor, path=member)
    if hashlib.sha256(payload).hexdigest() != node.data:
        raise ValueError(bytes_changed_message)
    return payload
""").body
        self.assertEqual([ast.dump(n) for n in reader.body],
                         [ast.dump(n) for n in checked_read])


class ManagedMemberStaticWiringTests(unittest.TestCase):
    """Syntax-only contract: never compile, invoke, or mock the member check."""

    @classmethod
    def setUpClass(cls):
        cls.tree = _source_tree()
        cls.node = _function(cls.tree, "_assert_canonical_member_state")

    def test_source_and_composed_image_remain_before_after_only_reader(self):
        expected = ast.parse("""
assert skill.managed_before is not None and skill.managed_after is not None and skill.selection is not None
_assert_canonical_member_source_current(skill)
if any(not _InstallTransaction._point_matches(path, node) for path, node in skill.container_witnesses):
    raise ValueError("E_CANONICAL_SKILLS_RECEIPT_DRIFT: member container identity")
original = dict(skill.installed_witnesses)
expected = dict(skill.managed_after if after else skill.managed_before)
changed = {installed / relative for relative, value in skill.selection if dict(skill.managed_before).get(relative) != value}
current_image = dict(original)
if transaction is not None:
    for record in transaction._slice_a_migrated:
        path = record.leaf_path
        if path not in changed:
            continue
        old = original.get(path)
        if old is None or old.python_identity != record.old_identity or old.data != record.old_digest:
            raise ValueError("E_CANONICAL_SKILLS_RECEIPT_DRIFT: migration origin")
        if _InstallTransaction._point_matches(path, record.new_current, check_file_content=True):
            current_image[path] = record.new_current
    for effect in transaction._effects:
        if effect.path not in changed or (effect.published_state is None and effect.retained_state is None):
            continue
        old = original.get(effect.path)
        if effect.before != ({effect.path: old} if old is not None else {}):
            raise ValueError("E_CANONICAL_SKILLS_RECEIPT_DRIFT: selected effect origin")
        transaction.assert_effect_current(effect)
        current_image.pop(effect.path, None)
        current_image.update(effect.actual)
    for record in transaction._slice_a_created:
        if record.leaf_path in changed and not record.consumed:
            if record.leaf_path in original:
                raise ValueError("E_CANONICAL_SKILLS_RECEIPT_DRIFT: creator replaced existing member")
            current_image[record.leaf_path] = record.current_node
if transaction is not None or not after:
    if not _InstallTransaction._image_matches(installed, current_image):
        raise ValueError(f"E_CANONICAL_SKILLS_RECEIPT_DRIFT: selected native state {skill.name}")
if not after:
    return
for path, node in original.items():
    relative = path.relative_to(installed).as_posix()
    if transaction is None and (path not in changed or node.kind == "directory"):
        if not _InstallTransaction._point_matches(path, node, check_file_content=True):
            raise ValueError(f"E_CANONICAL_SKILLS_RECEIPT_DRIFT: protected or unselected {skill.name}/{relative}")
    if path == installed or relative in expected:
        continue
    if node.kind != "directory" and path in changed:
        continue
    if node.kind == "directory" and path.name == "__pycache__" or _is_ordinary_runtime_cache_file(Path(relative), path.lstat()):
        continue
    if node.kind == "directory" or path not in changed:
        expected[relative] = "directory" if node.kind == "directory" else node.data
""")
        body = self.node.body
        self.assertIsInstance(body[0], ast.Expr)
        self.assertIsInstance(body[0].value, ast.Constant)
        self.assertIsInstance(body[0].value.value, str)
        # This exact prefix pins source/currentness checks, migration/effect/
        # creator composition, the before-only return, and expected augmentation.
        self.assertEqual([ast.dump(n) for n in body[1:-5]],
                         [ast.dump(n) for n in expected.body])

    def test_only_enabled_transaction_binds_composed_image_and_exact_tail(self):
        expected = ast.parse("""
read_file = None
if transaction is not None and transaction.enabled:
    read_file = lambda member: transaction._image_file_bytes(member, current_image.get(member))
actual = dict(_stage_tree_manifest(installed, ignore_runtime_cache=True, read_file=read_file))
if actual != expected:
    raise ValueError(f"E_CANONICAL_SKILLS_RECEIPT_DRIFT: managed postcondition {skill.name}")
return current_image if transaction is not None else None
""")
        # Without an enabled transaction, read_file remains None. The
        # callback uses the composed image, never a fresh admission or original.
        self.assertEqual([ast.dump(n) for n in self.node.body[-5:]],
                         [ast.dump(n) for n in expected.body])
        self.assertEqual(len(_calls(self.node, "_stage_tree_manifest")), 1)
        self.assertEqual(len(_calls(self.node, "_image_file_bytes")), 1)
        self.assertEqual(_calls(self.node, "_admitted_tree_manifest"), [])
        self.assertEqual(_calls(self.node, "_admitted_mutation_image"), [])
        stores = [n for n in ast.walk(self.node)
                  if isinstance(n, ast.Name) and n.id == "read_file"
                  and isinstance(n.ctx, ast.Store)]
        self.assertEqual(len(stores), 2)

    def test_transaction_default_and_projection_callers_remain_unbound(self):
        args = self.node.args
        self.assertEqual([a.arg for a in args.args], ["skill", "installed"])
        self.assertEqual([a.arg for a in args.kwonlyargs], ["after", "transaction"])
        self.assertIsNone(args.kw_defaults[0])
        self.assertEqual(ast.dump(args.kw_defaults[1]),
                         ast.dump(ast.Constant(value=None)))
        self.assertEqual(args.defaults, [])
        self.assertEqual(args.posonlyargs, [])
        self.assertIsNone(args.vararg)
        self.assertIsNone(args.kwarg)
        expected = {
            "_assert_skill_projection_plan_current":
                "_assert_canonical_member_state(member, item.canonical_target, after=True)",
            "_assert_codex_legacy_canonical_current":
                "_assert_canonical_member_state(canonical, item.canonical_target, after=True)",
        }
        for name, call in expected.items():
            with self.subTest(caller=name):
                calls = _calls(_function(self.tree, name),
                               "_assert_canonical_member_state")
                self.assertEqual([ast.unparse(n) for n in calls], [call])

    def test_projection_guard_delegates_currentness_to_its_new_owner(self):
        wrapper = _function(self.tree, "_assert_codex_legacy_skill_projection_plan_current")
        calls = _calls(wrapper, "_assert_codex_legacy_canonical_current")
        self.assertEqual([ast.unparse(call) for call in calls], [
            "_assert_codex_legacy_canonical_current(plan, canonical_plan, dry_run=dry_run, finalized_lead_digest=finalized_lead_digest)"
        ])

    def test_all_member_callers_preserve_transaction_and_phase(self):
        callers = [(node.name, ast.unparse(call))
                   for node in self.tree.body if isinstance(node, ast.FunctionDef)
                   for call in _calls(node, "_assert_canonical_member_state")]
        expected = [
            ("_assert_canonical_skills_plan_current",
             "_assert_canonical_member_state(skill, target / skill.name, after=False, transaction=transaction)"),
            ("_apply_canonical_skills_plan",
             "_assert_canonical_member_state(skill, target / skill.name, after=False, transaction=owner.transaction)"),
            ("_apply_canonical_skills_plan",
             "_assert_canonical_member_state(skill, target / skill.name, after=False, transaction=owner.transaction)"),
            ("_apply_canonical_skills_plan",
             "_assert_canonical_member_state(skill, target / skill.name, after=True, transaction=owner.transaction)"),
            ("_apply_canonical_skills_plan",
             "_assert_canonical_member_state(member, target / name, after=True, transaction=owner.transaction)"),
            ("_apply_canonical_skills_plan",
             "_assert_canonical_member_state(skill, target / skill.name, after=True, transaction=owner.transaction)"),
            ("_assert_skill_projection_plan_current",
             "_assert_canonical_member_state(member, item.canonical_target, after=True)"),
            ("_assert_codex_legacy_canonical_current",
             "_assert_canonical_member_state(canonical, item.canonical_target, after=True)"),
            ("_record_provider_install",
             "_assert_canonical_member_state(member, skill_root, after=True, transaction=transaction)"),
            ("_update_owned_skill",
             "_assert_canonical_member_state(member, installed, after=True, transaction=transaction)"),
        ]
        self.assertCountEqual(callers, expected)

        selected = _function(self.tree, "_update_owned_skill")
        admission = [n for n in selected.body if isinstance(n, ast.Assign)
                     and [ast.unparse(t) for t in n.targets] == ["transaction"]]
        self.assertEqual([ast.unparse(n) for n in admission], [
            "transaction = _InstallTransaction(paths, enabled=True)",
        ])
        scopes = [n for n in ast.walk(selected) if isinstance(n, ast.With)
                  and [ast.unparse(item.context_expr) for item in n.items] == ["transaction"]]
        self.assertEqual(len(scopes), 1)
        self.assertLess(admission[0].lineno, scopes[0].lineno)
        tail = ast.parse("""
assert_receipts(owner, skills_owner, receipt_node, prior.native_node, receipt_before, prior.payload)
_apply_canonical_skills_plan(plan, skills, skills_owner, root=root)
final_node = _publish_bound_provider_receipt(owner, receipt, receipt_node, receipt_parents, receipt_before, receipt_after)
_assert_canonical_member_state(member, installed, after=True, transaction=transaction)
assert_receipts(owner, skills_owner, final_node, _admitted_mutation_image(transaction, map_path).get(map_path),
                receipt_after, map_after)
transaction.commit()
""").body
        self.assertEqual([ast.dump(n) for n in scopes[0].body[-len(tail):]],
                         [ast.dump(n) for n in tail])


if __name__ == "__main__":
    unittest.main()
