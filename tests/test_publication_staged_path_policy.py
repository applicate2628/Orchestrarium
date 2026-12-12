"""Staged scanner policy must retain whole-subject and original-byte semantics."""
from __future__ import annotations

import asyncio
from contextlib import contextmanager
import hashlib
from io import BytesIO
import itertools
import random
import types
import unittest
from unittest import mock

from test_publication_native_effects import load_scanner

SOURCE = "scripts/universal-hooks/scripts/check-publication-safety.py"
patch = base = load_scanner()

class _BoundedView(BytesIO):
    def __init__(self, raw, width):
        super().__init__(raw)
        self.width = width

    def read(self, count):
        assert 0 <= count <= patch._READ_CHUNK_BYTES
        return super().read(min(self.width, count))


class Stage:
    object_type = "blob"

    def __init__(self, raw, width, fmt="sha1"):
        self.data = raw
        self.size = len(raw)
        self.binary = b"\0" in raw
        self.content_sha256 = hashlib.sha256(raw).digest()
        self.returned_oid = hashlib.new(fmt, f"blob {self.size}\0".encode() + raw).hexdigest()
        self.width = width
        self.borrowed = 0

    @contextmanager
    def open_view(self):
        self.borrowed += 1
        try:
            with _BoundedView(self.data, self.width) as handle:
                yield handle
        finally:
            self.borrowed -= 1

def as_stage(data, width):
    return patch._StagedHistoryBlob(Stage(data, width), float("inf"))

FIND = "Public witness"
def occurrences(line):
    start = 0
    spans = []
    while (match := line.find(FIND, start)) >= 0:
        start = match + len(FIND)
        spans.append((match, start))
    return tuple(spans)

def finder(line):
    return tuple(line[start:stop] for start, stop in occurrences(line))

finder._review_occurrences = occurrences
finder._review_source_sha256 = "a"*64


def finding_rows(rows):
    return tuple(tuple(row.__dict__.items()) for row in rows)

def candidate_rows(result):
    return ([result["complete"], result.get("pathsRepresented")],
            result["candidates"], finding_rows(result["unresolved"]),
            getattr(result["refusal"], "failure_id", None))

