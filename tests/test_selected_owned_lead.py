"""Narrow Lead delivery shares the installed owner; other client writes are never admitted."""
import hashlib
import importlib.util
import sys
from pathlib import Path

import pytest

from test_global_nonlead_receipt import _installer
from test_modified_lead_selection import state

ROOT = Path(__file__).resolve().parents[1]


def digest(data):
    return hashlib.sha256(data).hexdigest()


@pytest.fixture(scope="module")
def impl():
    return _installer()


def _fixture(impl):
    codec = impl._provider_ownership_module(ROOT)
    key = ".agents/skills/lead"
    rc = ".agents/skills/" + impl._LEAD_RECEIPT_NAME
    before = (("SKILL.md", digest(b"old")), ("scripts", "directory"), ("scripts/old.py", digest(b"retired")))
    after = (("SKILL.md", digest(b"new")), ("scripts", "directory"), ("scripts/lifecycle.py", digest(b"lifecycle")))
    receipt = impl._lead_receipt_bytes(impl._tree_manifest_sha256(before))
    files = {key+"/SKILL.md": before[0][1], key+"/scripts/old.py": before[2][1],
             rc: digest(receipt), ".agents/skills/analyst/SKILL.md": digest(b"neighbor")}
    dirs = [key, key+"/scripts", ".agents/skills/analyst"]
    payload = codec.encode_record(files, "codex", "global", directories=dirs)
    return codec, key, rc, before, after, receipt, payload


def test_existing_owner_changes_only_selected_subtree_and_keeps_noop_bytes(impl):
    codec, key, rc, before, after, receipt, payload = _fixture(impl)
    update = impl._selected_lead_provider_payload
    assert update(codec, payload, key, rc, receipt, before, before) == payload
    result = codec.decode_record(update(codec, payload, key, rc, receipt, before, after), "codex", "global")
    previous = codec.decode_record(payload, "codex", "global")
    assert result["files"] == {key+"/SKILL.md": digest(b"new"), key+"/scripts/lifecycle.py": digest(b"lifecycle"),
        rc: digest(impl._lead_receipt_bytes(impl._tree_manifest_sha256(after))),
        ".agents/skills/analyst/SKILL.md": digest(b"neighbor")}
    assert {k:v for k,v in result.items() if k!="files"} == {k:v for k,v in previous.items() if k!="files"}


@pytest.mark.parametrize("fault", ["missing-file", "extra-claim", "wrong-receipt", "missing-directory"])
def test_disagreeing_joint_owners_do_not_authorize_even_identical_candidate(impl, fault):
    codec, key, rc, before, _after, receipt, payload = _fixture(impl)
    record = codec.decode_record(payload, "codex", "global")
    if fault == "missing-file":
        del record["files"][key+"/SKILL.md"]
    elif fault == "extra-claim":
        record["files"][key+"/other"] = digest(b"outside")
    elif fault == "wrong-receipt":
        record["files"][rc] = digest(b"mismatch")
    else:
        record["directories"].remove(key+"/scripts")
    with pytest.raises(ValueError, match="E_PROVIDER_RECEIPT_DRIFT"):
        impl._selected_lead_provider_payload(codec, codec.serialize_record(record, "codex", "global"),
            key, rc, receipt, before, before)


def test_multi_client_never_dispatches_selected_lead(impl):
    spec = importlib.util.spec_from_file_location("lead_selected_entry", ROOT / "install.py")
    frontend = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(frontend)
    args = ["--global", "--update-owned-lead"]
    with pytest.raises(SystemExit) as invalid:
        frontend._selection(["--clients", "codex", "claude", *args])
    assert invalid.value.code == 2
    assert frontend.bundle_selected_operation(args) is None
    assert not impl._safe_nonlead_name("lead")


