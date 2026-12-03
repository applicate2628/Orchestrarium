"""Owned Windows restart witness for the stock shared-hooks-only publisher.

Uses the existing isolated fixture's Codex trust boundary substitute. Both file
writes are real; only the dedicated test child is forcibly stopped. This does
not qualify live Codex/OneDrive readers, power loss, or sync-wide recovery.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time
from types import SimpleNamespace

import pytest

from test_shared_hooks_only import PI, ROOT, shared_prior


_ARGS = ["--global", "--shared-hook-runtime", "--hooks-only"]


class _KnownRecoveryGap(Exception):
    """Exact acknowledged mixed image survived; no other error is an xfail."""


def _members(case: Path) -> dict[str, Path]:
    common = case / "shared" / "hooks.json"
    return {
        "registration": common,
        "inventory": common.parent / "codex-hook-inventory.json",
        "settings": case / "operator-home" / ".codex" / "config.toml",
    }


def _view(case: Path) -> dict[str, str]:
    return {key: hashlib.sha256(path.read_bytes()).hexdigest()
            for key, path in _members(case).items()}


def _assert_coherent_successor(case: Path) -> None:
    members = _members(case)
    alias = case / "operator-home" / ".codex" / "hooks.json"
    health = PI._hook_health_module(ROOT)
    authority = health._inventory_authority(alias, members["inventory"], for_write=False)
    host = "windows" if sys.platform == "win32" else "posix"
    expected = health._render_codex_inventory(
        health._load(members["registration"]), authority=authority,
        specs=PI._hook_specs("codex", case / "successor" / "lead"),
        host_os=host, portable=True,
    )
    assert members["inventory"].read_bytes() == expected


def _record(case: Path, name: str, payload: dict) -> None:
    # Test-only exclusive witness, not an installer receipt or authority.
    partial = case / (name + ".tmp")
    with partial.open("x", encoding="utf-8") as handle:
        json.dump(payload, handle)
    partial.rename(case / name)


def _read(case: Path, name: str) -> dict:
    return json.loads((case / name).read_bytes())


def _runtime(case: Path, monkey: pytest.MonkeyPatch) -> list[str]:
    old = case / "retained" / "lead"
    new = case / "successor" / "lead"
    health = PI._hook_health_module(ROOT)
    monkey.setattr(PI, "_retained_codex_hook_root", lambda *_: new)
    monkey.setattr(PI, "_resolve_global_home", lambda: case / "operator-home")
    monkey.setattr(PI, "_hook_health_module", lambda _: health)
    monkey.setattr(health, "resolve_codex_command", lambda *_: ["local-fixture"])
    monkey.setattr(PI, "_run", lambda *_a, **_kw: SimpleNamespace(returncode=0))
    monkey.setattr(PI, "_run_hook_health_bounded",
                    lambda *_a, **_kw: SimpleNamespace(returncode=0))

    def select_previous(_root, package):
        assert package == old.parent
        return old, Path(sys.executable), PI._hook_specs("codex", old)

    monkey.setattr(PI, "_previous_retained_hook_root", select_previous)
    return [*_ARGS, "--previous-retained-release", str(old.parent)]


def _child(case: Path, mode: str) -> int:
    assert case.is_absolute() and case.name == "hot-ship-fixture"
    assert (case / "owned-test-root").read_bytes() == b"isolated-test"
    with pytest.MonkeyPatch.context() as monkey:
        if mode != "restart":
            fixture = shared_prior.__wrapped__(case, monkey, SimpleNamespace(param=False))
            assert PI.install("codex", _ARGS) == 0  # Reach a consistent retained old generation first.
            assert json.loads(fixture.sidecar.read_bytes())["schemaVersion"] == 2
            for _, script, _, _ in PI._hook_specs("codex", fixture.retained):
                successor_script = case / "successor" / "lead" / script.relative_to(fixture.retained)
                successor_script.parent.mkdir(parents=True, exist_ok=True)
                successor_script.write_bytes(script.read_bytes())
            _record(case, "old.json", _view(case))
        args = _runtime(case, monkey)
        if mode == "interrupt":
            publish = PI._publish_hook_data

            def stop_point(helper, path, data, owner, *, remove):
                assert path == case / "operator-home" / ".codex" / "hooks.json" and not remove
                publish(helper, path, data, owner, remove=remove)
                _record(case, "replaced-registration.json", _view(case))
                while True:
                    time.sleep(0.1)  # Parent terminates only its still-owned test child.

            monkey.setattr(PI, "_publish_hook_data", stop_point)
        return PI.install("codex", args)


def _fixture(tmp_path: Path) -> Path:
    case = tmp_path / "hot-ship-fixture"
    case.mkdir()
    (case / "owned-test-root").write_bytes(b"isolated-test")
    return case


def _spawn(case: Path, mode: str) -> subprocess.Popen:
    return subprocess.Popen([sys.executable, "-B", str(Path(__file__).resolve()),
                             str(case), mode], cwd=case,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)


def _run(case: Path, mode: str) -> tuple[int, str]:
    with _spawn(case, mode) as child:
        try:
            _stdout, stderr = child.communicate(timeout=90)
        finally:
            if child.poll() is None:
                child.kill()
                child.communicate(timeout=10)
    return child.returncode, stderr


def _interrupt(case: Path) -> dict:
    marker = case / "replaced-registration.json"
    with _spawn(case, "interrupt") as child:
        try:
            deadline = time.monotonic() + 90
            while not marker.exists() and child.poll() is None and time.monotonic() < deadline:
                time.sleep(0.1)
            assert marker.exists() and child.poll() is None, "did not reach physical write boundary"
            child.kill()
            child.communicate(timeout=10)
        finally:
            if child.poll() is None:
                child.kill()
                child.communicate(timeout=10)
    assert child.returncode != 0
    mixed = _view(case)
    assert mixed == _read(case, marker.name)
    old = _read(case, "old.json")
    assert mixed["registration"] != old["registration"]
    assert all(mixed[key] == old[key] for key in ("inventory", "settings"))
    return mixed


def test_consistent_predecessor_updates_both_members(tmp_path):
    case = _fixture(tmp_path)
    rc, error = _run(case, "ordinary")
    assert rc == 0, error
    current, old = _view(case), _read(case, "old.json")
    assert all(current[key] != old[key] for key in ("registration", "inventory"))
    assert current["settings"] == old["settings"]
    _assert_coherent_successor(case)


@pytest.mark.xfail(strict=True, raises=_KnownRecoveryGap,
                   reason="existing installer has exception rollback but no durable restart owner")
def test_exact_owned_restart_does_not_leave_mixed_generation(tmp_path):
    case = _fixture(tmp_path)
    mixed = _interrupt(case)
    rc, error = _run(case, "restart")
    final = _view(case)
    if rc == 1 and final == mixed and "cause=validation-failed" in error:
        raise _KnownRecoveryGap("ordinary owner refused the unchanged mixed image")
    assert rc == 0, error
    assert final["settings"] == mixed["settings"]
    _assert_coherent_successor(case)


def test_restart_never_adopts_foreign_edit_to_mixed_registration(tmp_path):
    case = _fixture(tmp_path)
    _interrupt(case)
    registration = _members(case)["registration"]
    contents = json.loads(registration.read_bytes())
    unrelated, = (handler for groups in contents["hooks"].values()
                  for group in groups for handler in group["hooks"]
                  if handler["command"] == "foreign-user-handler")
    unrelated["command"] = "untouched-unrelated-operator-command"
    registration.write_text(json.dumps(contents), encoding="utf-8")
    foreign = _view(case)
    rc, _error = _run(case, "restart")
    assert rc == 1
    assert _view(case) == foreign


if __name__ == "__main__":
    case_path, child_mode = sys.argv[1:]
    sys.exit(_child(Path(case_path), child_mode))
