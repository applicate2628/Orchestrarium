"""Windows scanner source capture tolerates one stable-directory metadata race."""
import importlib.util
import os
from pathlib import Path
import sys
from unittest import mock

import pytest

GATE = Path(__file__).resolve().parents[1] / "scripts/universal-hooks/scripts/check-git-push-gate.py"


@pytest.fixture
def gate(monkeypatch):
    monkeypatch.syspath_prepend(str(GATE.parent))
    spec = importlib.util.spec_from_file_location("directory_capture_test_gate", GATE)
    module = importlib.util.module_from_spec(spec)
    monkeypatch.setitem(sys.modules, spec.name, module)
    spec.loader.exec_module(module)
    return module


@pytest.mark.skipif(os.name != "nt", reason="native Windows directory capture")
def test_one_ordinary_directory_mtime_change_restarts_whole_capture(gate, tmp_path):
    unrelated = tmp_path / "captured"
    unrelated.mkdir()
    original_open = gate._open_windows_path
    def open_after_normal_change(path, **kwargs):
        if path == unrelated:
            meta = unrelated.stat()
            os.utime(unrelated, ns=(meta.st_atime_ns, meta.st_mtime_ns + 2_000_000_000))
        return original_open(path, **kwargs)

    captured = ((), object())
    def once():
        if probe.call_count == 1:
            with mock.patch.object(gate, "_open_windows_path", side_effect=open_after_normal_change):
                fd, _ = gate._capture_directory(unrelated)
                os.close(fd)
        return captured

    with mock.patch.object(gate, "_capture_source_closure_once", side_effect=once, create=True) as probe:
        assert gate._capture_source_closure() == captured
        assert probe.call_count == 2


@pytest.mark.skipif(os.name != "nt", reason="native Windows directory capture")
@pytest.mark.parametrize("difference", [0, 1, 2, 3, 4])
def test_other_directory_differences_do_not_retry(gate, tmp_path, difference):
    before = gate._directory_generation(tmp_path)
    assert before[1] != 0
    after = list(before); after[difference] += 1
    def once():
        with mock.patch.object(gate, "_directory_generation", return_value=before), \
             mock.patch.object(gate, "_directory_identity", return_value=tuple(after)):
            gate._capture_directory(tmp_path)
    with mock.patch.object(gate, "_capture_source_closure_once", side_effect=once, create=True) as probe:
        with pytest.raises(ValueError, match="^directory-open-identity$"):
            gate._capture_source_closure()
        assert probe.call_count == 1


def test_second_drift_and_first_failed_cleanup_remain_terminal(gate):
    error_type = gate._ScannerDirectoryMetadataDrift
    with mock.patch.object(gate, "_capture_source_closure_once", side_effect=[error_type(), error_type()]) as probe:
        with pytest.raises(error_type):
            gate._capture_source_closure()
        assert probe.call_count == 2
    error = error_type()
    error.publication_gate_descriptor_cleanup_failures = ((34, OSError("close failure")),)
    with mock.patch.object(gate, "_capture_source_closure_once", side_effect=error) as probe:
        with pytest.raises(error_type) as refusal:
            gate._capture_source_closure()
        assert refusal.value is error
        assert probe.call_count == 1
