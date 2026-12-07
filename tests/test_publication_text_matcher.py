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
