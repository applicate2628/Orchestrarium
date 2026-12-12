"""Compare text acceleration with the unmodified publication policy."""
import asyncio
from pathlib import Path
import runpy

import pytest


SCANNER = Path(__file__).resolve().parents[1] / "scripts/universal-hooks/scripts/check-publication-safety.py"


@pytest.mark.parametrize("cap", [0, 2, None])
def test_batched_text_retains_the_shared_policy_and_visits_every_line(cap):
    scanner = runpy.run_path(str(SCANNER))
    marker = "AK" + "IA" + "A" * 16
    raw = ("α" + marker + "\npath fixture\r\n" + "clean line\n" * 8200
           + "invalid bytes here: ").encode() + bytes((255,)) + b"\npath fixture"

    class MirrorMatcher:
        def __init__(self):
            self.rows = []

        async def match(self, batch, deadline):
            assert deadline >= asyncio.get_running_loop().time()
            assert all(binary is False for _, binary in batch)
            self.rows.extend(batch)
            return tuple(tuple(scanner["_python_rule_matches"](line, binary=binary))
                         for line, binary in batch)

    def classifier(visited):
        def find(line):
            visited.append(line)
            return ["fixture"] if "path fixture" in line else []
        return find

    async def verify():
        matcher = MirrorMatcher()
        expected_visits, actual_visits = [], []
        expected = scanner["_content_hits"](
            raw.decode("utf-8", "replace"), "synthetic.txt", classifier(expected_visits),
            subject_kind="history-blob", max_findings=cap,
        )
        actual = await scanner["_text_content_hits_with_matcher"](
            raw, "synthetic.txt", classifier(actual_visits), matcher,
            asyncio.get_running_loop().time() + 30, max_findings=cap,
        )
        assert actual == expected
        assert actual_visits == expected_visits
        assert [line for line, _binary in matcher.rows] == expected_visits
        assert len(matcher.rows) > 8192

    asyncio.run(verify())


@pytest.mark.parametrize("cap", [0, 2, None])
def test_ordered_text_owners_share_frames_without_mixing_paths_or_spending_cap(cap):
    scanner = runpy.run_path(str(SCANNER))
    marker = "AK" + "IA" + "A" * 16
    first = (chr(945) + " " + marker + "\npath fixture\n").encode()
    second = b"path fixture\n" + marker.encode() + b"\n" + bytes((255,))
    owners = [(first, "a.txt", set()), (b"", "b-empty.txt", None),
              (second, "c.txt", {1})]

    def finder(visited):
        def find(line):
            visited.append(line)
            return ["fixture"] if "path fixture" in line else []
        return find

    class MirrorMatcher:
        def __init__(self):
            self.calls = []

        async def match(self, rows, deadline):
            assert deadline > asyncio.get_running_loop().time()
            self.calls.append(tuple(rows))
            return tuple(tuple(scanner["_python_rule_matches"](text, binary=binary))
                         for text, binary in rows)

    expected = []
    seen = []
    remaining = cap
    for raw, path, eligible_lines in owners:
        findings = scanner["_content_hits"](
            raw.decode("utf-8", "replace"), path, finder(seen),
            subject_kind="history-blob", max_findings=remaining, machine_path_lines=eligible_lines,
        )
        expected.append(findings)
        if remaining is not None:
            remaining -= len(findings)

    async def verify():
        matcher = MirrorMatcher()
        actual_seen = []
        actual = await scanner["_ordered_text_owner_findings"](
            owners, finder(actual_seen), matcher, asyncio.get_running_loop().time() + 30,
            max_findings=cap,
        )
        assert actual == expected
        assert actual_seen == seen
        assert len(matcher.calls) == 1
        assert len(matcher.calls[0]) == 5

    asyncio.run(verify())


@pytest.mark.parametrize("fault", ["none", "short-frame", "cancel"])
def test_ordered_text_owner_frames_bound_rows_and_do_not_return_partial_findings(fault):
    scanner = runpy.run_path(str(SCANNER))
    clean = b"clean\n" * 8189
    owners = [(clean + b"path marker\n", "a.txt", None),
              (b"other\npath marker\npath marker\n", "b.txt", {2})]

    class Matcher:
        def __init__(self):
            self.sizes = []

        async def match(self, rows, deadline):
            self.sizes.append(len(rows))
            if len(self.sizes) == 2:
                if fault == "short-frame":
                    return ()
                if fault == "cancel":
                    raise asyncio.CancelledError
            return tuple(() for _ in rows)

    async def verify():
        matcher = Matcher()
        visited = []

        def find(line):
            visited.append(line)
            return ["synthetic"] if line == "path marker" else []

        def run():
            return scanner["_ordered_text_owner_findings"](
                owners, find, matcher, asyncio.get_running_loop().time() + 30, max_findings=1,
            )

        if fault == "none":
            result = await run()
            assert [len(f) for f in result] == [1, 0]
            assert len(visited) == len(clean.splitlines()) + 2  # Only line 2 of b.txt is in its mask.
        else:
            exc = ValueError if fault == "short-frame" else asyncio.CancelledError
            with pytest.raises(exc):
                await run()
        assert matcher.sizes == [8192, 1]

    asyncio.run(verify())


