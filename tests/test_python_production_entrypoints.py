"""Regression tests for Python-owned production entrypoints and retirement."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

import pytest
from tests.fixtures.runtime_capabilities import codex_hook_host_env


ROOT = Path(__file__).resolve().parents[1]
DEPRECATED_EXAMPLE_COMPATIBILITY_SHELL_ENTRYPOINTS = frozenset(
    {"scripts/universal-hooks/scripts/mcp-usage-reminder.sh"}
)
PRODUCTION_SHELL_ENTRYPOINTS = frozenset(
    {
        "install.sh",
        "scripts/agent-run-ledger.sh",
        "scripts/check-publication-gate.sh",
        "scripts/check-work-items-state.sh",
        "scripts/install-claude.sh",
        "scripts/install-codex.sh",
        "scripts/universal-hooks/scripts/check-publication-safety.sh",
        "scripts/validate-review-loop-state.sh",
        "scripts/validate-work-item-state.sh",
        "adapters/claude/agents/scripts/await-codex-dispatch.sh",
        "adapters/claude/agents/scripts/check-publication-safety.sh",
        "adapters/claude/agents/scripts/invoke-claude-api.sh",
        "adapters/claude/agents/scripts/invoke-claude-prompt.sh",
        "adapters/claude/agents/scripts/invoke-codex-prompt.sh",
        "adapters/claude/agents/scripts/validate-skill-pack.sh",
        "src.codex/skills/lead/scripts/check-publication-safety.sh",
        "src.codex/skills/lead/scripts/validate-skill-pack.sh",
    }
)
BASH = shutil.which("bash")
BASH_SMOKE_AVAILABLE = BASH is not None and os.name != "nt"


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


INSTALLER = _load(ROOT / "scripts" / "production_installer.py", "production_installer_test")

RETIRED_PASSIVE_POLLING_PS1 = b"""<#
.SYNOPSIS
    Thin wrapper around check-passive-polling-stop.py for PowerShell hosts.
.DESCRIPTION
    Hook entry shape (Stop):
      powershell -NoProfile -ExecutionPolicy Bypass -File <this-script>
    stdin: Stop JSON envelope from Claude Code or Codex.
    stdout: block JSON if a passive-polling stop is detected without a
            relevant current-turn state probe; nothing otherwise.
    exit: always 0 (decision carried by stdout payload; fail-open on any
          internal error so legitimate work is never blocked).
#>
param()

$ErrorActionPreference = 'Continue'

try {
  $scriptDir = Split-Path -Parent $PSCommandPath
  $helper = Join-Path $scriptDir 'check-passive-polling-stop.py'

  $pythonCmd = Get-Command python3 -ErrorAction SilentlyContinue
  if (-not $pythonCmd) {
    $pythonCmd = Get-Command python -ErrorAction SilentlyContinue
  }
  if (-not $pythonCmd) { exit 0 }
  if (-not (Test-Path -LiteralPath $helper -PathType Leaf)) { exit 0 }

  $stdinText = [Console]::In.ReadToEnd()
  $stdinText | & $pythonCmd.Source $helper
} catch {
  # fail-open on any wrapper-side error
}

