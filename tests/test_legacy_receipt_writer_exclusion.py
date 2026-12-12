"""Exercise legacy receipt ownership with two real processes and private profiles."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from _module_loading_support import load_module

ROOT = Path(__file__).resolve().parents[1]
INSTALL = load_module(ROOT / "scripts/production_installer.py", "legacy_receipt_writer_backend")
MAP = INSTALL._NONLEAD_RECEIPT_NAME
AGGREGATE = INSTALL._PROVIDER_RECEIPT_NAME


def link(source, target):
    INSTALL._create_directory_projection(source, target, prefer_junction=os.name == "nt")


def layout(base, *, provider="claude", synced=False, whole=False, source_map="all", alias="alpha"):
    home = base / "profile"
    home.mkdir()
    backing = base / "backing" if synced else home
    source = backing / ".agents" / "skills"
    for name in ("alpha", "beta"):
        (source / name).mkdir(parents=True)
        (source / name / "SKILL.md").write_bytes(name.encode())
    entries = {name: {"members": dict(INSTALL._stage_tree_manifest(source / name))}
               for name in ("alpha", "beta")}
    encode = lambda selected: INSTALL._nonlead_receipt_bytes(
        selected, schema=INSTALL._NONLEAD_MEMBER_RECEIPT_SCHEMA)
    if source_map != "absent":
        (source / MAP).write_bytes(encode(entries if source_map == "all" else {"beta": entries["beta"]}))
    consumer = backing / ("." + provider) / "skills"
    consumer.parent.mkdir()
    if whole:
        link(source, consumer)
    else:
        consumer.mkdir()
        link(source / "alpha", consumer / alias)
    if synced:
        link(source.parent, home / ".agents")
        (home / ("." + provider)).mkdir()
        link(consumer, home / ("." + provider) / "skills")
    return home, consumer, source, encode({"alpha": entries["alpha"]})


def source_state(source):
    # The marker is adjacent to the tree; its reserved Windows byte is not ours to read.
    return INSTALL._tree_sha256(source), sorted(p.name for p in source.parent.iterdir())


def cli(home, provider, *flags):
    env = dict(os.environ, USERPROFILE=str(home), HOME=str(home), PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run([sys.executable, "-B", "-S", str(ROOT / "scripts" / ("install-" + provider + ".py")),
                           "--global", "--materialize-legacy-skills", *flags], cwd=ROOT,
                          env=env, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=30)


class LegacyReceiptWriters(unittest.TestCase):
    def test_selected_destination_is_reserved_before_any_link_is_changed(self):
        for synced, slot in ((False, "map"), (True, "map"), (False, "provider")):
            with self.subTest(synced=synced, slot=slot), tempfile.TemporaryDirectory() as tmp:
                home, dest, source, filtered = layout(Path(tmp), synced=synced)
                source_before = source_state(source)
                alias_before = INSTALL._InstallTransaction._capture_node(dest / "alpha")
                held = dest / MAP if slot == "map" else home / ".claude" / AGGREGATE
                with INSTALL._install_receipt_writers(ROOT, [held], dry_run=False):
                    blocked = cli(home, "claude", "--apply")
                    self.assertEqual(blocked.returncode, 1, blocked.stdout + blocked.stderr)
                    self.assertIn("E_INSTALL_RECEIPT_WRITER_HELD", blocked.stderr)
                    self.assertEqual(INSTALL._InstallTransaction._capture_node(dest / "alpha"), alias_before)
                    self.assertFalse((dest / MAP).exists())
                applied = cli(home, "claude", "--apply")
                self.assertEqual(applied.returncode, 0, applied.stderr)
                self.assertEqual((dest / MAP).read_bytes(), filtered)
                self.assertFalse(os.path.samefile(source / "alpha", dest / "alpha"))
                self.assertEqual(source_state(source), source_before)
                again = cli(home, "claude", "--apply")
                self.assertEqual(again.returncode, 0, again.stderr)
                self.assertIn("nothing changed", again.stdout)

    def test_cross_profile_consumer_is_reserved_without_a_receipt_to_copy(self):
        # A separate profile has the same physical consumer but its own aggregate.
        for source_map, alias, synced in (("absent", "alpha", True), ("beta", "alpha", True),
                                           ("all", "local-name", False)):
            with self.subTest(source_map=source_map, synced=synced), tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp)
                home, dest, source, _ = layout(base, synced=synced, source_map=source_map, alias=alias)
                peer = base / "peer" / ".claude"
                peer.mkdir(parents=True)
                link(dest, peer / "skills")
                original = INSTALL._InstallTransaction._capture_node(dest / alias)
                before = source_state(source)
                slots = [peer / AGGREGATE, peer / "skills" / MAP]
                with INSTALL._install_receipt_writers(ROOT, slots, dry_run=False):
                    denied = cli(home, "claude", "--apply")
                    self.assertEqual(denied.returncode, 1, denied.stdout + denied.stderr)
                    self.assertIn("E_INSTALL_RECEIPT_WRITER_HELD", denied.stderr)
                    self.assertEqual(INSTALL._InstallTransaction._capture_node(dest / alias), original)
                completed = cli(home, "claude", "--apply")
                self.assertEqual(completed.returncode, 0, completed.stderr)
                self.assertFalse(os.path.samefile(source / "alpha", dest / alias))
                self.assertFalse((dest / MAP).exists())
                self.assertEqual(source_state(source), before)

    def test_source_is_not_the_consumer_writer_domain(self):
        for provider, whole in (("claude", False), ("claude", True), ("codex", True)):
            with self.subTest(provider=provider, whole=whole), tempfile.TemporaryDirectory() as tmp:
                home, dest, source, filtered = layout(Path(tmp), provider=provider, whole=whole)
                with INSTALL._install_receipt_writers(ROOT, [source / MAP], dry_run=False):
                    initial = source_state(source)
                    chosen = cli(home, provider, "--apply")
                    self.assertEqual(chosen.returncode, 0, chosen.stderr)
                    self.assertEqual(source_state(source), initial)
                    if provider == "codex":
                        self.assertFalse(os.path.lexists(dest))
                    else:
                        self.assertFalse(os.path.samefile(dest / "alpha", source / "alpha"))
                        expected = (source / MAP).read_bytes() if whole else filtered
                        self.assertEqual((dest / MAP).read_bytes(), expected)

    def test_previews_never_create_a_writer_marker_or_change_links(self):
        with tempfile.TemporaryDirectory() as tmp:
            home, dest, source, _ = layout(Path(tmp))
            initial = INSTALL._InstallTransaction._capture_node(dest / "alpha")
            for flags in ((), ("--apply", "--dry-run")):
                result = cli(home, "claude", *flags)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(INSTALL._InstallTransaction._capture_node(dest / "alpha"), initial)
                self.assertFalse((dest / MAP).exists())
                self.assertEqual(list(home.rglob(".orche-receipt-writer-*.lock")), [])


if __name__ == "__main__":
    unittest.main()
