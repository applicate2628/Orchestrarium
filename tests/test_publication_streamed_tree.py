"""Focused tests of verified, bounded Git tree frames at the owned pipe."""
from __future__ import annotations

import asyncio
import hashlib
import importlib.util
from pathlib import Path
import sys

import pytest


def _scanner():
    location = Path(__file__).resolve().parents[1] / "scripts/universal-hooks/scripts/check-publication-safety.py"
    spec = importlib.util.spec_from_file_location("_streamed_tree_acceptance", location)
    assert spec is not None and spec.loader is not None
    owner = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = owner
    spec.loader.exec_module(owner)
    return owner


@pytest.mark.parametrize("format_name, chunk_size", [("sha1", 1), ("sha256", 7), ("sha256", 62)])
def test_wide_tree_keeps_reverse_order_and_rejects_incomplete_receipt(tmp_path, monkeypatch, format_name, chunk_size):
    owner = _scanner()
    object_format = owner._SUPPORTED_OBJECT_FORMATS[format_name]
    width = object_format.raw_length
    # Bytewise names, embedded zero octets in the object ID, and all modes
    # that the existing parser treats as blobs, trees, or gitlinks.
    fields = [
        (b"100644", b"plain", b"\0" * width),
        (b"100755", b"run-\xc3\xa9", bytes(range(width))),
        (b"120000", b"link", b"\x8a" * width),
        (b"40000", b"old", b"\xab" * width),
        (b"040000", b"other", b"\xbc" * width),
        (b"160000", b"submodule", b"\xcd" * width),
    ]
    body = b"".join(mode + b" " + path + b"\0" + oid for mode, path, oid in fields)
    expected = tuple((mode.decode(), path, oid.hex()) for mode, path, oid in reversed(fields))
    root = hashlib.new(format_name, b"tree " + str(len(body)).encode() + b"\0" + body).hexdigest()
    header = root.encode() + b" tree " + str(len(body)).encode() + b"\n"
    # A real isolated child writes either a whole frame or an actual short
    # pipe stream. The content and test program are known synthetic data.
    goal = tmp_path / "frame.test"
    emitter = tmp_path / "mock-cat-file.py"
    emitter.write_text(
        "import sys\nfrom pathlib import Path\nsys.stdin.buffer.readline()\n"
        "sys.stdout.buffer.write(Path(sys.argv[1]).read_bytes())\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(owner, "_MAX_COMMIT_TREE_BYTES", 32)
    # Split only parser inputs, not the supervised pipe's header buffer.
    native_feed = owner._TreeFrameStage.feed
    fed_rows = []
    def split_feed(self, chunk):
        try:
            for offset in range(0, len(chunk), chunk_size):
                why = native_feed(self, chunk[offset:offset + chunk_size])
                if why is not None:
                    return why
            return None
        finally:
            fed_rows.append(self.count)
    monkeypatch.setattr(owner._TreeFrameStage, "feed", split_feed)
    argv=(sys.executable, "-B", "-I", str(emitter), str(goal))

    async def read_cases():
        # A small parse can end before any complete transport chunk arrives.
        # In this one case the child sends >64 KiB then exits, so the real
        # short-read path must also roll back entries already in SQLite.
        short = body
        if format_name == "sha256" and chunk_size == 62:
            short = b"".join(
                b"100644 item-%05d\0" % i + bytes(range(width)) for i in range(1600)
            )
            assert len(short[:-width]) > 65536
        cut = (root.encode() + b" tree " + str(len(short)).encode() + b"\n" + short[:-width])
        for trial, payload, wanted_type in (
            ("complete-untyped", header + body + b"\n", None),
            ("short-retained", cut, "tree"),
            ("wrong-hash", header + body[:-1] + b"\x00\n", "tree"),
            ("wrong-external-delimiter", header + body + b"!", "tree"),
        ):
            fed_rows.clear()
            goal.write_bytes(payload)
            deadline = asyncio.get_running_loop().time()+10
            with owner._open_history_index(deadline) as index:
                reader = owner._AsyncGitObjectReader(argv=argv)
                async with owner._HistoryProcesses(reader, owner._AsyncGitObjectReader) as process:
                    assert await reader.start() is None
                    try:
                        result = await process.read(root, wanted_type, scan_deadline=deadline,
                            blob_index_format=object_format, tree_index=index)
                        if trial == "complete-untyped":
                            assert isinstance(result, owner._VerifiedTreeInventory)
                            assert result.returned_oid == root and result.size == len(body)
                            assert tuple((x.mode,x.name,x.oid) for x in reversed(result)) == expected
                            again = index.streamed_tree(root)
                            assert again is not None
                            assert tuple((x.mode,x.name,x.oid) for x in reversed(again)) == expected
                        else:
                            assert isinstance(result, owner.Refusal)
                            assert result.reason == {"short-retained":"short-read",
                                "wrong-hash":"object-content-identity",
                                "wrong-external-delimiter":"record-delimiter"}[trial]
                            assert index.streamed_tree(root) is None
                            assert index.db.execute("SELECT count(*) FROM verified_tree_entry").fetchone() == (0,)
                            assert reader._poisoned
                            if trial == "short-retained" and short is not body:
                                assert fed_rows and max(fed_rows) > 0
                    finally:
                        assert await owner._finalize_reader(reader) is None
                        assert reader.reap_certificate.complete

    asyncio.run(read_cases())