exit 0
"""


def test_no_powershell_implementation_files_remain() -> None:
    relative_paths = (path.relative_to(ROOT) for path in ROOT.rglob("*.ps1"))
    actual = {
        path.as_posix() for path in relative_paths if ".scratch" not in path.parts
    }
    assert actual == set()


def test_python_ownership_policy_is_repo_local() -> None:
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    hygiene = (
        ROOT / "shared" / "references" / "repository-source-hygiene.md"
    ).read_text(encoding="utf-8")
    release_notes = (ROOT / "RELEASE_NOTES.md").read_text(encoding="utf-8")

    for text in (agents, hygiene):
        assert "Python owns executable-script logic" in text
        assert "thin unconditional launcher" in text
        assert "rollback copy" in text
        assert "not shared installed governance for arbitrary target projects" in text or "not a rule installed into arbitrary target repositories" in text
    assert "Python as the sole owner of executable script logic" in release_notes


def _production_shell_entrypoints(root: Path = ROOT) -> frozenset[str]:
    return frozenset(
        relative.as_posix()
        for path in root.rglob("*.sh")
        if ".scratch" not in (relative := path.relative_to(root)).parts
        and ".git" not in relative.parts
        and relative.as_posix()
        not in DEPRECATED_EXAMPLE_COMPATIBILITY_SHELL_ENTRYPOINTS
    )


def test_shell_census_does_not_filter_a_worktree_because_its_ancestor_is_scratch(
    tmp_path: Path,
) -> None:
    """Only a repo-relative .scratch segment is excluded from shell census."""

    worktree = tmp_path / ".scratch" / "detached-worktree"
    script = worktree / "scripts" / "probe.sh"
    script.parent.mkdir(parents=True)
    script.write_text("#!/bin/sh\n", encoding="utf-8")
    assert _production_shell_entrypoints(worktree) == frozenset({"scripts/probe.sh"})


def _assert_thin_python_launcher(text: str) -> None:
    """Reject shell-owned behavior while allowing interpreter discovery/error text."""
    assert text.startswith("#!")
    assert "command -v python" in text
    assert 'exec "$' in text
    assert ".py" in text
    forbidden = (
        "case ",
        "function ",
        "() {",
        "<<",
        "\ncat ",
        "\nsed ",
        "\ngrep ",
        "\nawk ",
        "\ngit ",
        "\ncurl ",
        "python -c",
        "\nsource ",
    )
    assert not any(token in text for token in forbidden)


def test_production_shell_census_is_exact_and_python_owned() -> None:
    assert _production_shell_entrypoints() == PRODUCTION_SHELL_ENTRYPOINTS
    guarded_entrypoints = (
        PRODUCTION_SHELL_ENTRYPOINTS
        | DEPRECATED_EXAMPLE_COMPATIBILITY_SHELL_ENTRYPOINTS
    )
    for relative in guarded_entrypoints:
        shell = ROOT / relative
        assert shell.with_suffix(".py").is_file(), relative
        _assert_thin_python_launcher(shell.read_text(encoding="utf-8"))


def test_shell_launcher_rejects_independent_logic_fixture() -> None:
    bad_launcher = """#!/usr/bin/env bash
