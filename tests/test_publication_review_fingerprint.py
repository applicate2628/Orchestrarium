"""Repository hash reuse never changes authority or hides snapshot drift."""
import hashlib
from pathlib import Path
import runpy
from types import SimpleNamespace
from unittest.mock import Mock, patch


def test_same_snapshot_hashes_once_but_drift_and_failure_cannot_use_stale_identity():
    scanner = runpy.run_path(str(Path(__file__).resolve().parents[1]
                                / "scripts/universal-hooks/scripts/check-publication-safety.py"))
    read = SimpleNamespace(snapshot={}, snapshot_id="fixture", usable_records=({},))
    repository_hash = Mock(side_effect=lambda domain, repo: "repo-" + repo["identity"])
    evaluation = scanner["ReviewEvaluation"](
        policy_module=SimpleNamespace(decode_policy_snapshot=lambda _: read, H=repository_hash),
        policy_read=read,
        repository_observation={"status": "captured", "repository": {"identity": "base"}, "diagnostic": "none"},
        execution="standalone-v1",
    )
    observed = []
    def deny(raw, subject, row, analysis):
        observed.append((subject["commitOid"], subject["rawPathBase64"],
                         subject["blobSha256"], subject["repositorySha256"]))
        return None
    evaluation._authority = deny
    raw_hash = Mock(side_effect=hashlib.sha256)
    fake_analysis = Mock(return_value={
        "complete": True, "refusal": None, "unresolved": [], "pathsRepresented": True,
        "candidates": [{"line": 3, "detectorClass": "synthetic"}],
    })
    finder = lambda _: False
    with patch.dict(evaluation.scan_text_subject.__globals__, {
        "analyze_review_candidates": fake_analysis,
        "hashlib": SimpleNamespace(sha256=raw_hash),
    }):
        def invoke(owner, path=b"file.txt", raw=b"synthetic"):
            rows = evaluation.scan_text_subject(
                raw, path.decode("ascii"), finder, subject_kind="history-blob", mode="range-blob-text",
                commit_oid=owner, raw_path=path, blob_oid="b"*40, git_mode="100644",
            )
            assert [(row.line, row.detector_class) for row in rows] == [(3, "synthetic")]

        invoke("first")
        invoke("second")
        assert repository_hash.call_count == 1
        assert raw_hash.call_count == 2
        assert fake_analysis.call_count == 1

        evaluation.repository["identity"] = "drifted"
        repository_hash.side_effect = ValueError("cannot canonicalize mutated input")
        try:
            invoke("blocked")
        except ValueError as exc:
            assert str(exc) == "cannot canonicalize mutated input"
        else:
            raise AssertionError("stale fingerprint masked error")
        assert len(observed) == 2
        assert evaluation.unresolved == 2
        repository_hash.side_effect = lambda domain, repo: "repo-" + repo["identity"]
        invoke("third", path=b"alternate.txt", raw=b"new raw")
    assert repository_hash.call_count == 3
    assert [row[0] for row in observed] == ["first", "second", "third"]
    assert [row[3] for row in observed] == ["repo-base", "repo-base", "repo-drifted"]
    assert observed[2][1:3] != observed[1][1:3]
    assert observed[2][2] == hashlib.sha256(b"new raw").hexdigest()
    assert evaluation.unresolved == 3

def test_fingerprint_key_is_exact_snapshot_used_for_digest_even_during_mutation():
    scanner = runpy.run_path(str(Path(__file__).resolve().parents[1]
                                / "scripts/universal-hooks/scripts/check-publication-safety.py"))
    read = SimpleNamespace(snapshot={}, snapshot_id="fixture", usable_records=({},))
    identity = {"nested": {"value": "before"}}

    def hash_and_mutate(_domain, snapshot):
        digest = "repo-" + snapshot["nested"]["value"]
        identity["nested"]["value"] = "after"
        return digest

    fingerprint = Mock(side_effect=hash_and_mutate)
    evaluation = scanner["ReviewEvaluation"](
        policy_module=SimpleNamespace(decode_policy_snapshot=lambda _: read, H=fingerprint),
        policy_read=read,
        repository_observation={"status": "captured", "repository": identity, "diagnostic": "none"},
        execution="standalone-v1",
    )
    # Leave constructor ownership intact and explicitly fault the caller's
    # live argument while the canonical hash is being computed.
    assert evaluation._subject_repository_fingerprint(identity) == "repo-before"
    assert evaluation._subject_repository_fingerprint(identity) == "repo-after"
    assert evaluation._subject_repository_fingerprint(identity) == "repo-after"
    assert fingerprint.call_count == 2
