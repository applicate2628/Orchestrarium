"""Validate lexical matcher output before the Python policy consumes it."""

import json
from pathlib import Path
from typing import NamedTuple


PROTOCOL_HEADER = b"orche-match-spans-v1\n"


def decode_batch(frame, rows, rules):
    """Return ordered rule/match pairs, or reject the entire frame."""
    try:
        if not frame.endswith(b"\n") or b"\n" in frame[:-1]:
            raise ValueError
        result = json.loads(frame)
        if not isinstance(result, list) or len(result) != len(rows):
            raise ValueError

        return tuple(_decode_row(row, text, binary, rules)
                     for row, (text, binary) in zip(result, rows, strict=True))
    except (IndexError, RecursionError, TypeError, ValueError):
        # Neither content nor individual captures belong in diagnostics.
        raise ValueError("invalid matcher frame") from None


def _decode_row(row, text, binary, rules):
    if not isinstance(row, list):
        raise ValueError
    if not row:
        return ()

    data = text.encode("utf-8")
    offsets = {0}
    for entry in row:
        if not isinstance(entry, list) or len(entry) != 2:
            raise ValueError
        rule_id, spans = entry
        if type(rule_id) is not int or not 0 <= rule_id < len(rules):
            raise ValueError
        binary_rule, rule = rules[rule_id]
        if binary and not binary_rule:
            raise ValueError
        if not isinstance(spans, list) or len(spans) != 1 + rule.groups or spans[0] is None:
            raise ValueError
        for span in spans:
            if span is None:
                continue
            if not isinstance(span, list) or len(span) != 2:
                raise ValueError
            start, end = span
            if type(start) is not int or type(end) is not int or not 0 <= start <= end <= len(data):
                raise ValueError
            offsets.update(span)

    positions = {0: 0}
    previous = position = 0
    for offset in sorted(offsets):
        position += len(data[previous:offset].decode("utf-8"))
        positions[offset] = position
        previous = offset

    observations = []
    previous_key = (-1, -1)
    for rule_id, spans in row:
        coordinates = tuple((-1, -1) if span is None
                            else (positions[span[0]], positions[span[1]]) for span in spans)
        start, end = coordinates[0]
        key = (rule_id, start)
        if start == end or key <= previous_key:
            raise ValueError
        match = rules[rule_id][1].match(text, start)
        if match is None or match.regs != coordinates:
            raise ValueError
        previous_key = key
        observations.append((rule_id, match))
    return tuple(observations)

class FrameReader:
    """Read newline frames across the bounded owner pipe's transport chunks."""

    def __init__(self, stream):
        self._stream = stream
        self._next = b""

    async def read(self, deadline):
        import asyncio

        frame = bytearray()
        # No new admission quota: the existing scanner owns the deadline.
        async with asyncio.timeout_at(deadline):
            while True:
                chunk = self._next or await self._stream.read(64 * 1024)
                if not chunk:
                    raise ValueError("incomplete matcher frame")
                line, delimiter, self._next = chunk.partition(b"\n")
                frame.extend(line)
                if delimiter:
                    frame.extend(delimiter)
                    return bytes(frame)

    async def eof(self, deadline):
        import asyncio

        async with asyncio.timeout_at(deadline):
            return not self._next and not await self._stream.read(1)


def _pattern_source(pattern):
    import re

    flags = ((re.I, "i"), (re.M, "m"), (re.S, "s"), (re.X, "x"))
    if pattern.flags & ~(re.U | sum(flag for flag, _ in flags)):
        raise ValueError("unsupported matcher rule flags")
    selected = "".join(letter for flag, letter in flags if pattern.flags & flag)
    return (f"(?{selected})" if selected else "") + pattern.pattern