class TestStagedPathPolicy(unittest.TestCase):
    def test_text_original_oracle_all_partition_pairs(self):
        samples = [b"", b"\n", b"\r", b"\n\n", b"\r\n\r", b"a\r\nb",
                   "a\r\n\nö\n𝄞\x85π\u2028z\u2029\r".encode("utf-8"),
                   b"\xf0\x80xx\r\n\xff\xc0\xcc", b"\n\xe2\x82", b"a\0b\r\n", b"\xff"]
        for body in samples:
            for errors in ("strict", "replace"):
                try:
                    decoded = body.decode("utf-8", errors)
                    expected = [(n, off, len(decoded[:off].encode("utf-8")) if errors == "strict" else None, line)
                                for n, off, line in base._text_lines(decoded)]
                except UnicodeError:
                    expected = None
                for left, right in itertools.combinations_with_replacement(range(len(body)+1), 2):
                    self.assert_rows(body, errors, body[:left], body[left:right], body[right:], expected)

    def assert_rows(self, body, errors, a, b, c, expected):
        with self.subTest(body=body,errors=errors,splits=[len(a),len(a)+len(b)]):
            if expected is None:
                with self.assertRaises(UnicodeError):
                    list(patch._staged_text_records((a,b,c),errors))
            else:
                observed = list(patch._staged_text_records((a,b,c),errors))
                self.assertEqual(observed, expected)
                if errors == "strict":
                    for _, _, start, text in observed:
                        raw_line = text.encode()
                        self.assertEqual(body[start:start+len(raw_line)], raw_line)

    def test_complete_binary_runs_and_late_nul(self):
        rand = random.Random(20261205)
        seed = b"\x01".join((bytes(range(256)), b"\r\nPublic witness\r\n\twitness", b"last\r", b"\0"))
        for case in [seed] + [rand.randbytes(i) for i in range(64)]:
            for width in (1,2,7,13,64):
                with self.subTest(len=len(case),width=width):
                    chunks = (case[offset:offset+width] for offset in range(0,len(case),width))
                    self.assertEqual(list(patch._staged_binary_runs(chunks)), list(base._binary_runs(case)))
        async def verify():
            body = b"# Public witness\r\nbinary data at EOF\0"
            path = SOURCE
            staged = as_stage(body, 2)
            self.assertTrue(staged.stage.binary)
            self.assertFalse(base._content_hits(body.decode("utf-8"), path, finder, subject_kind="history-blob"))
            expected = base._binary_content_hits(body,path,finder)
            actual = patch._binary_content_hits(staged,path,finder)
            self.assertEqual(finding_rows(expected), finding_rows(actual))
            self.assertEqual([r.line for r in actual if r.detector_class == "machine-path"], [1])
            self.assertEqual(staged.stage.borrowed,0)
        asyncio.run(verify())

    def test_selected_text_policy_uses_whole_single_line(self):
        async def verify():
            body = ("# Public witness\r\n" + "ö"*5000 + " Public witness\u2028" + "last line\r\n").encode()
            for path in (SOURCE,"normal.py"):
                small = base._content_hits(body.decode(), path, finder, subject_kind="history-blob")
                stage = as_stage(body, 31)
                actual = patch._blob_content_hits(stage, path, finder, subject_kind="history-blob")
                self.assertEqual(finding_rows(small), finding_rows(actual))
                self.assertGreater(len(actual),0)
                self.assertEqual(stage.stage.borrowed,0)
        asyncio.run(verify())

    def test_exact_review_candidate_and_context_offsets(self):
        policy = patch._load_review_policy_module()
        async def verify():
            data = ("ör̀ude📖\r\nΦ Public witness\r\n\u2028Public witness\n").encode()
            for raw in (data, data+b"\xf0\x9f"):
                for width in (1,3,7,31):
                    with self.subTest(width=width,invalid=raw!=data):
                        subject = as_stage(raw, width)
                        expected = base.analyze_review_candidates(raw, b"text.txt", subject_kind="history-blob",
                                    policy_module=policy, find_machine_paths=finder, machine_path_lines=frozenset({2,4}))
                        actual = patch._analyze_blob_review(subject,b"text.txt", subject_kind="history-blob",
                                    policy_module=policy, find_machine_paths=finder, machine_path_lines=frozenset({2,4}))
                        self.assertEqual(candidate_rows(expected),candidate_rows(actual))
                        if raw==data:
                            self.assertEqual(len(actual["candidates"]),2)
                            for row in actual["candidates"]:
                                region = row["candidate"]
                                self.assertEqual(raw[region["startByte"]:region["endByteExclusive"]], FIND.encode())
                            for start, end in ((0,len(raw)),(1,len(raw)-1),(7,11)):
                                self.assertEqual(base._byte_region(raw,start,end),patch._byte_region(subject,start,end))
                        else:
                            self.assertFalse(actual["candidates"])
                        self.assertEqual(subject.stage.borrowed,0)
        asyncio.run(verify())

    def test_value_review_offsets_with_multibyte_prefix(self):
        policy = patch._load_review_policy_module()
        async def verify():
            # Deliberately generated nonsecret lexical assignment fixture.
            data = (("π " + "token = '" + "aB9"*16 + "'\r\n")*2).encode()
            expected = base.analyze_review_candidates(data,b"ordinary.txt",subject_kind="history-blob",
                            policy_module=policy,find_machine_paths=finder)
            self.assertGreater(len(expected["candidates"]),0)
            for read_width in (1,7,64):
                with self.subTest(width=read_width):
                    subject=as_stage(data,read_width)
                    actual = patch._analyze_blob_review(subject,b"ordinary.txt",subject_kind="history-blob",
                                policy_module=policy,find_machine_paths=finder)
                    self.assertEqual(candidate_rows(expected),candidate_rows(actual))
                    self.assertEqual(subject.stage.borrowed,0)
        asyncio.run(verify())

    def test_source_read_refusal_is_not_clean_or_review_authority(self):
        async def verify():
            data=b"a\nPublic witness\n"
            source = as_stage(data,5)
            source.stage.size += 1
            with self.assertRaises(patch._HistoryProcessRefusal) as error:
                patch._blob_content_hits(source,"text.txt",finder,subject_kind="history-blob")
            self.assertEqual(error.exception.refusal.failure_id,"PS-MSG-COVERAGE")
            self.assertEqual(source.stage.borrowed,0)
            expired=patch._StagedHistoryBlob(Stage(data,3),asyncio.get_running_loop().time()-1)
            with self.assertRaises(TimeoutError):
                patch._blob_content_hits(expired,"text.txt",finder,subject_kind="history-blob")
            self.assertEqual(expired.stage.borrowed,0)
        asyncio.run(verify())

    def test_prior_policy_keeps_same_path_modes_and_multiplicity(self):
        async def verify():
            records = []
            async def suspend():
                records.append("suspend")
            async def count(_proof_git, oid, object_format, wanted, deadline):
                self.assertEqual(oid,"old-blob")
                self.assertEqual(object_format.name,"sha1")
                return {FIND:1}
            def exact_history(_proof_git, root, path, literal, mode):
                records.append((root,path,literal,mode))
                return ("old-blob",) if (path,mode)==(b"text.txt","100644") else ()
            processes=types.SimpleNamespace(suspend=suspend)
            for data,path,mode,expected in [
                (b"changed\r\nPublic witness\n",b"text.txt","100644",frozenset()),
                (b"changed\r\nPublic witness\nPublic witness\n",b"text.txt","100644",frozenset({2,3})),
                (b"changed\r\nPublic witness\n",b"other.txt","100644",frozenset({2})),
                (b"changed\r\nPublic witness\n",b"text.txt","100755",frozenset({2})),
                (b"changed\r\nPublic witness\n\xff",b"text.txt","100644",None),
                ("\u2028Public witness\n".encode(),b"text.txt","100644",None),
            ]:
                with self.subTest(data=data,path=path,mode=mode):
                    for m,src in ((base,data),(patch,as_stage(data,3))):
                        sel=types.SimpleNamespace(prior_receiver_roots=("prior-root",),object_format=m._SHA1_OBJECT_FORMAT)
                        with mock.patch.object(m,"_published_path_blob_history",exact_history), \
                             mock.patch.object(m,"_verified_published_blob_counts",count):
                            actual=await m._unpublished_machine_path_lines(sel,path,src,mode,finder,float("inf"),{},processes)
                        self.assertEqual(actual,expected)
            self.assertTrue(records)
        asyncio.run(verify())