def test_installed_owner_updates_both_receipts_and_preserves_a_foreign_file(state, monkeypatch, capsys):
    """Exercise the existing real Windows owner. The predecessor is a synthetic old version."""
    impl, home = state.installer, state.home
    codec = impl._provider_ownership_module(ROOT)
    target = home / ".codex"
    target.mkdir()
    key = state.lead.relative_to(home).as_posix()
    rc = state.receipt.relative_to(home).as_posix()
    leaf = state.lead / "SKILL.md"
    original = leaf.read_bytes()
    leaf.write_bytes(original + b"\nOlder fixture version.\n")
    before = impl._stage_tree_manifest(state.lead, ignore_runtime_cache=True)
    state.receipt.write_bytes(impl._lead_receipt_bytes(impl._tree_manifest_sha256(before)))
    record = target / codec.RECEIPT_NAME
    files = {key+"/"+rel: value for rel, value in before if value != "directory"}
    dirs = [key, *(key+"/"+rel for rel, value in before if value == "directory")]
    files[rc] = digest(state.receipt.read_bytes())
    record.write_bytes(codec.encode_record(files, "codex", "global", directories=dirs))
    # An explicitly unselected skill need not be readable as a valid factory installation.
    other = state.skills / "analyst"
    other.mkdir()
    (other / "operator-note.txt").write_bytes(b"leave me alone")
    extra = state.lead / "independent.txt"
    extra.write_bytes(b"operator note")
    args = ["--global", "--update-owned-lead"]
    receipts = (state.receipt.read_bytes(), record.read_bytes())
    footprint = set(home.rglob("*"))
    assert impl.install("codex", args) == 1
    assert set(home.rglob("*")) == footprint
    assert extra.read_bytes() == b"operator note"
    assert (state.receipt.read_bytes(), record.read_bytes()) == receipts
    extra.unlink()  # Remove the test's own deliberate collision, not a recovery workaround.
    # A second writer arrives after observation but immediately before the lease check.
    # No transaction was admitted: reject drift without rolling back the peer.
    from contextlib import contextmanager
    from tempfile import gettempdir
    old_writers = impl._install_receipt_writers
    scratch = Path(gettempdir())
    recovery_before = set(scratch.glob("orchestrarium-install-transaction-*"))
    @contextmanager
    def peer_edit(*a, **kw):
        with old_writers(*a, **kw) as check:
            extra.write_bytes(b"peer after observation")
            yield check
    capsys.readouterr()
    with monkeypatch.context() as scoped:
        scoped.setattr(impl, "_install_receipt_writers", peer_edit)
        assert impl.install("codex", args) == 1
    result = capsys.readouterr()
    assert "E_CANONICAL_SKILLS_RECEIPT_DRIFT" in result.out + result.err
    assert "E_ROLLBACK" not in result.out + result.err
    assert (state.receipt.read_bytes(), record.read_bytes()) == receipts
    assert extra.read_bytes() == b"peer after observation"
    assert set(scratch.glob("orchestrarium-install-transaction-*")) == recovery_before
    extra.unlink()  # Remove our interleaving fixture so the genuine update can run.
    assert impl.install("codex", [*args, "--dry-run"]) == 0
    assert (state.receipt.read_bytes(), record.read_bytes()) == receipts

    # The aggregate has been written, but its canonical Lead may drift before commit.
    publish = impl._publish_bound_provider_receipt
    admitted_manifest = impl._admitted_tree_manifest
    commit = impl._InstallTransaction.commit
    published = []
    commits = []

    def publish_then_observe_drift(*a, **kw):
        result = publish(*a, **kw)
        assert record.read_bytes() != receipts[1]
        published.append(True)
        return result

    def observe_drift(transaction, path, *a, **kw):
        observed = admitted_manifest(transaction, path, *a, **kw)
        if published and path == state.lead:
            return (*observed, ("peer-note.txt", "0" * 64))
        return observed

    def watch_commit(transaction):
        commits.append(True)
        return commit(transaction)

    with monkeypatch.context() as scoped:
        scoped.setattr(impl, "_publish_bound_provider_receipt", publish_then_observe_drift)
        scoped.setattr(impl, "_admitted_tree_manifest", observe_drift)
        scoped.setattr(impl._InstallTransaction, "commit", watch_commit)
        assert impl.install("codex", args) == 1
    assert published == [True] and not commits
    assert leaf.read_bytes() == original + b"\nOlder fixture version.\n"
    assert (state.receipt.read_bytes(), record.read_bytes()) == receipts
    assert (other / "operator-note.txt").read_bytes() == b"leave me alone"

    assert impl.install("codex", args) == 0
    assert leaf.read_bytes() == original and (other / "operator-note.txt").read_bytes() == b"leave me alone"
    aggregate = codec.decode_record(record.read_bytes(), "codex", "global")["files"]
    assert aggregate[rc] == digest(state.receipt.read_bytes())
    assert aggregate[key+"/SKILL.md"] == digest(original)
    assert impl._read_lead_receipt(state.receipt)[2] == impl._tree_sha256(state.lead, ignore_runtime_cache=True)
    identical = (state.receipt.read_bytes(), record.read_bytes())
    assert impl.install("codex", args) == 0
    assert (state.receipt.read_bytes(), record.read_bytes()) == identical