class MatcherExchange:
    """One sequential exchange over the scanner-owned child's pipes."""

    def __init__(self, reader, writer, rules):
        self._reader = FrameReader(reader)
        self._writer = writer
        self._rules = rules
        self._started = False

    async def _write(self, value, deadline):
        import asyncio

        async with asyncio.timeout_at(deadline):
            data = json.dumps(value, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            self._writer.write(data + b"\n")
            await self._writer.drain()

    async def match(self, rows, deadline):
        if not self._started:
            await self._write([{"regex": _pattern_source(pattern), "binary": binary}
                               for binary, pattern in self._rules], deadline)
            if await self._reader.read(deadline) != PROTOCOL_HEADER:
                raise ValueError("unexpected matcher protocol")
            self._started = True
        await self._write([{"text": text, "binary": binary} for text, binary in rows], deadline)
        return decode_batch(await self._reader.read(deadline), rows, self._rules)

    async def eof(self, deadline):
        return await self._reader.eof(deadline)

def _is_sha256(value):
    import re

    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _versioned_manifest_declares_matcher(data, schema):
    """Check the retained manifest envelope without opening unrelated assets."""
    combined = schema == 10
    has_matcher = not combined and "publicationMatcher" in data
    has_copy = schema == 6 or (schema == 7 and "retainedCopy" in data)
    has_journal = schema in (7, 10)
    fields = {"schemaVersion", "product", "release", "target", "python", "entry",
              "runtimeProfile", "runtimeEvidence", "runtimeEvidenceSha256"}
    if has_copy:
        fields.add("retainedCopy")
    if has_journal:
        fields.add("nativeJournal")
    if combined:
        fields.add("nativeOperations")
    if has_matcher:
        fields |= {"publicationMatcher", "publicationMatcherNoticesSha256"}
    if (set(data) != fields or data.get("target") != "windows-x64"
            or data["runtimeProfile"] != "cpython-stdlib-only"
            or data["runtimeEvidence"] != "runtime-evidence.json"
            or not _is_sha256(data["runtimeEvidenceSha256"])
            or type(data["release"]) is not str or not data["release"].strip()
            or (combined and data["release"] != "development")):
        raise ValueError("invalid retained matcher manifest")
    if has_copy:
        copy = data["retainedCopy"]
        if (not isinstance(copy, dict) or set(copy) != {"path", "sha256", "notices", "noticesSha256"}
                or copy["path"] != "native/orche-retained-copy.dll"
                or copy["notices"] != "native/RETAINED-COPY-NOTICES.txt"
                or not _is_sha256(copy["sha256"]) or not _is_sha256(copy["noticesSha256"])):
            raise ValueError("invalid retained copy declaration")
    if has_journal:
        journal = data["nativeJournal"]
        if (not isinstance(journal, dict) or set(journal) != {"abi", "buildRecordSha256"}
                or type(journal["abi"]) is not int or journal["abi"] != 1
                or not _is_sha256(journal["buildRecordSha256"])):
            raise ValueError("invalid native journal declaration")
    if has_matcher and not _is_sha256(data["publicationMatcherNoticesSha256"]):
        raise ValueError("invalid retained matcher declaration")
    return combined or has_matcher


class _CombinedMatcher(NamedTuple):
    executable: Path


def matcher_argv(binding: Path | _CombinedMatcher) -> tuple[str] | tuple[str, str]:
    """Only a decoded combined binding selects a dispatcher operation."""
    combined = type(binding) is _CombinedMatcher
    path = binding.executable if combined else binding
    if not isinstance(path, Path) or not path.is_absolute():
        raise ValueError("invalid retained matcher binding")
    return (str(path), "publication-match") if combined else (str(path),)


def _verify_combined_evidence(root, data, ordinary):
    """Check the selected operation; the launcher owns package and journal qualification."""
    import hashlib
    import os

    record = data["nativeOperations"]
    if (record["notices"] != "native/THIRD-PARTY-NOTICES.txt"
            or not _is_sha256(record["noticesSha256"]) or not _is_sha256(record["buildRecordSha256"])
            or os.path.lexists(root / "native/orche-publication-match.exe")):
        raise ValueError("invalid combined matcher declaration")
    evidence = root / data["runtimeEvidence"]
    ordinary(evidence, True)
    with evidence.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != data["runtimeEvidenceSha256"]:
            raise ValueError("retained matcher runtime evidence mismatch")
    build = root / "native/orche-native-build.json"
    ordinary(build, True)
    with build.open("rb") as stream:
        raw = stream.read(4097)
    if not 0 < len(raw) <= 4096 or hashlib.sha256(raw).hexdigest() != record["buildRecordSha256"]:
        raise ValueError("retained matcher build record mismatch")
    try:
        proof = json.loads(raw)
    except RecursionError as exc:
        raise ValueError("invalid retained matcher build record") from exc
    hashes = {"nativeSourceSha256", "cargoLockSha256", "matcherSourceSha256", "reminderSourceSha256",
              "reminderPayloadSha256", "executableSha256", "noticesSha256"}
    if (type(proof) is not dict or set(proof) != {"schemaVersion", "target", "feature", "profile", *hashes}
            or type(proof["schemaVersion"]) is not int or proof["schemaVersion"] != 1
            or proof["target"] != data["target"] or proof["profile"] != "release"
            or proof["feature"] != "native-dispatcher" or any(not _is_sha256(proof[key]) for key in hashes)
            or proof["executableSha256"] != record["sha256"] or proof["noticesSha256"] != record["noticesSha256"]
            or raw != (json.dumps(proof, sort_keys=True, separators=(",", ":")) + "\n").encode()):
        raise ValueError("invalid retained matcher build record")
    notices = root / record["notices"]
    ordinary(notices, True)
    with notices.open("rb") as stream:
        if (not stream.readline(4097).endswith(b"\n")
                or stream.readline(4097).rstrip(b"\r\n") != b"Artifact SHA-256: " + record["sha256"].encode("ascii")):
            raise ValueError("retained matcher notices name a different executable")
        stream.seek(0)
        if hashlib.file_digest(stream, "sha256").hexdigest() != record["noticesSha256"]:
            raise ValueError("retained matcher notices digest mismatch")


def retained_matcher(interpreter):
    """Resolve only the matcher declared beside the selected bundled Python."""
    import hashlib
    import os
    import stat

    if os.name != "nt":
        return None
    python = Path(interpreter)
    if (not python.is_absolute() or python.name.lower() != "python.exe"
            or python.parent.name.lower() != "python"):
        return None
    root = python.parent.parent
    manifest = root / "bundle.json"
    if not os.path.lexists(manifest) and not (root / "app/install.py").is_file():
        return None

    def ordinary(path, is_file):
        meta = path.lstat()
        if (getattr(meta, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
                or not (stat.S_ISREG if is_file else stat.S_ISDIR)(meta.st_mode)
                or (is_file and meta.st_nlink != 1)):
            raise ValueError("invalid retained matcher member")

    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("invalid retained matcher manifest")
            result[key] = value
        return result

    for directory in (root, *root.parents):
        ordinary(directory, False)
    ordinary(python.parent, False)
    ordinary(python, True)
    ordinary(manifest, True)
    with manifest.open("rb") as stream:
        raw = stream.read(16385)
    if len(raw) > 16384:
        raise ValueError("invalid retained matcher manifest")
    try:
        data = json.loads(raw, object_pairs_hook=unique)
    except RecursionError as exc:
        raise ValueError("invalid retained matcher manifest") from exc
    if (not isinstance(data, dict) or data.get("product") != "Orche"
            or data.get("python") != "python/python.exe" or data.get("entry") != "app/install.py"):
        raise ValueError("invalid retained matcher manifest")
    schema = data.get("schemaVersion")
    if type(schema) is int:
        if schema == 3 and "publicationMatcher" not in data:
            return None
        if schema in (6, 7, 10) and not _versioned_manifest_declares_matcher(data, schema):
            return None
    combined = schema == 10
    record = data.get("nativeOperations" if combined else "publicationMatcher")
    relative = "native/orche-native.exe" if combined else "native/orche-publication-match.exe"
    fields = {"path", "sha256"}
    if combined:
        fields.update(("notices", "noticesSha256", "buildRecordSha256"))
    if (type(schema) is not int or schema not in (4, 6, 7, 10) or data.get("target") != "windows-x64"
            or not isinstance(record, dict) or set(record) != fields
            or record["path"] != relative or not _is_sha256(record["sha256"])):
        raise ValueError("invalid retained matcher declaration")
    worker = root / relative
    ordinary(worker.parent, False)
    ordinary(worker, True)
    with worker.open("rb") as stream:
        if hashlib.file_digest(stream, "sha256").hexdigest() != record["sha256"]:
            raise ValueError("retained matcher digest mismatch")
    if combined:
        _verify_combined_evidence(root, data, ordinary)
        return _CombinedMatcher(worker)
    return worker
