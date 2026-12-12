"""Selected public Codex install: real predecessor receipts, no initialized Git target."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import pytest

from test_global_nonlead_receipt import _copy_current_package, _installer


ROOT = Path(__file__).resolve().parents[1]
NAME = "vak-dissertation-review"
SKILL = Path(".agents/skills") / NAME
LEAF = SKILL / "references/deliverables-and-pipeline.md"
SOURCE = ROOT / "src.codex/skills" / NAME / "references/deliverables-and-pipeline.md"
MAP = Path(".agents/skills/.orchestrarium-nonlead-skills-receipt.v1.json")
PROVIDER = Path(".codex/.orche-install.v1.json")
ARGS = ("--global", "--update-owned-skill", NAME)


def _run(script, home, scratch, *args):
    env = os.environ | {
        "USERPROFILE": str(home), "HOME": str(home), "TMP": str(scratch),
        "TEMP": str(scratch), "TMPDIR": str(scratch), "PYTHONDONTWRITEBYTECODE": "1",
    }
    return subprocess.run([sys.executable, "-B", str(script), *args], cwd=scratch,
                          env=env, capture_output=True, text=True, timeout=180)


@pytest.fixture(scope="module")
def _real_prior(tmp_path_factory):
    arena = tmp_path_factory.mktemp("stock-selected-skill")
    prior, home, scratch = (arena / part for part in ("source", "home", "scratch"))
    home.mkdir()
    scratch.mkdir()
    _copy_current_package(prior)
    relative = SOURCE.relative_to(ROOT)
    (prior / relative).write_bytes(SOURCE.read_bytes() + b"\nPrevious fixture guidance.\n")
    result = _run(prior / "scripts/install-codex.py", home, scratch, "--global",
                  "--no-hypothesis-hook")
    assert result.returncode == 0, result.stdout + result.stderr
    assert (home / LEAF).read_bytes() == (prior / relative).read_bytes()
    assert (home / MAP).is_file() and (home / PROVIDER).is_file()
    return home


@pytest.fixture
def _profile(tmp_path, _real_prior):
    home, scratch = tmp_path / "home", tmp_path / "scratch"
    shutil.copytree(_real_prior, home)
    scratch.mkdir()
    assert not (home / ".git").exists()
    return home, scratch


def _inventory(home):
    return {p.relative_to(home): ((p.stat().st_dev, p.stat().st_ino),
            None if p.is_dir() else hashlib.sha256(p.read_bytes()).hexdigest())
            for p in home.rglob("*")}


def _assert_bytes(actual, expected):
    assert {p: value[1] for p, value in actual.items()} == {
        p: value[1] for p, value in expected.items()}


def _result_lines(data):
    return [line.strip() for line in data.splitlines()
            if line.lstrip().startswith(("RESULT:", "codex:", "claude:"))]


def test_public_selected_skill_preserves_unrelated_owners_and_repeat_is_noop(_profile):
    home, scratch = _profile
    (home / ".codex/config.toml").write_bytes(b"not a valid TOML profile <<\n")
    (home / ".codex/hooks.json").write_bytes(b'{"hooks": {}}\n')
    unrelated = home / ".agents/skills/analyst/SKILL.md"
    unrelated.write_bytes(unrelated.read_bytes() + b"\nUnselected fixture drift.\n")
    (home / SKILL / "operator-note.txt").write_bytes(b"protected user note")
    before = _inventory(home)
    prior = json.loads((home / PROVIDER).read_bytes())
    nonlead = json.loads((home / MAP).read_bytes())
    script = ROOT / "install.py"
    selection = ("--clients", "codex", *ARGS)
    preview = _run(script, home, scratch, *selection, "--dry-run")
    assert preview.returncode == 0, preview.stdout + preview.stderr
    assert _result_lines(preview.stdout) == [
        "RESULT: DRY-RUN complete (1 selected skill files; no installed changes).",
        "codex: PREVIEW COMPLETE (0)",
    ]
    assert not _result_lines(preview.stderr)
    assert _inventory(home) == before
    result = _run(script, home, scratch, *selection)
    assert result.returncode == 0, result.stdout + result.stderr
    assert _result_lines(result.stdout) == ["RESULT: OK - updated 1 selected skill files and their receipts."]
    assert not _result_lines(result.stderr)
    after = _inventory(home)
    assert {p for p in before.keys() | after.keys() if before.get(p) != after.get(p)} == {
        LEAF, MAP, PROVIDER}
    assert (home / LEAF).read_bytes() == SOURCE.read_bytes()
    updated = json.loads((home / PROVIDER).read_bytes())
    assert {k for k, v in prior["files"].items() if updated["files"].get(k) != v} == {
        LEAF.as_posix(), MAP.as_posix()}
    assert set(updated["files"]) == set(prior["files"])
    assert all(updated[k] == prior[k] for k in prior if k != "files")
    managed = json.loads((home / MAP).read_bytes())["skills"]
    assert {k: v for k, v in managed.items() if k != NAME} == {
        k: v for k, v in nonlead["skills"].items() if k != NAME}
    assert updated["files"][MAP.as_posix()] == after[MAP][1]
    assert updated["files"][LEAF.as_posix()] == after[LEAF][1]
    repeated = _run(script, home, scratch, *selection)
    assert repeated.returncode == 0, repeated.stdout + repeated.stderr
    assert _result_lines(repeated.stdout) == ["RESULT: OK - selected skill and receipts already current."]
    assert not _result_lines(repeated.stderr)
    assert _inventory(home) == after


def _assert_selected_skill_keeps_agents_link(_profile, *, junction):
    home, scratch = _profile
    link = home / ".agents"
    storage = home.parent / "linked-agents"
    link.rename(storage)
    if junction:
        created = subprocess.run(
            [os.environ["ComSpec"], "/d", "/c", "mklink", "/J", str(link), str(storage)],
            capture_output=True, text=True,
        )
        assert created.returncode == 0, created.stderr
    else:
        link.symlink_to(Path("..") / storage.name, target_is_directory=True)
    link_identity = (link.lstat().st_dev, link.lstat().st_ino, os.readlink(link))
    payload = storage / "skills" / NAME
    (payload / "operator-note.txt").write_bytes(b"keep unmanaged fixture")

    def inventory():
        return _inventory(storage), _inventory(home / ".codex")

    try:
        script = ROOT / "install.py"
        selection = ("--clients", "codex", *ARGS)
        before = inventory()
        preview = _run(script, home, scratch, *selection, "--dry-run")
        assert preview.returncode == 0, preview.stderr
        assert inventory() == before
        applied = _run(script, home, scratch, *selection)
        assert applied.returncode == 0, applied.stderr
        after = inventory()
        for previous, updated, expected in zip(
            before, after, ({LEAF.relative_to(".agents"), MAP.relative_to(".agents")},
                            {PROVIDER.relative_to(".codex")}),
        ):
            assert {p for p in previous.keys() | updated.keys() if previous.get(p) != updated.get(p)} == expected
        expected = {p.relative_to(SOURCE.parents[1]): p.read_bytes()
                    for p in SOURCE.parents[1].rglob("*") if p.is_file()}
        assert len(expected) == 6
        assert all((payload / path).read_bytes() == data for path, data in expected.items())
        receipt = json.loads((home / PROVIDER).read_bytes())["files"]
        assert receipt[LEAF.as_posix()] == hashlib.sha256(SOURCE.read_bytes()).hexdigest()
        assert receipt[MAP.as_posix()] == hashlib.sha256((home / MAP).read_bytes()).hexdigest()
        repeated = _run(script, home, scratch, *selection)
        assert repeated.returncode == 0, repeated.stderr
        assert inventory() == after
        assert (link.lstat().st_dev, link.lstat().st_ino, os.readlink(link)) == link_identity
        assert (payload / "operator-note.txt").read_bytes() == b"keep unmanaged fixture"
    finally:
        if junction:
            link.rmdir()
        else:
            link.unlink()


@pytest.mark.skipif(os.name != "nt", reason="Windows linked installation")
def test_selected_skill_uses_the_ordinary_installer_junction_owner(_profile):
    _assert_selected_skill_keeps_agents_link(_profile, junction=True)


@pytest.mark.skipif(os.name != "posix", reason="POSIX linked installation")
def test_selected_skill_uses_the_ordinary_installer_relative_symlink_owner(_profile):
    _assert_selected_skill_keeps_agents_link(_profile, junction=False)


@pytest.mark.parametrize("equals", (False, True))
def test_pack_entry_refuses_mixed_clients_without_any_effects(_profile, equals):
    home, scratch = _profile
    before = _inventory(home)
    select = (f"--update-owned-skill={NAME}",) if equals else ("--update-owned-skill", NAME)
    result = _run(ROOT / "install.py", home, scratch, "--clients", "codex", "claude",
                  "--global", *select)
    after = _inventory(home)
    changed = {p.as_posix() for p in before.keys() | after.keys() if before.get(p) != after.get(p)}
    assert not changed, changed
    assert result.returncode == 2
    assert "Codex-only" in result.stderr
    assert "codex: COMPLETE" not in result.stdout


@pytest.mark.parametrize("fault", ["missing-map", "missing-provider", "stale-provider", "stale-target", "scope"])
def test_public_selected_refusal_does_not_change_profile(_profile, fault):
    home, scratch = _profile
    if fault == "missing-map":
        (home / MAP).unlink()
    elif fault == "missing-provider":
        (home / PROVIDER).unlink()
    elif fault == "stale-provider":
        record = json.loads((home / PROVIDER).read_bytes())
        record["files"][LEAF.as_posix()] = "0" * 64
        (home / PROVIDER).write_text(json.dumps(record), encoding="utf-8")
    elif fault == "stale-target":
        # Already has the desired bytes, but old receipts do not own them.
        (home / LEAF).write_bytes(SOURCE.read_bytes())
    before = _inventory(home)
    args = ARGS + ("--no-hypothesis-hook",) if fault == "scope" else ARGS
    result = _run(ROOT / "scripts/install-codex.py", home, scratch, *args)
    assert result.returncode == 1, result.stdout + result.stderr
    assert _inventory(home) == before


@pytest.mark.parametrize("preview", [False, True], ids=["apply", "preview"])
def test_selected_receiving_names_local_member_drift_without_details(_profile, preview):
    home, scratch = _profile
    target = home / LEAF
    local_note = b"\nPrivate fixture note; neither receipted nor source bytes.\n"
    target.write_bytes(target.read_bytes() + local_note)
    before = _inventory(home)
    args = (*ARGS, "--dry-run") if preview else ARGS
    result = _run(ROOT / "scripts/install-codex.py", home, scratch, *args)
    assert result.returncode == 1, result.stdout + result.stderr
    assert any(line.startswith("FAIL: E_CANONICAL_SKILLS_RECEIPT_DRIFT | context=verify |")
               for line in result.stderr.splitlines())
    assert str(home) not in result.stderr and local_note.strip().decode() not in result.stderr
    assert _inventory(home) == before


def test_recover_after_both_receipt_effects(_profile, monkeypatch):
    home, scratch = _profile
    old = _inventory(home)
    installer = _installer()
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))
    replace = installer._CreateOnlyMutablePath.replace_exact_file
    fired = []

    def fault(owner, relative, *args, **kwargs):
        result = replace(owner, relative, *args, **kwargs)
        if relative == PROVIDER:
            assert (home / LEAF).read_bytes() == SOURCE.read_bytes()
            # The transaction still holds its writer lease on Windows.
            # Observe only the two receipt effects here; census after release.
            for receipt in (MAP, PROVIDER):
                assert hashlib.sha256((home / receipt).read_bytes()).hexdigest() != old[receipt][1]
            fired.append(True)
            raise OSError("fixture failure after both receipt effects")
        return result

    monkeypatch.setattr(installer._CreateOnlyMutablePath, "replace_exact_file", fault)
    assert installer.install("codex", list(ARGS)) == 1
    assert fired == [True]
    _assert_bytes(_inventory(home), old)


def test_selected_commit_cleanup_failure_reports_uncertain_applied_state(_profile, monkeypatch, capsys):
    home, scratch = _profile
    old = _inventory(home)
    installer = _installer()
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))
    dispose = installer._InstallTransaction._dispose_image
    faults = []

    def fail_disposal(transaction, path, image):
        if transaction.committed and path == transaction._temporary:
            assert (home / LEAF).read_bytes() == SOURCE.read_bytes()
            faults.append(path)
            raise PermissionError(13, "fixture denied committed backup cleanup")
        return dispose(transaction, path, image)

    monkeypatch.setattr(installer._InstallTransaction, "_dispose_image", fail_disposal)
    assert installer.install("codex", list(ARGS)) == 1
    result = capsys.readouterr()
    assert len(faults) == 1 and faults[0].is_dir()
    after = _inventory(home)
    assert {p for p in old.keys() | after.keys() if old.get(p) != after.get(p)} == {
        LEAF, MAP, PROVIDER}
    record = json.loads((home / PROVIDER).read_bytes())
    assert record["files"][MAP.as_posix()] == after[MAP][1]
    assert record["files"][LEAF.as_posix()] == after[LEAF][1]
    assert "E_ROLLBACK_SETTLEMENT_FAILED" in result.err
    assert "E_INSTALL_POSTCOMMIT_UNRESOLVED" in result.err
    assert "Installation may be applied. Do not retry blindly." in result.err
    assert "RESULT: OK" not in result.out


@pytest.mark.parametrize("source_fault", ["rewrite-after-digest", "remove-after-manifest"])
def test_late_selected_source_drift_is_refused_without_effect(_profile, monkeypatch, capsys, source_fault):
    home, scratch = _profile
    old = _inventory(home)
    installer = _installer()
    package = scratch / "package"
    source = package / "src.codex/skills" / NAME
    source.parent.mkdir(parents=True)
    shutil.copytree(ROOT / "src.codex/skills" / NAME, source)
    (package / "scripts").mkdir()
    shutil.copytree(ROOT / "scripts/installation", package / "scripts/installation")
    # The reduced package still needs the canonical skills and private namespace owners.
    for helper in ("linked_runtime_subroots.py", "private_object_namespace.py"):
        shutil.copy2(ROOT / "scripts" / helper, package / "scripts")
    source_leaf = source / "references/deliverables-and-pipeline.md"
    monkeypatch.setattr(installer, "_repo_root", lambda _: package)
    monkeypatch.setenv("USERPROFILE", str(home))
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.setattr(tempfile, "tempdir", str(scratch))
    manifest = installer._stage_tree_manifest
    source_reads = []

    def change_after_read(path, *args, **kwargs):
        result = manifest(path, *args, **kwargs)
        if path == source:
            source_reads.append(path)
            if len(source_reads) == 1 and source_fault == "rewrite-after-digest":
                source_leaf.write_bytes(source_leaf.read_bytes() + b"\nUnadmitted late fixture bytes.\n")
            elif len(source_reads) == 2 and source_fault == "remove-after-manifest":
                source_leaf.unlink()
        return result

    monkeypatch.setattr(installer, "_stage_tree_manifest", change_after_read)
    assert installer.install("codex", list(ARGS)) == 1
    assert len(source_reads) == 2
    assert _inventory(home) == old
    assert "E_CANONICAL_SKILLS_RECEIPT_DRIFT" in capsys.readouterr().err
