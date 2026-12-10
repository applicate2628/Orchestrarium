"""Real Git range regressions for scanner size-neutral coverage."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest


SCANNER = (
    Path(__file__).resolve().parents[1]
    / "scripts" / "universal-hooks" / "scripts" / "check-publication-safety.py"
)
FORMER_LINE_BOUND = 8 * 1024 * 1024
# Synthetic lexical control, not a credential.
EOF_CONTROL = b"".join((b" to", b"ken", b" = ", b"A1B2C3D4E5F6G7H8IJK"))


@pytest.mark.parametrize("object_format", ("sha1", "sha256"))
@pytest.mark.parametrize(
    ("byte", "suffix", "count", "kind", "finding"),
    [
        (b"\0", b"", FORMER_LINE_BOUND, "binary", False),
        (b"\0", b"\0", FORMER_LINE_BOUND, "binary", False),
        (b"\0", b"\n", FORMER_LINE_BOUND, "binary", False),
        (b"x", b"x", FORMER_LINE_BOUND, "text", False),
        (b"x", EOF_CONTROL, FORMER_LINE_BOUND + 1 - len(EOF_CONTROL), "text", True),
    ],
    ids=("binary-at-bound", "binary-past-bound", "binary-final-lf", "text-past-bound", "text-eof-finding"),
)
def test_complete_real_range_does_not_depend_on_line_length(
    tmp_path, object_format, byte, suffix, count, kind, finding
):
    git = shutil.which("git")
    if git is None:
        pytest.skip("Git is required for range coverage")
    origin = tmp_path / "empty.git"
    repo = tmp_path / "repo"
    fmt = f"--object-format={object_format}"
    home = tmp_path / "isolated-home"
    template = tmp_path / "empty-template"
    hooks = tmp_path / "empty-hooks"
    for directory in (home, template, hooks):
        directory.mkdir()
    config = home / "gitconfig"
    config.touch()
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("GIT_")}
    env.pop("ORCHE_PUBLICATION_SCAN_SECONDS", None)
    env.update(
        HOME=str(home),
        USERPROFILE=str(home),
        XDG_CONFIG_HOME=str(home),
        GIT_CONFIG_GLOBAL=str(config),
        GIT_CONFIG_NOSYSTEM="1",
        GIT_TEMPLATE_DIR=str(template),
        GIT_ALLOW_PROTOCOL="file",
    )

    def run_git(*args, cwd=tmp_path):
        return subprocess.run(
            [git, *args], cwd=cwd, env=env, check=True, capture_output=True, timeout=20
        )

    run_git("init", "-q", "--bare", fmt, str(origin))
    run_git("init", "-q", "-b", "main", fmt, str(repo))
    run_git("config", "user.name", "Fixture", cwd=repo)
    run_git("config", "user.email", "fixture@example.invalid", cwd=repo)
    run_git("config", "core.autocrlf", "false", cwd=repo)
    run_git("config", "core.hooksPath", str(hooks), cwd=repo)
    run_git("remote", "add", "origin", str(origin), cwd=repo)
    (repo / "fixture.dat").write_bytes(byte * count + suffix)
    run_git("add", "fixture.dat", cwd=repo)
    run_git("commit", "-qm", "Benign scanner coverage input", cwd=repo)
    proc = subprocess.run(
        [sys.executable, "-I", "-B", str(SCANNER), "--range", "origin", "main"],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert run_git("--git-dir", str(origin), "for-each-ref", cwd=tmp_path).stdout == b""
    if finding:
        assert proc.returncode == 1, proc.stdout + proc.stderr
        assert "PS-FINDING-CONTENT" in proc.stderr
        assert "publication-safety: clean" not in proc.stdout + proc.stderr
        return
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "history=complete" in proc.stdout
    assert "messages=complete" in proc.stdout
    assert "blobs=1," in proc.stdout and "subjects=1," in proc.stdout
    assert f"blob-bytes={count + len(suffix)}," in proc.stdout
    assert f"{kind}=1," in proc.stdout
