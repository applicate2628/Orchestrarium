"""Real temporary install/uninstall; never targets a live provider home."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]


def _assert_gate_stage_owner(project, provider, component):
    scripts = project / component / "scripts"
    assert (scripts / "check-git-push-gate-runner.py").is_file()
    owner = scripts / "private_object_namespace.py"
    canonical = (ROOT / "scripts" / owner.name).read_bytes()
    assert owner.is_file(), owner
    assert owner.read_bytes() == canonical
    receipt = json.loads((project / ("." + provider) / ".orche-install.v1.json").read_bytes())
    assert receipt["files"][owner.relative_to(project).as_posix()] == hashlib.sha256(canonical).hexdigest()
    return owner


def test_claude_uninstall_preview_apply_and_reentry_preserve_user_data(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    def run(*args):
        return subprocess.run([sys.executable, str(ROOT / "install.py"), "--clients", "claude",
            "--target", str(project), "--allow-unsafe-target", *args], cwd=ROOT,
            capture_output=True, text=True, encoding="utf-8", timeout=300)
    installed = run("--no-hypothesis-hook")
    assert installed.returncode == 0, installed.stdout + installed.stderr
    owner = _assert_gate_stage_owner(project, "claude", ".claude/agents")
    user = project / ".claude/user-note.txt"
    user.write_text("do not remove user data", encoding="utf-8")
    docs = project / ".claude/CLAUDE.md"
    docs.write_text(docs.read_text(encoding="utf-8") + "\nUser instructions stay.\n", encoding="utf-8")
    before = {p.relative_to(project).as_posix(): p.read_bytes()
              for p in project.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    preview = run("--uninstall")
    assert preview.returncode == 0, preview.stdout + preview.stderr
    after_preview = {p.relative_to(project).as_posix(): p.read_bytes()
                     for p in project.rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    assert after_preview == before
    removed = run("--uninstall", "--apply")
    assert removed.returncode == 0, removed.stdout + removed.stderr
    assert not owner.exists()
    assert user.read_text(encoding="utf-8") == "do not remove user data"
    assert "User instructions stay." in docs.read_text(encoding="utf-8")
    assert "BEGIN ORCHESTRARIUM" not in docs.read_text(encoding="utf-8")
    assert not (project / ".claude/skills/backend-engineer/SKILL.md").exists()
    assert not (project / ".agents/skills").exists()
    again = run("--uninstall", "--apply")
    assert again.returncode == 0, again.stdout + again.stderr


def test_codex_uninstall_leaves_claude_byte_identical(tmp_path):
    project = tmp_path / "project"
    project.mkdir()
    def run(provider, *args):
        result = subprocess.run([sys.executable, str(ROOT / "install.py"), "--clients", provider,
            "--target", str(project), "--allow-unsafe-target", *args], cwd=ROOT,
            capture_output=True, text=True, encoding="utf-8", timeout=300)
        assert result.returncode == 0, result.stdout + result.stderr
        return result
    run("claude", "--no-hypothesis-hook")
    run("codex", "--no-hypothesis-hook")
    owner = _assert_gate_stage_owner(project, "codex", ".agents/skills/lead")
    def peer_bytes():
        return {p.relative_to(project / ".claude").as_posix(): p.read_bytes()
                for p in (project / ".claude").rglob("*") if p.is_file() and "__pycache__" not in p.parts}
    before = peer_bytes()
    run("codex", "--uninstall", "--apply")
    assert peer_bytes() == before
    assert not owner.exists()
    assert not (project / ".agents/skills/backend-engineer/SKILL.md").exists()
    assert (project / ".claude/skills/backend-engineer/SKILL.md").is_file()
    import tomllib
    config = tomllib.loads((project / ".codex/config.toml").read_text(encoding="utf-8"))
    assert not config.get("agents")
    assert "multi_agent_v2" not in config.get("features", {})
    run("codex", "--uninstall", "--apply")

def test_codex_uninstall_preserves_borrowed_native_role_registrations(tmp_path):
    project = tmp_path / "project"
    target = project / ".codex"
    agents = target / "agents"
    agents.mkdir(parents=True)
    claims = {}
    witnesses = {}
    for name in ("default", "analyst"):
        path = agents / f"{name}.toml"
        payload = (ROOT / "src.codex/agents" / path.name).read_bytes()
        description = tomllib.loads(payload.decode("utf-8"))["description"]
        if name == "analyst":
            description = "Operator description, using the same native role file."
        claims[name] = (f"[agents.{name}]\n"
                        f"description = {json.dumps(description, ensure_ascii=False)}\n"
                        f'config_file = "agents/{path.name}"\n')
        path.write_bytes(payload + b"\n# Operator role setting\n")
        witnesses[path] = (path.read_bytes(), path.stat().st_ino, path.stat().st_mtime_ns)
    config = target / "config.toml"
    prior = ("# Operator preferences\n[features]\nmulti_agent_v2 = true\n"
             "[agents]\nmax_concurrent_threads_per_session = 37\n" + "".join(claims.values())
             + '[unrelated]\nmessage = "Preserve this layout."\n\n').replace("\n", "\r\n").encode()
    config.write_bytes(prior)

    def run(*args):
        result = subprocess.run(
            [sys.executable, str(ROOT / "install.py"), "--clients", "codex",
             "--target", str(project), "--allow-unsafe-target", "--no-hypothesis-hook", *args],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=300)
        assert result.returncode == 0, result.stdout + result.stderr

    def ownership():
        receipt = json.loads((target / ".orche-install.v1.json").read_bytes())
        return receipt["configs"][".codex/config.toml"]

    run()
    installed = config.read_bytes()
    assert installed.startswith(prior)
    owned = ownership()
    assert not set(claims) & set(owned["roles"])
    assert "architect" in owned["roles"]
    assert owned["features"] == {}
    run()
    assert config.read_bytes() == installed and ownership() == owned
    run("--uninstall")
    assert config.read_bytes() == installed and ownership() == owned
    run("--uninstall", "--apply")
    assert config.read_bytes() == prior
    assert all((path.read_bytes(), path.stat().st_ino, path.stat().st_mtime_ns) == witness
               for path, witness in witnesses.items())


def test_unreceipted_runtime_collision_has_no_install_effect(tmp_path):
    project = tmp_path / "project"
    scripts = project / ".claude/agents/scripts"
    scripts.mkdir(parents=True)
    collision = scripts / "private_object_namespace.py"
    collision.write_bytes(b"# local operator notes\n")
    (scripts / "operator-note.txt").write_bytes(b"unrelated data\n")

    def inventory():
        return {p.relative_to(project): p.read_bytes() if p.is_file() else None
                for p in project.rglob("*")}

    before = inventory()
    for extra in (["--dry-run"], []):
        result = subprocess.run(
            [sys.executable, str(ROOT / "install.py"), "--clients", "claude",
             "--target", str(project), "--no-hypothesis-hook", "--allow-unsafe-target", *extra],
            cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=240,
        )
        assert result.returncode != 0, result.stdout + result.stderr
        assert "E_PROVIDER_PAYLOAD_MODIFIED" in result.stdout + result.stderr
        assert inventory() == before


def test_runtime_copies_keep_unreceipted_exact_bytes_but_update_receipted_prior(tmp_path):
    import pytest
    from _module_loading_support import load_module
    installer = load_module(ROOT / "scripts/production_installer.py", "runtime_custody_test_installer")
    current = tmp_path / "source.py"
    current.write_bytes(b"# new release\n")
    target = tmp_path / "runtime"
    target.mkdir()
    fresh, exact, previous = [target / name for name in ("fresh", "exact", "previous")]
    exact.write_bytes(current.read_bytes())
    previous.write_bytes(b"# previous release\n")
    receipt = {"runtime/previous": hashlib.sha256(previous.read_bytes()).hexdigest()}
    rows = tuple((current, path) for path in (fresh, exact, previous))
    with installer._InstallTransaction([fresh, exact, previous], enabled=True, copy_paths=(fresh, previous)) as transaction:
        owner = installer._CreateOnlyMutablePath(tmp_path, transaction, dry_run=False)
        selected, retained = installer._admit_runtime_file_copies(rows, owner, tmp_path, (), receipt, {current})
        assert selected == ((current, fresh), (current, previous))
        installer._install_runtime_files(ROOT, target, False, destinations=selected, mutable_owner=owner)
        assert previous.read_bytes() == fresh.read_bytes() == current.read_bytes()
        installer._verify_retained_runtime_files(retained, owner)
        exact.write_bytes(b"# changed after planning\n")
        with pytest.raises(installer._InstallFailure, match="E_PROVIDER_PAYLOAD_MODIFIED"):
            installer._verify_retained_runtime_files(retained, owner)
        assert exact.read_bytes() == b"# changed after planning\n"
        transaction.commit()


def test_aliased_runtime_leaf_is_never_admitted_or_written(tmp_path):
    import os
    import pytest
    from _module_loading_support import load_module
    installer = load_module(ROOT / "scripts/production_installer.py", "runtime_alias_test_installer")
    source = tmp_path / "source"
    source.write_bytes(b"# revision 2\n")
    for kind in ("equal-unowned", "owned-update", "late-alias"):
        target = tmp_path / kind
        target.write_bytes(b"# original\n" if kind == "owned-update" else source.read_bytes())
        receipt = {kind: hashlib.sha256(target.read_bytes()).hexdigest()} if kind == "owned-update" else {}
        sibling = tmp_path / (kind + "-alias")
        if kind != "late-alias":
            os.link(target, sibling)
        before = target.read_bytes()
        with installer._InstallTransaction([target], enabled=True) as tx:
            owner = installer._CreateOnlyMutablePath(tmp_path, tx, dry_run=False)
            if kind == "late-alias":
                _, retained = installer._admit_runtime_file_copies(((source, target),), owner, tmp_path, (), receipt, {source})
                os.link(target, sibling)
                operation = lambda: installer._verify_retained_runtime_files(retained, owner)
            else:
                operation = lambda: installer._admit_runtime_file_copies(((source, target),), owner, tmp_path, (), receipt, {source})
            with pytest.raises(installer._InstallFailure, match="E_PROVIDER_PAYLOAD_MODIFIED"):
                operation()
            assert target.samefile(sibling) and sibling.read_bytes() == before
            tx.commit()


def test_new_file_alias_before_runtime_write_preserves_both_names(tmp_path):
    import os
    import pytest
    from _module_loading_support import load_module
    installer = load_module(ROOT / "scripts/production_installer.py", "runtime_writer_alias_installer")
    source, target, sibling = [tmp_path / name for name in ("source", "prior", "alias")]
    target.write_bytes(b"# previous\n")
    source.write_bytes(b"# new\n")
    receipt = {target.name: hashlib.sha256(target.read_bytes()).hexdigest()}
    with installer._InstallTransaction([target], enabled=True, copy_paths=(target,)) as tx:
        owner = installer._CreateOnlyMutablePath(tmp_path, tx, dry_run=False)
        selected, _ = installer._admit_runtime_file_copies(((source, target),), owner, tmp_path, (), receipt, {source})
        os.link(target, sibling)
        with pytest.raises(installer._InstallFailure, match="E_PROVIDER_PAYLOAD_MODIFIED"):
            installer._install_runtime_files(ROOT, tmp_path, False, destinations=selected, mutable_owner=owner)
        assert target.samefile(sibling) and sibling.read_bytes() == b"# previous\n"
        tx.commit()


def test_runtime_copies_borrow_exact_external_helper_without_claim_or_write(tmp_path):
    import os
    project = tmp_path / "project"
    helper = project / ".claude/agents/scripts/private_object_namespace.py"
    helper.parent.mkdir(parents=True)
    canonical = (ROOT / "scripts" / helper.name).read_bytes()
    helper.write_bytes(canonical)
    os.utime(helper, (1_600_000_000, 1_600_000_000))
    before = helper.stat()
    for arguments in (("--no-hypothesis-hook",), ("--uninstall", "--apply")):
        result = subprocess.run([sys.executable, str(ROOT / "install.py"), "--clients", "claude",
            "--target", str(project), "--allow-unsafe-target", *arguments], cwd=ROOT,
            capture_output=True, text=True, encoding="utf-8", timeout=300)
        assert result.returncode == 0, result.stdout + result.stderr
        assert helper.read_bytes() == canonical
        after = helper.stat()
        assert (after.st_ino, after.st_mtime_ns) == (before.st_ino, before.st_mtime_ns)
        if "--uninstall" not in arguments:
            receipt = json.loads((project / ".claude/.orche-install.v1.json").read_bytes())
            assert helper.relative_to(project).as_posix() not in receipt["files"]


def test_normal_project_refusal_never_invokes_a_copy_inverse_on_foreign_runtime(tmp_path, monkeypatch):
    import os
    from _module_loading_support import load_module
    installer = load_module(ROOT / "scripts/production_installer.py", "runtime_foreign_inverse_installer")
    project = tmp_path / "project"
    foreign = project / ".claude/agents/scripts/private_object_namespace.py"
    foreign.parent.mkdir(parents=True)
    foreign.write_bytes(b"# private operator file\n")
    alias = tmp_path / "operator-hard-link"
    os.link(foreign, alias)
    before = foreign.stat()
    observed = []
    original_apply = installer._InstallTransaction._apply_copy_metadata
    def apply(transaction, path, *args, **kwargs):
        if path == foreign and kwargs.get("restored"):
            observed.append("copy metadata inverse")
        return original_apply(transaction, path, *args, **kwargs)
    monkeypatch.setattr(installer._InstallTransaction, "_apply_copy_metadata", apply)
    if os.name == "nt":
        native_set_times = installer._WindowsBoundNode.set_copy_times
        def set_times(bound, *args, **kwargs):
            stat = os.fstat(bound.descriptor)
            if (stat.st_dev, stat.st_ino) == (before.st_dev, before.st_ino):
                observed.append("bound timestamp setter")
            return native_set_times(bound, *args, **kwargs)
        monkeypatch.setattr(installer._WindowsBoundNode, "set_copy_times", set_times)
    admission = installer._admit_runtime_file_copies
    def after_read(*args, **kwargs):
        # Access time can advance during normal reads, even on platforms that
        # defer native updates. This is an external observation, not an installer write.
        os.utime(foreign, ns=(1_500_000_000_000_000_000, before.st_mtime_ns))
        return admission(*args, **kwargs)
    monkeypatch.setattr(installer, "_admit_runtime_file_copies", after_read)
    monkeypatch.setattr(sys, "argv", ["install-claude.py", "--target", str(project),
                                      "--allow-unsafe-target", "--no-hypothesis-hook"])
    assert installer.install("claude") != 0
    assert foreign.samefile(alias) and foreign.stat().st_ino == before.st_ino
    assert alias.read_bytes() == b"# private operator file\n"
    assert not (project / ".claude/.orche-install.v1.json").exists()
    assert observed == []


def test_failed_runtime_update_restores_its_writer_but_not_its_borrowed_sibling(tmp_path, monkeypatch):
    import os
    import pytest
    from _module_loading_support import load_module
    installer = load_module(ROOT / "scripts/production_installer.py", "runtime_sibling_rollback_installer")
    inverse = []
    apply = installer._InstallTransaction._apply_copy_metadata
    def observe(tx, path, *args, **kwargs):
        if kwargs.get("restored"):
            inverse.append(path)
        return apply(tx, path, *args, **kwargs)
    monkeypatch.setattr(installer._InstallTransaction, "_apply_copy_metadata", observe)
    for metadata_only in (False, True):
        case = tmp_path / str(metadata_only)
        case.mkdir()
        source, prior, foreign, alias = [case / name for name in ("source", "prior", "foreign", "alias")]
        source.write_bytes(b"# revision two\n")
        orig = source.read_bytes() if metadata_only else b"# revision one\n"
        prior.write_bytes(orig)
        os.utime(prior, (1_550_000_000, 1_550_000_000))
        os.utime(source, (1_610_000_000, 1_610_000_000))
        foreign.write_bytes(source.read_bytes())
        original = prior.stat()
        borrowed = foreign.stat()
        receipt = {prior.name: hashlib.sha256(orig).hexdigest()}
        selected = (prior, foreign)
        inverse.clear()
        with pytest.raises(installer._InstallFailure, match="E_PROVIDER_PAYLOAD_MODIFIED"):
            with installer._InstallTransaction(list(selected), enabled=True, copy_paths=selected,
                                              deferred_copy_paths=selected) as tx:
                owner = installer._CreateOnlyMutablePath(case, tx, dry_run=False)
                plan, retained = installer._admit_runtime_file_copies(
                    ((source, foreign), (source, prior)), owner, case, (), receipt, {source})
                if metadata_only:
                    # The ordinary copy owner also supports a caller requesting metadata only.
                    owner.copy_file(prior.relative_to(case), source, single_link=True)
                else:
                    installer._install_runtime_files(ROOT, case, False, destinations=plan, mutable_owner=owner)
                assert prior.read_bytes() == source.read_bytes()
                assert prior.stat().st_mtime_ns == source.stat().st_mtime_ns
                assert not tx._copy_metadata[prior].observation_only
                os.link(foreign, alias)
                os.utime(foreign, ns=(1_500_000_000_000_000_000, borrowed.st_mtime_ns))
                installer._verify_retained_runtime_files(retained, owner)
        observed = foreign.stat()
        assert (observed.st_dev, observed.st_ino) == (borrowed.st_dev, borrowed.st_ino)
        assert foreign.samefile(alias) and alias.read_bytes() == b"# revision two\n"
        assert prior.read_bytes() == orig and prior.stat().st_mtime_ns == original.st_mtime_ns
        assert prior in inverse and foreign not in inverse
