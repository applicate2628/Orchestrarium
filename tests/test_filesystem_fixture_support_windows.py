from __future__ import annotations

import os
from pathlib import Path

import pytest

from _filesystem_fixture_support import _make_directory_junction


@pytest.mark.skipif(os.name != "nt", reason="Windows junction coverage")
@pytest.mark.parametrize(
    ("link_name", "target_name"),
    [
        pytest.param("link", "target", id="plain"),
        pytest.param("linked folder", "target folder", id="spaces"),
        pytest.param("linked user's folder", "target & evidence folder", id="punctuation"),
    ],
)
def test_directory_junction_preserves_fixture_paths(
    tmp_path: Path, link_name: str, target_name: str
) -> None:
    target = tmp_path / target_name
    target.mkdir()
    (target / "proof.txt").write_bytes(b"native junction fixture")
    link = tmp_path / link_name

    try:
        _make_directory_junction(link, target)
    except pytest.skip.Exception as exc:
        pytest.fail(f"fixture could not create the native junction: {exc}", pytrace=False)

    assert os.path.isjunction(link)
    assert os.path.samefile(link, target)
    assert (link / "proof.txt").read_bytes() == b"native junction fixture"

@pytest.mark.skipif(os.name != "nt", reason="Windows junction coverage")
def test_directory_junction_keeps_existing_fixture_directory(tmp_path: Path) -> None:
    target = tmp_path / "target folder"
    target.mkdir()
    link = tmp_path / "occupied folder"
    link.mkdir()
    proof = link / "proof.txt"
    proof.write_bytes(b"existing directory")

    with pytest.raises(pytest.skip.Exception):
        _make_directory_junction(link, target)

    assert link.is_dir() and not os.path.isjunction(link)
    assert proof.read_bytes() == b"existing directory"
    assert list(target.iterdir()) == []
