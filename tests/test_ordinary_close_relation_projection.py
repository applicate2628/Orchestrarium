"""Ordinary lifecycle close keeps unrelated optional metadata diagnostic."""

import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch


OWNER = Path(__file__).resolve().parents[1] / "scripts" / "mutate-work-item.py"
INSTANT = "2026-12-04T09:04:57Z"
CLOSURE = (
    f"Closed: {INSTANT}\nOutcome: Synthetic close accepted.\n"
    "Evidence: isolated fixture\nResidual risk: None in fixture.\n"
).encode("utf-8")
LEGACY_RELATION = b"Epic: none. Depends-on: none.\n"
ACTIVE_STATUS = b"""---
template: staged
status: active
started: 2026-12-04T08:00:00Z
updated: 2026-12-04T08:00:00Z
---

Task: Synthetic active record.
Current step: Verify closure.
Last result: Synthetic evidence retained.
Next action: Close when accepted.
Scope boundary: Isolated fixture only.
Owner: lead
Integration owner: lead
Evidence gate: Close verification
"""
NEIGHBOR_LOCATOR = "work-items/active/neighbor/status.md"
SELECTED_LOCATOR = "work-items/active/selected/status.md"


class OrdinaryCloseRelationProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = importlib.util.spec_from_file_location("ordinary_close_relation_owner", OWNER)
        cls.owner = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = cls.owner
        spec.loader.exec_module(cls.owner)
        cls.addClassCleanup(sys.modules.pop, spec.name)

    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory(prefix="ordinary-close-relation-"))
        self.root = Path(directory)
        self.work_items = self.root / "work-items"
        self.active = self.work_items / "active/selected"
        self.archive = self.work_items / "archive/2026-12/selected"
        self.readme = self.work_items / "README.md"
        self.neighbor = self.root / NEIGHBOR_LOCATOR
        self.selected = self.root / SELECTED_LOCATOR
        self.consumer = self.work_items / "active/receiver/evidence.md"
        for status in (self.selected, self.neighbor, self.consumer.with_name("status.md")):
            status.parent.mkdir(parents=True)
            status.write_bytes(ACTIVE_STATUS)
        self.evidence = b"# Verified\nSynthetic retained outcome.\n"
        (self.active / "evidence.md").write_bytes(self.evidence)
        self.manifest = self.active / "bug-dispositions.json"
        self.manifest.write_text(json.dumps({
            "schemaVersion": 1, "workItem": "selected", "closedAt": INSTANT, "bugs": [],
        }), encoding="utf-8")
        self.consumer_before = b"[Proof](../selected/evidence.md#verified)\nKeep this prose.\n"
        self.consumer_after = self.consumer_before.replace(
            b"../selected/", b"../../archive/2026-12/selected/"
        )
        self.consumer.write_bytes(self.consumer_before)
        self.roadmap = self.work_items / "roadmaps/roadmap-alpha.md"
        self.roadmap.parent.mkdir()
        self.roadmap.write_bytes(b"Format: roadmap-v1\nstatus: active\n")
        self.owner.refresh_readme(self.root)

    def snapshot(self):
        return {p.relative_to(self.work_items): p.read_bytes()
                for p in self.work_items.rglob("*") if p.is_file()}

    def close(self, **kwargs):
        return self.owner.close_item(
            self.root, "selected", CLOSURE, INSTANT,
            transition_read_admission="selected-native", **kwargs,
        )

    def assert_refused_unmodified(self, failure_id, *details, **kwargs):
        before = self.snapshot()
        with self.assertRaises(self.owner.LifecycleError) as failure:
            self.close(**kwargs)
        self.assertEqual(failure.exception.failure_id, failure_id)
        for detail in details:
            self.assertIn(detail, str(failure.exception))
        self.assertEqual(self.snapshot(), before)
        self.assertFalse(self.archive.exists())

    def test_unrelated_bad_optional_relation_keeps_full_close_and_replay(self):
        original = ACTIVE_STATUS + b"Roadmap: roadmap-alpha\n" + LEGACY_RELATION
        self.neighbor.write_bytes(original)
        ledger = self.owner._staged_admission_ledger_bytes("selected", ACTIVE_STATUS)
        (self.active / "agent-runs.jsonl").write_bytes(ledger)
        self.assertEqual(self.close(), self.archive)
        self.assertFalse(self.active.exists())
        self.assertEqual((self.archive / "evidence.md").read_bytes(), self.evidence)
        self.assertEqual(self.neighbor.read_bytes(), original)
        self.assertEqual(self.consumer.read_bytes(), self.consumer_after)
        receipt = json.loads((self.archive / "bug-dispositions-receipt.json").read_bytes())
        self.assertEqual(receipt["readmeSha256"], hashlib.sha256(self.readme.read_bytes()).hexdigest())
        self.assertEqual(receipt["linkMaintenance"]["consumers"][0]["source"], "active/receiver/evidence.md")
        settlement = json.loads((self.archive / "lifecycle-transition-receipt.json").read_bytes())
        self.assertEqual(settlement["ledgerSha256"], hashlib.sha256(ledger).hexdigest())
        self.assertEqual(settlement["readmeSha256"], receipt["readmeSha256"])
        blockers = self.readme.read_text(encoding="utf-8").split("## Blockers\n", 1)[1].split("\n## ", 1)[0]
        for detail in ("- [ ]", "WI-INVALID-SLUG", "epic", "active/neighbor/status.md",
                       "roadmaps/roadmap-alpha.md", hashlib.sha256(original).hexdigest()):
            self.assertIn(detail, blockers)
        self.owner.check_readme(self.root)
        complete = self.snapshot()
        before = self.readme.stat()
        self.assertEqual(self.close(), self.archive)
        after = self.readme.stat()
        self.assertEqual((after.st_dev, after.st_ino), (before.st_dev, before.st_ino))
        self.assertEqual(after.st_mtime_ns, before.st_mtime_ns)
        self.assertEqual(self.snapshot(), complete)
        with self.assertRaises(self.owner.LifecycleError) as audited:
            self.owner.audit(self.root)
        self.assertEqual(audited.exception.failure_id, "WI-INVALID-SLUG")
        self.assertIn(NEIGHBOR_LOCATOR, str(audited.exception))
        self.assertEqual(self.snapshot(), complete)

    def test_close_replay_repairs_stale_generated_board_only(self):
        ledger = self.owner._staged_admission_ledger_bytes("selected", ACTIVE_STATUS)
        (self.active / "agent-runs.jsonl").write_bytes(ledger)
        self.assertEqual(self.close(), self.archive)
        settled = self.snapshot()
        note = b"\nOperator note added after closure.\n"
        expected = self.readme.read_bytes() + note
        settled[Path("README.md")] = expected
        self.assertEqual(expected.count(b"## Blockers\n"), 1)
        self.readme.write_bytes(expected.replace(b"## Blockers\n", b"## Outdated\n"))

        self.assertEqual(self.close(), self.archive)
        self.assertEqual(self.snapshot(), settled)
        self.owner.check_readme(self.root)

    def test_close_replay_refuses_same_bytes_board_replacement(self):
        ledger = self.owner._staged_admission_ledger_bytes("selected", ACTIVE_STATUS)
        (self.active / "agent-runs.jsonl").write_bytes(ledger)
        self.assertEqual(self.close(), self.archive)
        settled = self.snapshot()
        render = self.owner._render_readme_bytes
        replacement = None

        def replace_after_first_render(*args, **kwargs):
            nonlocal replacement
            result = render(*args, **kwargs)
            if replacement is None:
                sibling = self.readme.with_name("replacement.tmp")
                sibling.write_bytes(settled[Path("README.md")])
                replacement = sibling.stat()
                sibling.replace(self.readme)
            return result

        with patch.object(self.owner, "_render_readme_bytes", replace_after_first_render):
            with self.assertRaises(self.owner.LifecycleError):
                self.close()
        self.assertIsNotNone(replacement)
        after = self.readme.stat()
        self.assertEqual((after.st_dev, after.st_ino), (replacement.st_dev, replacement.st_ino))
        self.assertEqual(self.snapshot(), settled)

    def test_rolls_back_close_and_incoming_rewrite_if_readme_commit_fails(self):
        self.neighbor.write_bytes(ACTIVE_STATUS + LEGACY_RELATION)
        self.assert_refused_unmodified("WI-README-STALE", inject_readme_failure=True)

    def test_selected_malformed_optional_relation_is_strict(self):
        self.selected.write_bytes(ACTIVE_STATUS + LEGACY_RELATION)
        self.assert_refused_unmodified("WI-INVALID-SLUG", SELECTED_LOCATOR, "epic")

    def test_malformed_optional_relation_with_proven_incoming_link_is_strict(self):
        self.neighbor.write_bytes(ACTIVE_STATUS + b"Epic: [Proof](../selected/evidence.md#verified)\n")
        # The malformed potential reference is rejected in board preflight.
        # Proven absence on a known incoming owner reaches its separate check.
        self.assert_refused_unmodified("WI-INVALID-SLUG", NEIGHBOR_LOCATOR, "epic")

    def test_invalid_incoming_consumer_owner_still_refuses(self):
        self.neighbor.write_bytes(ACTIVE_STATUS + LEGACY_RELATION)
        self.consumer.with_name("status.md").write_bytes(
            ACTIVE_STATUS.replace(b"status: active", b"status: invalid")
        )
        self.assert_refused_unmodified(
            "WI-CATEGORY-STATUS-INVALID", "incoming consumer work-items/active/receiver/evidence.md"
        )

    def test_unresolved_well_formed_relation_cannot_be_diagnosed_as_malformed(self):
        self.neighbor.write_bytes(ACTIVE_STATUS + b"Roadmap: missing-roadmap\n")
        self.assert_refused_unmodified("WI-REFERENCE-MISSING", "roadmap:missing-roadmap")

    def test_new_malformed_status_refuses_before_write(self):
        before = self.snapshot()
        with self.assertRaises(self.owner.LifecycleError) as refused:
            self.owner.update_status(self.root, "selected", ACTIVE_STATUS + LEGACY_RELATION)
        self.assertEqual(refused.exception.failure_id, "WI-INVALID-SLUG")
        self.assertEqual(self.snapshot(), before)



    def test_possible_unrelated_reference_is_not_an_absence_note(self):
        for line in (
            b"Epic: none. Depends-on: later-item.\n",
            b"Epic: none. Unrecognized: none.\n",
            b"Epic: none. Depends-on: none.\nDepends-on: none\n",
            b"Epic: another-epic\nEpic: none.\n",
            b"Epic: none. Depends-on: none.\nRoadmap: none. Depends-on: none.\n",
            b"Epic: [possible-reference][]\n",
            b"Epic: none..\n",
        ):
            with self.subTest(line=line):
                self.neighbor.write_bytes(ACTIVE_STATUS + line)
                before = self.snapshot()
                with self.assertRaises(self.owner.LifecycleError) as result:
                    self.owner.render_readme_bytes(self.root)
                self.assertEqual(result.exception.failure_id, "WI-INVALID-SLUG")
                self.assertEqual(self.snapshot(), before)

    def test_absence_only_compound_fields_preserve_other_resolved_relation(self):
        for key, label in ((b"Epic", "epic"), (b"Roadmap", "roadmap")):
            with self.subTest(field=label):
                old = ACTIVE_STATUS + key + b": none. Depends-on: none.\r\n"
                self.neighbor.write_bytes(old)
                snapshot = self.snapshot()
                board = self.owner.render_readme_bytes(self.root).decode("utf-8")
                self.assertIn(f"{label} must name a bare slug", board)
                self.assertIn(hashlib.sha256(old).hexdigest(), board)
                self.assertEqual(self.snapshot(), snapshot)

    def test_absence_note_on_incoming_link_owner_is_still_strict(self):
        record = self.consumer.with_name("status.md")
        record.write_bytes(ACTIVE_STATUS + LEGACY_RELATION)
        self.assert_refused_unmodified("WI-INVALID-SLUG", "incoming consumer", "epic")

    def test_duplicate_relations_are_order_independent_on_the_board(self):
        epic = self.work_items / "epics/another-epic.md"
        epic.parent.mkdir()
        epic.write_bytes(b"status: active\n")
        for label, target in ((b"Epic", b"another-epic"), (b"Roadmap", b"roadmap-alpha")):
            for first, second in ((target, b"none"), (b"none", target), (b"none", b"none")):
                with self.subTest(label=label, first=first, second=second):
                    self.neighbor.write_bytes(ACTIVE_STATUS + label + b": " + first + b"\n"
                                              + label.upper() + b": " + second + b"\n")
                    before = self.snapshot()
                    with self.assertRaises(self.owner.LifecycleError) as refused:
                        self.owner.render_readme_bytes(self.root)
                    self.assertEqual(refused.exception.failure_id, "WI-INVALID-SLUG")
                    self.assertIn(NEIGHBOR_LOCATOR, str(refused.exception))
                    self.assertIn("ambiguous optional relation", str(refused.exception))
                    self.assertEqual(self.snapshot(), before)

    def test_duplicate_relations_refuse_selected_and_incoming_owner_and_incoming_bytes(self):
        duplicate = ACTIVE_STATUS + b"Roadmap: roadmap-alpha\nRoadmap: none\n"
        self.selected.write_bytes(duplicate)
        self.assert_refused_unmodified("WI-INVALID-SLUG", SELECTED_LOCATOR, "roadmap")
        self.selected.write_bytes(ACTIVE_STATUS)
        self.consumer.with_name("status.md").write_bytes(duplicate)
        before = self.snapshot()
        # Check the actual incoming-owner boundary separately: board preflight
        # may find the same ambiguity earlier during an ordinary close.
        with self.assertRaises(self.owner.LifecycleError) as incoming:
            self.owner._close_link_active_owner_evidence(
                self.root, self.consumer, self.consumer_before, "active/receiver")
        self.assertEqual(incoming.exception.failure_id, "WI-INVALID-SLUG")
        for detail in ("incoming consumer", "active/receiver/evidence.md", "active/receiver/status.md"):
            self.assertIn(detail, str(incoming.exception))
        self.assertEqual(self.snapshot(), before)
        self.consumer.with_name("status.md").write_bytes(ACTIVE_STATUS)
        before = self.snapshot()
        with self.assertRaises(self.owner.LifecycleError) as new:
            self.owner.update_status(self.root, "selected", duplicate)
        self.assertEqual(new.exception.failure_id, "WI-INVALID-SLUG")
        self.assertEqual(self.snapshot(), before)

    def test_duplicate_relations_fail_full_audit_and_do_not_change_recovery_preimage(self):
        self.manifest.unlink()  # The synthetic pending close is independent of this audit.
        duplicate = ACTIVE_STATUS + b"Roadmap: none\nRoadmap: roadmap-alpha\n"
        self.selected.write_bytes(duplicate)
        before = self.snapshot()
        with self.assertRaises(self.owner.LifecycleError) as audit:
            self.owner.audit(self.root)
        self.assertEqual(audit.exception.failure_id, "WI-INVALID-SLUG")
        self.assertIn(SELECTED_LOCATOR, str(audit.exception))
        with self.assertRaises(self.owner.LifecycleError) as repair:
            self.owner.update_status(self.root, "selected", ACTIVE_STATUS + b"Roadmap: none\n",
                                     recover_from_sha256=hashlib.sha256(duplicate).hexdigest())
        self.assertIn("ambiguous optional relation", str(repair.exception))
        self.assertEqual(self.snapshot(), before)

    def test_relation_uniqueness_ignores_fences_and_unrelated_fields(self):
        self.neighbor.write_bytes(ACTIVE_STATUS + b"Roadmap: roadmap-alpha\n"
            b"~~~text\nRoadmap: none\nEpic: untrusted\n~~~\n"
            b"Depends-on: first\nDepends-on: second\nNotes: original\nNotes: later\n")
        before = self.snapshot()
        board = self.owner.render_readme_bytes(self.root)
        self.assertIn(b"[roadmap](roadmaps/roadmap-alpha.md)", board)
        self.assertNotIn(b"ambiguous optional relation", board)
        self.assertEqual(self.snapshot(), before)

    def test_update_missing_proposed_target_is_rejected_before_any_write(self):
        before = self.snapshot()
        with self.assertRaises(self.owner.LifecycleError) as refused:
            self.owner.update_status(self.root, "selected", ACTIVE_STATUS + b"Roadmap: absent-roadmap\n")
        self.assertEqual(refused.exception.failure_id, "WI-REFERENCE-MISSING")
        self.assertIn("roadmap:absent-roadmap", str(refused.exception))
        self.assertEqual(self.snapshot(), before)

    def test_update_valid_proposed_target_keeps_postcommit_refresh_distinct(self):
        proposed = ACTIVE_STATUS + b"Roadmap: roadmap-alpha\n"
        board_before = self.readme.read_bytes()
        with self.assertRaises(self.owner.LifecycleError) as stale:
            self.owner.update_status(self.root, "selected", proposed, inject_readme_failure=True)
        self.assertEqual(stale.exception.failure_id, "WI-README-STALE")
        self.assertIn("committed canonical state", str(stale.exception))
        self.assertEqual(self.selected.read_bytes(), proposed)
        self.assertEqual(self.readme.read_bytes(), board_before)
        self.owner.refresh_readme(self.root)
        self.assertIn(b"[roadmap](roadmaps/roadmap-alpha.md)", self.readme.read_bytes())

    def test_start_and_reopen_reject_missing_proposed_targets_without_creating_items(self):
        backlog = self.work_items / "backlog"
        backlog.mkdir()
        (backlog / "admitted.md").write_bytes(b"Status: candidate\n")
        proposed = ACTIVE_STATUS + b"Epic: absent-epic\n"
        before = self.snapshot()
        with self.assertRaises(self.owner.LifecycleError) as start:
            self.owner.start_item(self.root, "admitted", proposed)
        self.assertEqual(start.exception.failure_id, "WI-REFERENCE-MISSING")
        self.assertEqual(self.snapshot(), before)
        self.assertFalse((self.work_items / "active/admitted").exists())

        self.assertEqual(self.close(), self.archive)
        before = self.snapshot()
        with self.assertRaises(self.owner.LifecycleError) as reopen:
            self.owner.reopen_item(self.root, "selected", "successor", proposed + b"Reopens: selected\n")
        self.assertEqual(reopen.exception.failure_id, "WI-REFERENCE-MISSING")
        self.assertEqual(self.snapshot(), before)
        self.assertFalse((self.work_items / "active/successor").exists())

    def test_historical_status_recovery_refuses_missing_proposed_target_before_custody_writes(self):
        old = b"Lifecycle: active\nTask: Restore historical record.\n"
        self.selected.write_bytes(old)
        (self.active / "agent-runs.jsonl").write_bytes(b"")
        before = self.snapshot()
        with self.assertRaises(self.owner.LifecycleError) as refused:
            self.owner.update_status(self.root, "selected", ACTIVE_STATUS + b"Epic: absent-epic\n",
                                     recover_from_sha256=hashlib.sha256(old).hexdigest())
        self.assertEqual(refused.exception.failure_id, "WI-REFERENCE-MISSING")
        self.assertEqual(self.snapshot(), before)

    def test_new_target_with_two_physical_locations_refuses_before_write(self):
        archived = self.roadmap.parent / "archive/2026-12" / self.roadmap.name
        archived.parent.mkdir(parents=True)
        archived.write_bytes(b"status: closed\n")
        before = self.snapshot()
        with self.assertRaises(self.owner.LifecycleError) as refused:
            self.owner.update_status(self.root, "selected", ACTIVE_STATUS + b"Roadmap: roadmap-alpha\n")
        self.assertEqual(refused.exception.failure_id, "WI-CATEGORY-DUAL-LOCATION")
        self.assertEqual(self.snapshot(), before)

    def test_update_refuses_when_its_checked_target_changes_before_the_write(self):
        from unittest.mock import patch

        original = self.owner._preflight_readme
        before = self.snapshot()

        def change_fixture_after_projection(*args, **kwargs):
            original(*args, **kwargs)
            self.roadmap.write_bytes(b"Format: roadmap-v1\nstatus: active\nTask: Changed independently.\n")

        with patch.object(self.owner, "_preflight_readme", side_effect=change_fixture_after_projection):
            with self.assertRaises(self.owner.LifecycleError) as refused:
                self.owner.update_status(self.root, "selected", ACTIVE_STATUS + b"Roadmap: roadmap-alpha\n")
        self.assertNotEqual(refused.exception.failure_id, "WI-README-STALE")
        before[self.roadmap.relative_to(self.work_items)] = self.roadmap.read_bytes()
        self.assertEqual(self.snapshot(), before)

    def test_new_competing_location_during_update_refuses_before_status_write(self):
        from unittest.mock import patch

        archived = self.roadmap.parent / "archive/2026-12" / self.roadmap.name
        archived.parent.mkdir(parents=True)
        original = self.owner._preflight_readme
        before = self.snapshot()

        def add_fixture_competitor(*args, **kwargs):
            original(*args, **kwargs)
            archived.write_bytes(b"status: closed\n")

        with patch.object(self.owner, "_preflight_readme", side_effect=add_fixture_competitor):
            with self.assertRaises(self.owner.LifecycleError) as refused:
                self.owner.update_status(self.root, "selected", ACTIVE_STATUS + b"Roadmap: roadmap-alpha\n")
        self.assertNotEqual(refused.exception.failure_id, "WI-README-STALE")
        before[archived.relative_to(self.work_items)] = archived.read_bytes()
        self.assertEqual(self.snapshot(), before)

    def test_start_restores_moved_backlog_when_a_checked_relation_changes(self):
        from unittest.mock import patch

        backlog = self.work_items / "backlog/admitted.md"
        backlog.parent.mkdir()
        backlog.write_bytes(b"Status: candidate\nTask: Preserve this exact candidate.\n")
        before = self.snapshot()
        active_names = sorted(p.name for p in self.active.parent.iterdir())
        original = self.owner._atomic_write
        fired = []

        def change_after_move(path, data, **kwargs):
            if not fired and path.name == "status.md" and not backlog.exists():
                self.assertEqual((path.parent / "admission.md").read_bytes(),
                                 before[backlog.relative_to(self.work_items)])
                self.roadmap.write_bytes(b"Format: roadmap-v1\nstatus: active\nOwner: another writer\n")
                fired.append(True)
            return original(path, data, **kwargs)

        with patch.object(self.owner, "_atomic_write", side_effect=change_after_move):
            with self.assertRaises(self.owner.LifecycleError) as refused:
                self.owner.start_item(self.root, "admitted", ACTIVE_STATUS + b"Roadmap: roadmap-alpha\n")
        self.assertEqual(fired, [True])
        self.assertEqual(refused.exception.failure_id, "WI-CATEGORY-MIGRATION-INVENTORY")
        before[self.roadmap.relative_to(self.work_items)] = self.roadmap.read_bytes()
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(sorted(p.name for p in self.active.parent.iterdir()), active_names)

    def test_new_reference_to_unreadable_epic_refuses_before_status_write(self):
        epic = self.work_items / "epics/existing-epic.md"
        epic.parent.mkdir()
        for source, code in (
            (b"Format: epic-v1\nstatus: active\n~~~text\nUnclosed example\n", "WI-CATEGORY-MARKDOWN-INVALID"),
            (b"status: active\nupdated: 2026-02-30T09:04:57Z\n", "WI-CATEGORY-TERMINAL-EVIDENCE-MISSING"),
            (b"status: active\nTask: \xff\n", "WI-CATEGORY-STATUS-INVALID"),
        ):
            with self.subTest(code=code):
                epic.write_bytes(source)
                self.owner.render_readme_bytes(self.root)  # Not yet a board timestamp source.
                before = self.snapshot()
                with self.assertRaises(self.owner.LifecycleError) as refused:
                    self.owner.update_status(self.root, "selected", ACTIVE_STATUS + b"Epic: existing-epic\n")
                self.assertEqual(refused.exception.failure_id, code)
                self.assertEqual(self.snapshot(), before)

    def test_new_status_timestamp_is_checked_before_canonical_write(self):
        draft = ACTIVE_STATUS.replace(b"updated: 2026-12-04", b"updated: 2026-02-30")
        before = self.snapshot()
        with self.assertRaises(self.owner.LifecycleError) as refused:
            self.owner.update_status(self.root, "selected", draft)
        self.assertEqual(refused.exception.failure_id, "WI-CATEGORY-TERMINAL-EVIDENCE-MISSING")
        self.assertEqual(self.snapshot(), before)

    def test_failed_start_preserves_both_items_on_conflicting_backlog_restore(self):
        from unittest.mock import patch

        backlog = self.work_items / "backlog/admitted.md"
        backlog.parent.mkdir()
        old = b"Status: candidate\nTask: Original candidate.\n"
        other = b"Status: candidate\nTask: Independent candidate.\n"
        backlog.write_bytes(old)
        orig_write = self.owner._atomic_write
        stages = []

        def competing_writer(path, data, **kwargs):
            if not stages and path.name == "status.md" and not backlog.exists():
                stages.append(path.parent)
                backlog.write_bytes(other)
                self.roadmap.write_bytes(b"Format: roadmap-v1\nstatus: active\nOwner: changed\n")
            return orig_write(path, data, **kwargs)

        with patch.object(self.owner, "_atomic_write", side_effect=competing_writer):
            with self.assertRaises(self.owner.LifecycleError) as outcome:
                self.owner.start_item(self.root, "admitted", ACTIVE_STATUS + b"Roadmap: roadmap-alpha\n")
        self.assertEqual(len(stages), 1)
        self.assertEqual(outcome.exception.failure_id, "WI-LIFECYCLE-RELOCATION-ROLLBACK")
        self.assertIn("rollback incomplete", str(outcome.exception))
        self.assertIn((stages[0] / "admission.md").relative_to(self.root).as_posix(), str(outcome.exception))
        self.assertIn(backlog.relative_to(self.root).as_posix(), str(outcome.exception))
        self.assertIn("primary:", str(outcome.exception))
        self.assertEqual(backlog.read_bytes(), other)
        self.assertEqual((stages[0] / "admission.md").read_bytes(), old)
        self.assertFalse((self.active.parent / "admitted").exists())

    def test_unchanged_proposed_target_starts_and_reopens_with_real_board_link(self):
        backlog = self.work_items / "backlog/admitted.md"
        backlog.parent.mkdir()
        backlog.write_bytes(b"Status: candidate\n")
        detail = ACTIVE_STATUS + b"Roadmap: roadmap-alpha\n"
        started = self.owner.start_item(self.root, "admitted", detail)
        self.assertEqual((started / "status.md").read_bytes(), detail)
        self.assertFalse(backlog.exists())
        self.assertTrue((started / "agent-runs.jsonl").is_file())
        self.assertEqual(self.close(), self.archive)
        draft = detail + b"Reopens: selected\n"
        reopened = self.owner.reopen_item(self.root, "selected", "successor", draft)
        self.assertEqual((reopened / "status.md").read_bytes(), draft)
        self.owner.check_readme(self.root)
        self.assertIn(b"[roadmap](roadmaps/roadmap-alpha.md)", self.readme.read_bytes())


    def test_archive_slot_becoming_a_directory_refuses_before_status_write(self):
        from unittest.mock import patch

        slot = self.roadmap.parent / "archive/previous-layout"
        slot.parent.mkdir()
        slot.write_bytes(b"unrelated archive marker\n")
        destination = self.root / "preserved-marker"
        duplicate = slot / self.roadmap.name
        before = self.snapshot()
        original = self.owner._preflight_readme

        def substitute(*args, **kwargs):
            original(*args, **kwargs)
            slot.rename(destination)
            slot.mkdir()
            duplicate.write_bytes(b"status: closed\n")

        with patch.object(self.owner, "_preflight_readme", side_effect=substitute):
            with self.assertRaises(self.owner.LifecycleError) as refused:
                self.owner.update_status(self.root, "selected", ACTIVE_STATUS + b"Roadmap: roadmap-alpha\n")
        self.assertNotEqual(refused.exception.failure_id, "WI-README-STALE")
        self.assertEqual(self.selected.read_bytes(), ACTIVE_STATUS)
        self.assertEqual(destination.read_bytes(), before.pop(slot.relative_to(self.work_items)))
        before[duplicate.relative_to(self.work_items)] = duplicate.read_bytes()
        self.assertEqual(self.snapshot(), before)

    def test_unrelated_archive_file_remains_opaque_and_can_be_replaced(self):
        from unittest.mock import patch

        slot = self.roadmap.parent / "archive/non-month-legacy-file"
        slot.parent.mkdir()
        slot.write_bytes(b"\xff old")
        original = self.owner._preflight_readme
        open_file = self.owner._capture_file_identity_prefix

        def no_unrelated_load(path, *args, **kwargs):
            self.assertNotEqual(path, slot, "category lookup cannot open unrelated archive files")
            return open_file(path, *args, **kwargs)

        def replace_ordinary_file(*args, **kwargs):
            original(*args, **kwargs)
            replacement = self.root / "replacement"
            replacement.write_bytes(b"\xfe new ordinary file of different length")
            replacement.replace(slot)

        detail = ACTIVE_STATUS + b"Roadmap: roadmap-alpha\n"
        with patch.object(self.owner, "_capture_file_identity_prefix", side_effect=no_unrelated_load):
            with patch.object(self.owner, "_preflight_readme", side_effect=replace_ordinary_file):
                self.owner.update_status(self.root, "selected", detail)
        self.assertEqual(self.selected.read_bytes(), detail)
        self.assertEqual(slot.read_bytes(), b"\xfe new ordinary file of different length")
        self.owner.check_readme(self.root)
        self.assertIn(b"[roadmap](roadmaps/roadmap-alpha.md)", self.readme.read_bytes())


if __name__ == "__main__":
    unittest.main()