def test_tree_path_cache_reuses_only_proven_clean_text_and_keeps_occurrence_identity():
    from collections import OrderedDict

    scanner = runpy.run_path(str(SCANNER))
    from_id, to_id = "a" * 64, "b" * 64
    marker = ("AK" + "IA" + "A" * 16).encode()
    calls = []
    clean = OrderedDict()
    findings = []

    def detector(text):
        calls.append(text)
        return []

    def scan(path, tree, review=None):
        scanner["_scan_tree_path"](path, tree, detector, findings, review, clean)

    scan(b"known/clean.txt", from_id)
    scan(b"known/clean.txt", to_id)
    assert calls == ["known/clean.txt"]
    assert not findings

    scan(b"nested/" + marker + b".txt", from_id)
    scan(b"nested/" + marker + b".txt", to_id)
    assert len(findings) == 2
    assert findings[0].locator != findings[1].locator
    assert findings[0].detector_class == findings[1].detector_class
    assert len(clean) == 1  # Positive text is verified at each occurrence.

    scan(b"another/.env", from_id)
    scan(b"another/.env", to_id)
    assert [item.detector_class for item in findings[-2:]] == ["filename-env", "filename-env"]
    assert len(clean) == 1

    class Review:
        def __init__(self):
            self.paths = []
            self.unsupported = set()

        def metadata(self, path, kind, pattern_finder):
            self.paths.append((path, kind, pattern_finder))

    review = Review()
    scan(b"known/clean.txt", to_id, review)
    assert review.paths == [("known/clean.txt", "tree-path", detector)]
    assert calls.count("known/clean.txt") == 2  # Lexical cache cannot suppress review.

    saved = tuple(findings)
    findings[:] = [saved[0]] * scanner["_MAX_FINDINGS"]
    scan(b"nested/" + marker + b".txt", to_id)
    assert len(clean) == 1  # A truncated display is not proof of a clean path.
    findings[:] = []
    scan(b"nested/" + marker + b".txt", to_id)
    assert len(findings) == 1 and findings[0].locator == saved[1].locator


def test_buffered_classifier_reuses_a_drained_git_reader_and_exact_path_order(tmp_path, monkeypatch):
    import subprocess
    import sys

    if sys.platform != "win32":
        pytest.skip("production Windows buffered Git reader")

    monkeypatch.chdir(tmp_path)
    subprocess.run(["git", "init", "-q", "--object-format=sha256"], check=True)
    a, b = (
        subprocess.check_output(["git", "hash-object", "-w", "--stdin"], input=raw).decode().strip()
        for raw in (b"a data\n", b"b data\n")
    )
    scanner = runpy.run_path(str(SCANNER))
    path_pairs = [(f"item-{index:03d}".encode(), a) for index in range(65)]
    path_pairs += [(b"item-065", b), (b"item-066", b), (b"item-067", a)]

    async def verify():
        reader = scanner["_AsyncGitObjectReader"](buffered=True)
        assert await reader.start() is None
        history = scanner["_HistoryProcesses"](reader, lambda: pytest.fail("reader must not restart"))
        plans = []
        plan = reader.plan_acquisition

        def observe(items):
            targets = tuple(items)
            plans.append(targets)
            plan(targets)

        monkeypatch.setattr(reader, "plan_acquisition", observe)
        try:
            reader.plan_acquisition(((a, "blob"), (b, "blob")))
            assert (await reader.read(a, "blob")).raw == b"a data\n"
            with pytest.raises(ValueError, match="buffered acquisition"):
                reader.finish_acquisition()  # Must not drop the pending second reply.
            assert (await reader.read(b, "blob")).raw == b"b data\n"
            observed = []
            previous = None
            for path, blob in scanner["_buffered_blob_paths"](iter(path_pairs), history):
                if blob != previous:
                    r = await history.read(blob, "blob")
                    assert r.returned_oid == blob
                    assert r.raw == (b"a data\n" if blob == a else b"b data\n")
                    previous = blob
                observed.append((path, blob))
            assert observed == path_pairs
            assert plans == [((a, "blob"), (b, "blob")), ((a, "blob"),),
                             ((b, "blob"), (a, "blob"))]
            assert (await reader.read(b, "blob")).raw == b"b data\n"
        finally:
            assert await scanner["_finalize_reader"](reader) is None
            # Verify the exact child independently of the pipe settlement record.
            assert await asyncio.wait_for(reader.process.wait(), 3) is not None

    asyncio.run(verify())


def test_decoded_text_rows_keep_splitlines_coordinates(monkeypatch):
    rows = runpy.run_path(str(SCANNER))["_text_lines"]
    single_endings = "\n\r\v\f\x1c\x1d\x1e\x85\u2028\u2029"
    endings = ("\r\n", *single_endings)
    label = "\ufeff\u00e9e\u0301\u6c49\U0001f642 \t"

    def whole_string_rows(text):
        offset = 0
        expected = []
        for number, piece in enumerate(text.splitlines(keepends=True), 1):
            width = 2 if piece.endswith("\r\n") else int(piece[-1] in single_endings)
            expected.append((number, offset, piece[:-width] if width else piece))
            offset += len(piece)
        return expected

    ordinary = ("", "\n", "\r\n", "\n\n", "\nalpha\n", "alpha\n\n",
                "\r\r\n" + label, label, label + "\t", label + "\r\nword",
                label + "\r\n\nword\r")
    for text in ordinary:
        assert list(rows(text)) == whole_string_rows(text)

    for frame_chars in (1, 2, 7, 16):
        monkeypatch.setitem(rows.__globals__, "_TEXT_LINE_FRAME_CHARS", frame_chars)
        long_row = "x" * (3 * frame_chars + 1) + label
        for text in (*ordinary, long_row, long_row + "\r\nshort", long_row + "\u2028"):
            assert list(rows(text)) == whole_string_rows(text)
        for ending in endings:
            for prefix_chars in (frame_chars - 1, frame_chars, frame_chars + 1):
                text = "x" * prefix_chars + ending + label + ending + ending + "tail"
                assert list(rows(text)) == whole_string_rows(text)