command -v python3 >/dev/null
git status --short
exec \"$PYTHON\" \"$SCRIPT_DIR/owner.py\" \"$@\"
"""
    with pytest.raises(AssertionError):
        _assert_thin_python_launcher(bad_launcher)


def test_global_home_selection_uses_home_when_posix_lacks_userprofile() -> None:
    assert INSTALLER._select_global_home_environment(
        None, "/tmp/orchestrarium-home", platform="posix"
    ) == ("HOME", "/tmp/orchestrarium-home", None)


def test_global_home_selection_ignores_userprofile_on_posix() -> None:
    assert INSTALLER._select_global_home_environment(
        "/ignored-userprofile",
        "/tmp/orchestrarium-home",
        platform="posix",
    ) == ("HOME", "/tmp/orchestrarium-home", None)


@pytest.mark.parametrize(
    ("userprofile", "home", "platform", "required"),
    (
        ("/ignored-userprofile", None, "posix", "HOME"),
        (None, "C:/ignored-home", "nt", "USERPROFILE"),
    ),
)
def test_global_home_does_not_fall_back_to_other_platform_variable(
    userprofile: str | None, home: str | None, platform: str, required: str,
) -> None:
    with pytest.raises(ValueError, match=rf"^E_GLOBAL_HOME_AMBIGUOUS: {required} is required$"):
        INSTALLER._select_global_home_environment(userprofile, home, platform=platform)


def test_install_docs_match_platform_global_home_contract() -> None:
    install = " ".join((ROOT / "INSTALL.md").read_text(encoding="utf-8").split())
    assert (
        "POSIX global install uses `HOME`; "
        "Windows uses `USERPROFILE` with no fallback to `HOME`."
        in install
    )


@pytest.mark.skipif(
    not BASH_SMOKE_AVAILABLE,
    reason="POSIX bash launcher smoke is unavailable on this host",
)
@pytest.mark.parametrize(
    "entrypoint",
    sorted(
        PRODUCTION_SHELL_ENTRYPOINTS
        | DEPRECATED_EXAMPLE_COMPATIBILITY_SHELL_ENTRYPOINTS
    ),
)
def test_posix_launcher_forwards_stdin_argv_and_exit_code(entrypoint: str) -> None:
    shell = ROOT / entrypoint
    with tempfile.TemporaryDirectory() as td:
        temp = Path(td)
        argv_path = temp / "argv.txt"
        stdin_path = temp / "stdin.txt"
        for executable in ("python", "python3"):
            fake_python = temp / executable
            fake_python.write_text(
                "#!/usr/bin/env bash\n"
                'if [ "$#" -eq 2 ] && [ "$1" = "-c" ]; then exit 0; fi\n'
                "printf '%s\\n' \"$@\" > \"$LAUNCHER_ARGV\"\n"
                "cat > \"$LAUNCHER_STDIN\"\n"
                "exit 23\n",
                encoding="utf-8",
            )
            fake_python.chmod(0o755)
        env = os.environ.copy()
        env["PATH"] = str(temp) + os.pathsep + env.get("PATH", "")
        env["LAUNCHER_ARGV"] = str(argv_path)
        env["LAUNCHER_STDIN"] = str(stdin_path)
        result = subprocess.run(
            [BASH, str(shell), "first", "second value"],
            input="stdin payload\n",
            text=True,
            encoding="utf-8",
            capture_output=True,
            cwd=temp,
            env=env,
        )
        assert result.returncode == 23, (entrypoint, result.stderr)
        argv = argv_path.read_text(encoding="utf-8").splitlines()
        assert Path(argv[0]).resolve() == shell.with_suffix(".py").resolve()
        assert argv[1:] == ["first", "second value"]
        assert stdin_path.read_text(encoding="utf-8") == "stdin payload\n"


@pytest.mark.skipif(
    not BASH_SMOKE_AVAILABLE,
    reason="POSIX bash installer dry-run is unavailable on this host",
)
@pytest.mark.parametrize(
    ("entrypoint", "provider"),
    (("scripts/install-codex.sh", "codex"), ("scripts/install-claude.sh", "claude")),
    ids=("codex", "claude"),
)
def test_posix_global_dry_run_uses_home_without_changing_either_profile(
    entrypoint: str, provider: str, tmp_path: Path,
) -> None:
    base = tmp_path.resolve(strict=True)
    home = base / "home"
    ignored_userprofile = base / "ignored-userprofile"
    home.mkdir()
    ignored_userprofile.mkdir()
    user_file = ignored_userprofile / "keep.txt"
    original = b"unrelated user data\n"
    user_file.write_bytes(original)
    original_stat = user_file.stat()

    env = {**os.environ, "HOME": str(home), "USERPROFILE": str(ignored_userprofile)}
    # Exercise provider defaults beneath the fixture HOME, not caller overrides.
    env.pop("CODEX_HOME", None)
    env.pop("CLAUDE_CONFIG_DIR", None)
    result = subprocess.run(
        [BASH, str(ROOT / entrypoint), "--global", "--dry-run", "--no-hypothesis-hook"],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
    )

    assert result.returncode == 0, result.stdout + result.stderr
    lines = [line.strip() for line in result.stdout.splitlines()]
    target = home / f".{provider}"
    assert [line for line in lines if line.startswith("Target:")] == [f"Target: {target}"]
    assert lines.count("RESULT: DRY-RUN complete (no files modified).") == 1
    assert tuple(home.iterdir()) == ()
    assert tuple(ignored_userprofile.iterdir()) == (user_file,)
    assert user_file.read_bytes() == original
    current_stat = user_file.stat()
    assert os.path.samestat(original_stat, current_stat)
    assert current_stat.st_mtime_ns == original_stat.st_mtime_ns


def test_unsupported_platform_refuses_dry_run_before_target_selection(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    # Simulate the platform fact, not the admission result or the error path.
    monkeypatch.setattr(INSTALLER, "os", SimpleNamespace(name="unsupported", environ=os.environ))

    def unexpected_target(*args, **kwargs):
        pytest.fail("unsupported platform reached installer target selection")

    monkeypatch.setattr(INSTALLER, "_target", unexpected_target)
    assert INSTALLER.install("codex", ["--global", "--dry-run", "--no-hypothesis-hook"]) == 1
    output = capsys.readouterr()
    assert output.out == ""
    assert output.err == (
        "FAIL: E_INSTALLER_PLATFORM_UNSUPPORTED: this host has no qualified installer backend. "
        "No target or staging operations were started.\n"
    )


def test_publication_scanner_python_mirrors_match_canon() -> None:
    canon = (ROOT / "scripts/universal-hooks/scripts/check-publication-safety.py").read_bytes()
    assert (ROOT / 'adapters/claude/agents/scripts/check-publication-safety.py').read_bytes() == canon
    assert (ROOT / "src.codex/skills/lead/scripts/check-publication-safety.py").read_bytes() == canon


@pytest.mark.parametrize(
    "manifest,source,relative",
    (
        (
            INSTALLER._CODEX_RETIRED_PS1,
            ROOT / "src.codex/skills/lead/scripts/check-publication-safety.ps1",
            "skills/lead/scripts/check-publication-safety.ps1",
        ),
        (
            INSTALLER._CLAUDE_RETIRED_PS1,
            ROOT / 'adapters/claude/agents/scripts/check-publication-safety.ps1',
            "agents/scripts/check-publication-safety.ps1",
        ),
    ),
)
def test_publication_scanner_powershell_wrapper_is_retired_not_shipped(
    manifest: dict[str, str], source: Path, relative: str
) -> None:
    assert relative in manifest
    assert not source.exists()
    assert source.with_suffix(".py").is_file()


@pytest.mark.parametrize(
    "manifest,relative",
    (
        (
            INSTALLER._CODEX_RETIRED_PS1,
            "skills/lead/scripts/check-passive-polling-stop.ps1",
        ),
        (
            INSTALLER._CLAUDE_RETIRED_PS1,
            "agents/scripts/check-passive-polling-stop.ps1",
        ),
    ),
)
def test_retired_cleanup_removes_only_exact_pack_bytes(
    tmp_path: Path, manifest: dict[str, str], relative: str
) -> None:
    expected = manifest[relative]
    target = tmp_path / relative
    target.parent.mkdir(parents=True)
    assert hashlib.sha256(RETIRED_PASSIVE_POLLING_PS1).hexdigest() == expected

    target.write_bytes(RETIRED_PASSIVE_POLLING_PS1)
    INSTALLER._reclaim_retired(tmp_path, {relative: expected}, False)
    assert not target.exists()

    target.write_bytes(RETIRED_PASSIVE_POLLING_PS1 + b"\ncustom")
    INSTALLER._reclaim_retired(tmp_path, {relative: expected}, False)
    assert target.read_bytes() == RETIRED_PASSIVE_POLLING_PS1 + b"\ncustom"


def test_retired_cleanup_preserves_retained_custom_reference_and_unknown_target(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    relative = "skills/lead/hooks/check-mcp-momentum.py"
    target = tmp_path / relative
    target.parent.mkdir(parents=True)
    stock = b"synthetic retired audit\n"
    target.write_bytes(stock)
    manifest = {relative: hashlib.sha256(stock).hexdigest()}
    registration = tmp_path / "hooks.json"
    registration.write_text(json.dumps({
        "metadata": "keep",
        "hooks": {"PreToolUse": [{"hooks": [{
            "type": "command",
            "command": f"{Path(sys.executable).as_posix()} {target.as_posix()} --custom",
        }]}]},
    }), encoding="utf-8")
    health = INSTALLER._hook_health_module(ROOT)
    context = {"registration": registration, "platform": "codex", "host_os": "windows", "hook_health": health}
    INSTALLER._reclaim_retired(tmp_path, manifest, False, **context)
    assert target.read_bytes() == stock
    assert "preserv" in capsys.readouterr().out.lower()

    registration.write_text('{"hooks":{"PreToolUse":[{"hooks":[{"type":"command","command":"opaque-user-hook"}]}]}}', encoding="utf-8")
    INSTALLER._reclaim_retired(tmp_path, manifest, False, **context)
    assert target.read_bytes() == stock
    assert "unresolved" in capsys.readouterr().out.lower()

    registration.write_text('{"hooks":{}}', encoding="utf-8")
    INSTALLER._reclaim_retired(tmp_path, manifest, False, **context)
    assert not target.exists()


@pytest.mark.parametrize("subroot", ["agents", "skills", "commands"])
@pytest.mark.parametrize("layout", ["logical", "physical", "parent-alias"])
@pytest.mark.parametrize("dry_run", [True, False])
def test_retirement_preserves_unbound_history_in_linked_storage(
    tmp_path: Path, subroot: str, layout: str, dry_run: bool,
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    profile = tmp_path / "home" / ".claude"
    profile.mkdir(parents=True)
    physical = tmp_path / "user-store"
    physical.mkdir()
    logical = profile / subroot
    if os.name == "nt":
        subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(logical), str(physical)],
                       check=True, capture_output=True)
    else:
        logical.symlink_to(physical, target_is_directory=True)
    stock = b"retired fixture bytes"
    installed = physical / "owned-shaped.txt"
    installed.write_bytes(stock)
    before = installed.stat()
    identity = logical.lstat(), os.readlink(logical)
    _, authority = INSTALLER._resolve_global_claude_linked_subroot(
        ROOT, profile, "global", subroot)
    assert authority is not None
    transaction = INSTALLER._InstallTransaction([], enabled=False)
    owner = INSTALLER._CreateOnlyMutablePath(profile.parent, transaction, dry_run=dry_run)
    linked_owner = INSTALLER._CreateOnlyMutablePath(
        physical, transaction, dry_run=dry_run, linked_authority=authority)
    if layout == "physical":
        root, relative, mutable = physical, installed.name, linked_owner
        fallbacks = (owner,)
    elif layout == "logical":
        root, relative, mutable = profile, f"{subroot}/{installed.name}", owner
        fallbacks = (linked_owner,)
    else:
        alias = profile / "legacy-scripts"
        if os.name == "nt":
            subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(alias), str(physical)],
                           check=True, capture_output=True)
        else:
            alias.symlink_to(physical, target_is_directory=True)
        root, relative, mutable = profile, f"{alias.name}/{installed.name}", owner
        fallbacks = ()  # Even a writer without the declared-root binding cannot claim this alias.

    read_bytes = Path.read_bytes
    def track_payload_read(path):
        if path == installed or path == root / relative:
            pytest.fail("Unproven linked retirement must not read the candidate payload")
        return read_bytes(path)

    def forbid_remove(*args, **kwargs):
        pytest.fail("Unproven linked retirement must not request removal")

    with monkeypatch.context() as scoped:
        scoped.setattr(Path, "read_bytes", track_payload_read)
        scoped.setattr(linked_owner, "remove_exact_file", forbid_remove)
        assert INSTALLER._reclaim_retired(root, {relative: hashlib.sha256(stock).hexdigest()},
            dry_run, transaction=transaction, mutable_owner=mutable,
            fallback_owners=fallbacks) == ()
    assert "historical ownership" in capsys.readouterr().out
    assert installed.read_bytes() == stock
    assert installed.stat().st_ino == before.st_ino
    assert logical.lstat().st_ino == identity[0].st_ino
    assert os.readlink(logical) == identity[1]


@pytest.mark.parametrize("linked", [False, True])
@pytest.mark.parametrize("independent_write", [False, True])
def test_retirement_snapshot_and_writer_claim_follow_same_boundary(
    tmp_path: Path, linked: bool, independent_write: bool,
) -> None:
    profile = tmp_path / "home" / ".claude"
    profile.mkdir(parents=True)
    logical = profile / "agents"
    physical = tmp_path / "user-store" if linked else logical
    physical.mkdir()
    if linked:
        if os.name == "nt":
            subprocess.run(["cmd.exe", "/d", "/c", "mklink", "/J", str(logical), str(physical)],
                           check=True, capture_output=True)
        else:
            logical.symlink_to(physical, target_is_directory=True)
    _, authority = INSTALLER._resolve_global_claude_linked_subroot(ROOT, profile, "global", "agents")
    assert linked == (authority is not None)
    authorities = (authority,) if authority is not None else ()
    retired = Path("agents/scripts/check-passive-polling-stop.ps1")
    assert retired.as_posix() in INSTALLER._CLAUDE_RETIRED_PS1
    physical_leaf = physical / retired.relative_to("agents")
    source = tmp_path / "synthetic-source"
    source.mkdir()
    common = dict(provider="claude", source=source, target=profile,
                  agents_root=profile, docs_target=profile / "CLAUDE.md",
                  canonical_skills_target=profile / "skills", mode_target=None,
                  registration=profile / "settings.json", shared_mode_target=None,
                  linked_authorities=authorities)
    paths = INSTALLER._installer_mutation_paths(
        **common, source_tree=source, target_tree=physical, register_hooks=False,
        canonical_skill_snapshots=(physical_leaf,) if independent_write else (),
    )
    assert paths.count(physical_leaf) == int(not linked) + int(independent_write)
    records = INSTALLER._post_materialization_writer_destinations(
        **common, root=ROOT, hooks_enabled=False, codex_post_tree_runtime=(),
    )
    declared = {record.destination for record in records if record.writer_id == "retired-reclaim"}
    assert (profile / retired in declared) == (not linked)
    assert profile / "CLAUDE.md" in paths


def test_ordinary_retired_shell_has_transaction_image_and_preserves_neighbor(tmp_path: Path) -> None:
    profile = tmp_path / ".claude"
    source = tmp_path / "source"
    source.mkdir()
    relative = "scripts/turn-anchor-reminder.sh"
    path = profile / relative
    path.parent.mkdir(parents=True)
    path.write_bytes(b"retired fixture")
    neighbor = path.with_name("user-notes.txt")
    neighbor.write_bytes(b"preserve")
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    args = dict(provider="claude", source=source, target=profile, agents_root=profile,
                docs_target=profile / "CLAUDE.md", source_tree=source,
                target_tree=profile / "agents", canonical_skills_target=profile / "skills",
                mode_target=None, registration=profile / "settings.json", shared_mode_target=None,
                register_hooks=False)
    paths = INSTALLER._installer_mutation_paths(**args)
    assert path in paths and neighbor not in paths
    with INSTALLER._InstallTransaction(paths, enabled=True) as transaction:
        owner = INSTALLER._CreateOnlyMutablePath(tmp_path, transaction, dry_run=False)
        assert INSTALLER._reclaim_retired(profile, {relative: digest}, False,
            transaction=transaction, mutable_owner=owner) == ((path, digest),)
        assert not path.exists()
        transaction.commit()
    assert neighbor.read_bytes() == b"preserve"


def test_codex_production_entrypoint_respects_platform_contract(
    tmp_path: Path,
) -> None:
    """The admitted backends use the source role manifest as a payload oracle, not a receipt."""

    base = tmp_path.resolve(strict=True)
    project = base / "project"
    project.mkdir()
    home = base / "profile-home"
    codex_home = home / ".codex"
    codex_home.mkdir(parents=True)
    # Project installs can read global defaults. Bind every home route to this fixture.
    env = codex_hook_host_env(
        {**os.environ, "HOME": str(home), "USERPROFILE": str(home), "CODEX_HOME": str(codex_home)},
        ROOT,
    )
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "scripts" / "install-codex.py"),
            "--target",
            str(project),
            "--force",
            "--allow-unsafe-target",
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    assert "RESULT: OK - Codex pack installed" in result.stdout

    source_manifest = json.loads(
        (ROOT / "src.codex" / "agents" / "orchestrarium-role-manifest.json").read_text(
            encoding="utf-8"
        )
    )
    installed_agents = project / ".codex" / "agents"
    assert len(source_manifest["roles"]) == 18
    assert not (installed_agents / "orchestrarium-role-manifest.json").exists()
    for role_name, source_record in source_manifest["roles"].items():
        assert (installed_agents / source_record["relativePath"]).is_file()
    assert not hasattr(INSTALLER, "_reclaim_codex_presets")


@pytest.mark.parametrize("script", ("scripts/install-codex.py", "scripts/install-claude.py"))
def test_python_installers_expose_help(script: str) -> None:
    result = subprocess.run(
        [sys.executable, str(ROOT / script), "--help"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    assert result.returncode == 0
    assert "--hook-runtime" not in result.stdout
