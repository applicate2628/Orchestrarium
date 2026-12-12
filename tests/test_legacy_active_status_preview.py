import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "mutate-work-item.py"


class LegacyActiveStatusPreviewTest(unittest.TestCase):
    def preview(self, source):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            active = root / "work-items" / "active" / "selected"
            active.mkdir(parents=True)
            status = active / "status.md"
            status.write_bytes(source)
            attachment = active / "evidence.txt"
            attachment.write_bytes(b"retained")
            result = subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "update", "--root", str(root),
                 "--slug", "selected", "--preview-legacy",
                 "--transition-read-admission", "selected-native"],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
            self.assertEqual(status.read_bytes(), source)
            self.assertEqual(attachment.read_bytes(), b"retained")
            self.assertFalse((root / "work-items" / "README.md").exists())
            preview = json.loads(result.stdout)
            self.assertEqual(preview["sourceSha256"], hashlib.sha256(source).hexdigest())
            return preview

    def test_recovers_unique_fields_from_bom_and_old_alias(self):
        preview = self.preview(
            b"\xef\xbb\xbf# Status\r\n\r\nLifecycle: ACTIVE\r\n"
            b"Task: Repair the record.\r\nNext action: Check the release.\r\n"
        )
        self.assertEqual(preview["fields"]["status"], "active")
        self.assertEqual(preview["fields"]["task"], "Repair the record.")
        self.assertEqual(preview["fields"]["next action"], "Check the release.")
        self.assertEqual(preview["unresolved"]["owner"], "missing")

    def test_returns_partial_facts_without_accepting_conflict_or_unclosed_code(self):
        preview = self.preview(
            b"State: active\nLifecycle: blocked\nTask: Known task.\n"
            b"```text\nOwner: Not a real owner.\n"
        )
        self.assertNotIn("status", preview["fields"])
        self.assertEqual(preview["unresolved"]["status"], "conflict")
        self.assertEqual(preview["fields"]["task"], "Known task.")
        self.assertNotIn("owner", preview["fields"])
        self.assertIn("unterminated-markdown-fence", preview["warnings"])

    def test_damaged_bytes_do_not_create_a_replacement_fact_or_hide_other_facts(self):
        preview = self.preview(
            b"State: active\nTask: Check the old record.\nOwner: bad \xff text\n"
            b"Next action: Confirm custody.\n"
        )
        self.assertEqual(preview["fields"]["next action"], "Confirm custody.")
        self.assertNotIn("owner", preview["fields"])
        self.assertEqual(preview["unresolved"]["owner"], "damaged")

    def run_owner(self, root, *args):
        return subprocess.run(
            [sys.executable, "-B", str(SCRIPT), "update", "--root", str(root),
             "--slug", "selected", *args, "--transition-read-admission", "selected-native"],
            capture_output=True, text=True, encoding="utf-8",
        )

    def _relation_fixture(self, root, value="none. Depends-on: none.", *, with_ledger=True):
        item = root / "work-items" / "active" / "selected"
        item.mkdir(parents=True)
        current = (
            "---\r\ntemplate: staged\r\nstatus: active\r\n"
            "started: 2026-11-25T09:00:00Z\r\nupdated: 2026-11-25T09:00:00Z\r\n---\r\n"
            "Task: Preserve existing work.\r\nCurrent step: Review one field.\r\n"
            "Last result: Historical context retained.\r\nNext action: Check the board.\r\n"
            "Scope boundary: Selected metadata.\r\nOwner: Lead.\r\nIntegration owner: Lead.\r\n"
            f"Evidence gate: Read back the board.\r\nEpic: {value}\r\n"
        ).encode()
        (item / "status.md").write_bytes(current)
        if with_ledger:
            (item / "agent-runs.jsonl").write_bytes(b"")
        registered = root / "work-items" / "epics" / "reviewed-epic.md"
        registered.parent.mkdir()
        registered.write_bytes(b"status: active\n")
        return item, current, registered

    def test_relation_preview_reports_exact_field_without_rewriting_it(self):
        source = b"State: active\r\nEpic: none. Depends-on: none.\r\nTask: Continue.\r\n"
        preview = self.preview(source)
        self.assertIn("WI-INVALID-SLUG: status.md line 2 (epic)", preview["warnings"])
        self.assertNotIn("epic", preview["fields"])

    def test_explicit_relation_recovery_preserves_custody_and_strict_board_readback(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            item, old, target = self._relation_fixture(root)
            digest = hashlib.sha256(old).hexdigest()
            draft = root / "new-status.md"
            new = old.replace(b"Epic: none. Depends-on: none.", b"Epic: reviewed-epic")
            draft.write_bytes(new)
            args = ("--status-file", str(draft), "--recover-from-sha256", digest)
            initial = self.run_owner(root, *args, "--inject-readme-failure", "after-canonical")
            self.assertNotEqual(initial.returncode, 0)
            self.assertIn("WI-README-STALE", initial.stderr + initial.stdout)
            prior = item / f"status.legacy-{digest}.md"
            self.assertEqual(prior.read_bytes(), old)
            self.assertEqual((item / "status.md").read_bytes(), new)
            self.assertEqual((item / "agent-runs.jsonl").read_bytes(), b"")

            replay = self.run_owner(root, *args)
            self.assertEqual(replay.returncode, 0, replay.stderr or replay.stdout)
            self.assertEqual(list(item.glob("status.legacy-*.md")), [prior])
            self.assertEqual(target.read_bytes(), b"status: active\n")
            readme = root / "work-items" / "README.md"
            board = readme.read_bytes()
            self.assertIn(b"[epic](epics/reviewed-epic.md)", board)
            audit = subprocess.run(
                [sys.executable, "-B", str(SCRIPT), "audit", "--root", str(root)],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(audit.returncode, 0, audit.stderr or audit.stdout)
            self.assertEqual(readme.read_bytes(), board)
            self.assertEqual(prior.read_bytes(), old)

    def test_explicit_relation_recovery_refuses_other_bytes_and_unknown_targets(self):
        expected = {
            "stale": "selected status changed",
            "changed-text": "not a malformed optional relation",
            "line-ending": "unchanged line framing",
            "missing": "WI-REFERENCE-MISSING",
            "duplicate": "WI-CATEGORY-DUAL-LOCATION",
            "no-ledger": "WI-LEDGER-UNSETTLED",
            "new-tracking": "cannot admit ledger tracking",
        }
        for case, diagnostic in expected.items():
            with self.subTest(case=case), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                item, before, target = self._relation_fixture(root, with_ledger=case != "no-ledger")
                digest = hashlib.sha256(before).hexdigest()
                replacement = before.replace(b"Epic: none. Depends-on: none.", b"Epic: reviewed-epic")
                markers = []
                if case == "stale":
                    digest = "0" * 64
                elif case == "changed-text":
                    replacement = replacement.replace(b"Preserve existing work.", b"Replace unrelated facts.")
                elif case == "line-ending":
                    replacement = replacement.replace(b"Epic: reviewed-epic\r\n", b"Epic: reviewed-epic\n")
                elif case == "missing":
                    target.unlink()
                elif case == "duplicate":
                    archived = target.parent / "archive/2026-11" / target.name
                    archived.parent.mkdir(parents=True)
                    archived.write_bytes(b"status: closed\n")
                elif case == "new-tracking":
                    markers = ["--admit-current-tracking-at", "2026-11-25T09:30:00Z"]
                draft = root / "new-status.md"
                draft.write_bytes(replacement)
                result = self.run_owner(root, "--status-file", str(draft),
                                        "--recover-from-sha256", digest, *markers)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(diagnostic, result.stderr + result.stdout)
                self.assertEqual((item / "status.md").read_bytes(), before)
                self.assertEqual(list(item.glob("status.legacy-*.md")), [])
                self.assertEqual((item / "agent-runs.jsonl").exists(), case != "no-ledger")
                self.assertFalse((root / "work-items" / "README.md").exists())

    def test_explicit_relation_absence_uses_only_the_reviewed_value(self):
        for value in ("none.", "none. Depends-on: none.", "none. Roadmap: none. Depends-on: none."):
            with self.subTest(value=value), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                item, before, _target = self._relation_fixture(root, value)
                draft = root / "new-status.md"
                replacement = before.replace(f"Epic: {value}\r\n".encode(), b"Epic: none\r\n")
                draft.write_bytes(replacement)
                result = self.run_owner(root, "--status-file", str(draft),
                                        "--recover-from-sha256", hashlib.sha256(before).hexdigest())
                self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
                self.assertEqual((item / "status.md").read_bytes(), replacement)
                self.assertNotIn(b"[epic](", (root / "work-items" / "README.md").read_bytes())

    def test_explicit_relation_recovery_does_not_reclassify_existing_links_or_duplicates(self):
        not_proved = "not an unambiguous absence note"
        ambiguous = (
            ("reviewed-epic", "current valid status"),
            ("\x60reviewed-epic\x60", not_proved),
            ("[proof](../other/status.md)", not_proved),
            ('[plan](../epics/existing.md "Owner decision")', not_proved),
            ('[plan](../../epics/reviewed-epic.md "Owner decision")', not_proved),
            ("[plan][owner-doc]", not_proved),
            ("[owner-doc][]", not_proved),
            ("[owner-doc]", not_proved),
            ("[incomplete label", not_proved),
            ("<https://example.org/plan>", not_proved),
            ("https://example.org/plan", not_proved),
            ("work-item:other", not_proved),
            ("previous design notes", not_proved),
            ("None. Depends-on: none.", not_proved),
            ("none. Depends-on: other.", not_proved),
            ("none. Evidence: none.", not_proved),
            ("none. Depends-on: none. Depends-on: none.", not_proved),
            ("none. Depends-on: none.\r\nDepends-on: peer", not_proved),
            ("reviewed-epic\r\nEpic: none. Depends-on: none.", "ambiguous optional relation"),
        )
        for original, diagnostic in ambiguous:
            with self.subTest(original=original), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                item, old, _target = self._relation_fixture(root, original)
                if original in {"[plan][owner-doc]", "[owner-doc][]", "[owner-doc]"}:
                    old += b"\r\n[owner-doc]: ../../epics/reviewed-epic.md\r\n"
                    (item / "status.md").write_bytes(old)
                draft = root / "new-status.md"
                last = old.rfind(b"Epic: ")
                ending = old.index(b"\r\n", last)
                draft.write_bytes(old[:last] + b"Epic: none" + old[ending:])
                args = ("--status-file", str(draft), "--recover-from-sha256",
                        hashlib.sha256(old).hexdigest())
                refused = self.run_owner(root, *args)
                self.assertNotEqual(refused.returncode, 0)
                self.assertIn(diagnostic, refused.stderr + refused.stdout)
                self.assertEqual((item / "status.md").read_bytes(), old)
                self.assertEqual(list(item.glob("status.legacy-*.md")), [])
                self.assertFalse((root / "work-items" / "README.md").exists())

    def test_apply_retains_exact_preimage_and_preserves_existing_history(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            item = root / "work-items" / "active" / "selected"
            item.mkdir(parents=True)
            old = b"Lifecycle: active\nTask: Existing work.\nOwner: \xff\n"
            (item / "status.md").write_bytes(old)
            (item / "evidence.txt").write_bytes(b"established custody")
            ledger = item / "agent-runs.jsonl"
            ledger.write_bytes(b"")
            neighbor = item.with_name("damaged-neighbor")
            neighbor.mkdir()
            neighbor_status = neighbor / "status.md"
            neighbor_status.write_bytes(b"Owner: \xff\n")
            draft = root / "new-status.md"
            draft.write_text(
                "---\ntemplate: staged\nstatus: active\n"
                "started: 2026-11-25T09:00:00Z\nupdated: 2026-11-25T09:00:00Z\n---\n"
                "Task: Existing work.\nCurrent step: Restore the current record.\n"
                "Last result: Legacy task retained.\nNext action: Verify the outcome.\n"
                "Scope boundary: One task only.\nOwner: Lead.\nIntegration owner: Lead.\n"
                "Evidence gate: evidence.txt; historical outcomes are not inferred.\n",
                encoding="utf-8",
            )
            digest = hashlib.sha256(old).hexdigest()
            bad = self.run_owner(root, "--status-file", str(draft), "--recover-from-sha256", "0" * 64)
            self.assertNotEqual(bad.returncode, 0)
            self.assertEqual((item / "status.md").read_bytes(), old)
            args = ("--status-file", str(draft), "--recover-from-sha256", digest)
            first = self.run_owner(root, *args)
            self.assertEqual(first.returncode, 0, first.stderr or first.stdout)
            self.assertEqual((item / "status.md").read_bytes(), draft.read_bytes())
            self.assertEqual((item / "evidence.txt").read_bytes(), b"established custody")
            self.assertEqual(ledger.read_bytes(), b"")
            self.assertEqual(neighbor_status.read_bytes(), b"Owner: \xff\n")
            self.assertIn("damaged-neighbor", (root / "work-items" / "README.md").read_text(encoding="utf-8"))
            originals = [path for path in item.iterdir() if path.is_file() and path.read_bytes() == old]
            self.assertEqual(len(originals), 1)
            files = {p.name: p.read_bytes() for p in item.iterdir() if p.is_file()}
            again = self.run_owner(root, *args)
            self.assertEqual(again.returncode, 0, again.stderr or again.stdout)
            self.assertEqual({p.name: p.read_bytes() for p in item.iterdir() if p.is_file()}, files)


    def test_missing_history_requires_explicit_current_admission(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            item = root / "work-items" / "active" / "selected"
            item.mkdir(parents=True)
            old = b"State: active\nTask: Existing work.\n"
            current = item / "status.md"
            current.write_bytes(old)
            draft = root / "new-status.md"
            draft.write_text(
                "---\ntemplate: staged\nstatus: active\n"
                "started: 2026-11-25T09:00:00Z\nupdated: 2026-11-25T09:00:00Z\n---\n"
                "Task: Existing work.\nCurrent step: Recover the record.\n"
                "Last result: Historical ledger unavailable.\nNext action: Verify the outcome.\n"
                "Scope boundary: One task only.\nOwner: Lead.\nIntegration owner: Lead.\n"
                "Evidence gate: Current facts only; no historical acceptance.\n", encoding="utf-8",
            )
            args = ("--status-file", str(draft), "--recover-from-sha256",
                    hashlib.sha256(old).hexdigest())
            ledger = item / "agent-runs.jsonl"
            refused = self.run_owner(root, *args)
            self.assertNotEqual(refused.returncode, 0)
            self.assertEqual(current.read_bytes(), old)
            self.assertFalse(ledger.exists())
            authorized = (*args, "--admit-current-tracking-at", "2026-11-25T09:30:00Z")
            interrupted = self.run_owner(root, *authorized, "--inject-readme-failure", "after-canonical")
            self.assertNotEqual(interrupted.returncode, 0)
            self.assertIn("WI-README-STALE", interrupted.stderr + interrupted.stdout)
            self.assertEqual(current.read_bytes(), draft.read_bytes())
            recovered = self.run_owner(root, *authorized)
            self.assertEqual(recovered.returncode, 0, recovered.stderr or recovered.stdout)
            self.assertTrue((root / "work-items" / "README.md").is_file())
            checker = SCRIPT.with_name("check-work-items-state.py")
            audit = subprocess.run(
                [sys.executable, "-B", str(checker), "--root", str(root), "--active-only",
                 "--transition-read-admission", "selected-native"],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(audit.returncode, 0, audit.stdout + audit.stderr)
            rows = [json.loads(line) for line in ledger.read_text(encoding="utf-8").splitlines()]
            self.assertEqual(len(rows), 1)
            self.assertIn("2026-11-25T09:30:00Z", ledger.read_text(encoding="utf-8"))
            self.assertIn("legacy status recovery", str(rows[0]["scope"]))
            self.assertNotIn("PASS", ledger.read_text(encoding="utf-8"))
            before = ledger.read_bytes()
            self.assertEqual(self.run_owner(root, *authorized).returncode, 0)
            self.assertEqual(ledger.read_bytes(), before)



def test_lifecycle_metadata_skips_non_fields_without_changing_fences(monkeypatch):
    import importlib.util
    import sys

    path = Path(__file__).resolve().parents[1] / "scripts" / "mutate-work-item.py"
    spec = importlib.util.spec_from_file_location("orche_status_field_guard_test", path)
    assert spec and spec.loader
    owner = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, owner)
    spec.loader.exec_module(owner)
    original = owner.FIELD_RE
    inspected = []

    class FieldMatcher:
        def fullmatch(self, line):
            inspected.append(line)
            return original.fullmatch(line)

    monkeypatch.setattr(owner, "FIELD_RE", FieldMatcher())
    text = "Introductory prose\n   \n- **Owner**: Lead\n```\nStatus: draft\n```\nStatus: active\n"
    assert owner._parse_fields(text) == {"owner": "Lead", "status": "active"}
    assert inspected == ["- **Owner**: Lead", "Status: active"]
