"""Conservative owned-configuration renderers. No filesystem writes or host operations."""
from __future__ import annotations

import hashlib
import json
import re
import tomllib

MARKERS = {
    "copilot": ("<!-- BEGIN ORCHESTRARIUM COPILOT MANAGED -->", "<!-- END ORCHESTRARIUM COPILOT MANAGED -->"),
    "codex": ("<!-- BEGIN ORCHESTRARIUM CODEX PACK -->", "<!-- END ORCHESTRARIUM CODEX PACK -->"),
    "claude": ("<!-- BEGIN ORCHESTRARIUM CLAUDE MANAGED -->", "<!-- END ORCHESTRARIUM CLAUDE MANAGED -->"),
    "shared": ("<!-- BEGIN ORCHESTRARIUM SHARED MANAGED -->", "<!-- END ORCHESTRARIUM SHARED MANAGED -->"),
}


def owned_block(text: str, kind: str, document_context) -> tuple[int, int] | None:
    begin, end = MARKERS[kind]
    visible, _ = document_context(text)
    starts = list(re.finditer(r"(?m)^" + re.escape(begin) + r"\r?$", visible))
    stops = list(re.finditer(r"(?m)^" + re.escape(end) + r"\r?$", visible))
    if not starts and not stops:
        return None
    if len(starts) != 1 or len(stops) != 1 or starts[0].start() >= stops[0].start():
        raise ValueError("Ambiguous managed document block")
    return starts[0].start(), stops[0].start() + len(end)


def text_receipt_digest(text: str) -> str:
    """Hash the existing LF-decoded UTF-8 configuration-text contract."""
    canonical = text.replace("\r\n", "\n").replace("\r", "\n")
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def block_digest(text: str, kind: str, document_context) -> str | None:
    bounds = owned_block(text, kind, document_context)
    if bounds is None:
        return None
    return text_receipt_digest(text[bounds[0]:bounds[1]])


def reconcile_managed_document(before: str | None, after: str, kind: str,
                               recorded_digest: str | None, document_context
                               ) -> tuple[str, str | None, bool]:
    """Choose ordinary output and claim from one already validated render.

    Existing edited or unclaimed blocks do not acquire authority from matching
    incoming bytes. An absent file may still be created by the normal owner.
    """
    if before is not None:
        current_digest = block_digest(before, kind, document_context)
        if recorded_digest is not None and current_digest is None:
            raise ValueError("Missing recorded managed document block")
        if current_digest is not None and current_digest != recorded_digest:
            return before, recorded_digest, True
    return after, block_digest(after, kind, document_context), False


def remove_owned_block(text: str, kind: str, expected: str, document_context) -> str:
    bounds = owned_block(text, kind, document_context)
    if bounds is None:
        return text
    if block_digest(text, kind, document_context) != expected:
        raise ValueError("Modified managed document block preserved")
    start, stop = bounds
    # Keep every byte outside the owned markers, including user imports/comments.
    return text[:start] + text[stop:]


def merge_owned_block(text: str | None, kind: str, payload: str, document_context,
                      *, expected_digest: str | None = None) -> str:
    """Render an install/update without claiming user edits or marker examples.

    The existing receipt supplies the digest for updates. Publication and
    recording the resulting digest remain with the installation transaction.
    """
    begin, end = MARKERS[kind]
    if (text is not None and not isinstance(text, str)
            or not isinstance(payload, str) or not payload or not payload.endswith("\n")
            or "\0" in payload
            or any(marker.removesuffix(" -->") in payload
                   for pair in MARKERS.values() for marker in pair)):
        raise ValueError("Invalid managed document payload")
    current = "" if text is None else text
    bounds = owned_block(current, kind, document_context)
    visible, _ = document_context(current)
    count = 0 if bounds is None else 1
    if any(visible.count(marker.removesuffix(" -->")) != count for marker in (begin, end)):
        raise ValueError("Ambiguous managed document block")
    block = begin + "\n" + payload + end
    if bounds is None:
        if expected_digest is not None:
            raise ValueError("Missing recorded managed document block")
        start = 0
        result = block + "\n" + ("\n" + current if current else "")
    else:
        if expected_digest is None or block_digest(current, kind, document_context) != expected_digest:
            raise ValueError("Unowned or modified managed document block preserved")
        start, stop = bounds
        result = current[:start] + block + current[stop:]
    # Source fences must not swallow the closing marker or foreign user text.
    if owned_block(result, kind, document_context) != (start, start + len(block)):
        raise ValueError("Invalid managed document frame")
    return result


def validate_selected_document(text: str, kind: str, document_context, *,
                               document_digest: str, span: tuple[int, int]) -> tuple[int, int]:
    """Validate an explicitly selected interval against exact UTF-8 preimage bytes.

    Selection and storage authority belong to the caller. A matching digest or
    recognizable frame supplies neither consent nor permission to write.
    """
    if (type(text) is not str or type(kind) is not str or kind not in MARKERS
            or type(document_digest) is not str
            or type(span) is not tuple or len(span) != 2
            or any(type(index) is not int for index in span)):
        raise ValueError("Invalid selected document")
    start, end = span
    if (not 0 <= start < end <= len(text)
            or hashlib.sha256(text.encode("utf-8")).hexdigest() != document_digest):
        raise ValueError("Invalid selected document")
    # Parsing errors are final; malformed marked documents are never legacy.
    bounds = owned_block(text, kind, document_context)
    visible, code_spans = document_context(text)
    count = 0 if bounds is None else 1
    if any(visible.count(marker.removesuffix(" -->")) != count for marker in MARKERS[kind]):
        raise ValueError("Ambiguous managed document block")
    if bounds is not None:
        if bounds != span:
            raise ValueError("Selected span differs from managed document block")
        return bounds

    def line_boundary(index):
        return (index == 0 or index == len(text)
                or (text[index - 1] in "\r\n" and text[index - 1:index + 1] != "\r\n"))

    if (kind != "codex" or not line_boundary(start) or not line_boundary(end)
            or any(begin < boundary < finish
                   for begin, finish in code_spans for boundary in (start, end))
            or not re.match(r"# (?:Shared Governance|Codex Platform Rules)[ \t]*(?:\r\n|\r|\n|$)",
                            visible[start:end])):
        raise ValueError("Invalid selected legacy document")
    return start, end


def render_selected_document(existing: str, kind: str, payload: str, document_context, *,
                             document_digest: str, span: tuple[int, int]) -> str:
    """Replace only a caller-selected interval; perform no storage operation."""
    start, end = validate_selected_document(
        existing, kind, document_context, document_digest=document_digest, span=span)
    replacement = merge_owned_block(None, kind, payload, document_context)
    marked = owned_block(existing, kind, document_context) is not None
    # A marked interval excludes its trailing newline, which remains user text.
    inserted = replacement[:-1] if marked else replacement
    result = existing[:start] + inserted + existing[end:]
    if owned_block(result, kind, document_context) != (start, start + len(replacement) - 1):
        raise ValueError("Invalid selected managed document frame")
    return result


def remove_native_roles(payload: bytes, registrations: dict[str, dict[str, str]]) -> bytes:
    """Remove exact generated tables; preserve other TOML bytes verbatim."""
    text = payload.decode("utf-8")
    parsed = tomllib.loads(text)
    agents = parsed.get("agents", {})
    if type(agents) is not dict:
        raise ValueError("Invalid native role configuration")
    lines = text.splitlines(keepends=True)
    spans = []
    for name, expected in registrations.items():
        if not re.fullmatch(r"[a-z0-9_-]+", name):
            raise ValueError("Invalid native role name")
        if name not in agents:
            continue
        if agents[name] != expected or set(expected) != {"description", "config_file"}:
            raise ValueError("Modified native role preserved: " + name)
        indices = [i for i, line in enumerate(lines) if line.strip() == f"[agents.{name}]"]
        if len(indices) != 1:
            raise ValueError("Noncanonical native role table preserved: " + name)
        start = indices[0]
        stop = next((i for i in range(start + 1, len(lines)) if lines[i].lstrip().startswith("[")), len(lines))
        actual = tuple(line.strip() for line in lines[start:stop] if line.strip())
        expected_lines = (f"[agents.{name}]",
            "description = " + json.dumps(expected["description"], ensure_ascii=False),
            "config_file = " + json.dumps(expected["config_file"], ensure_ascii=False))
        if actual != expected_lines:
            raise ValueError("Customized native role table preserved: " + name)
        spans.append((start, stop))
    for start, stop in sorted(spans, reverse=True):
        del lines[start:stop]
    result = "".join(lines).encode("utf-8")
    after = tomllib.loads(result.decode("utf-8"))
    expected_data = dict(parsed)
    if "agents" in expected_data:
        expected_data["agents"] = {k: v for k, v in agents.items() if k not in registrations}
        if not expected_data["agents"]:
            expected_data.pop("agents")
    # An explicitly retained empty parent [agents] is harmless and still user-owned.
    if after.get("agents") == {} and "agents" not in expected_data:
        after.pop("agents")
    if after != expected_data:
        raise ValueError("Unrelated native configuration changed")
    return result


def remove_native_features(payload: bytes, owned: dict[str, bool]) -> bytes:
    """Remove only still-equal feature values introduced by this installation."""
    text = payload.decode("utf-8")
    parsed = tomllib.loads(text)
    features = parsed.get("features", {})
    if type(features) is not dict:
        raise ValueError("Invalid native feature configuration")
    selected = {key: value for key, value in owned.items()
                if type(features.get(key)) is bool and features[key] is value}
    if not selected:
        return payload
    lines = text.splitlines(keepends=True)
    headers = [i for i, line in enumerate(lines) if line.strip() == "[features]"]
    if len(headers) != 1:
        raise ValueError("Customized feature table preserved")
    start = headers[0]
    stop = next((i for i in range(start + 1, len(lines)) if lines[i].lstrip().startswith("[")), len(lines))
    indices = []
    for key, value in selected.items():
        expected = key + " = " + ("true" if value else "false")
        found = [i for i in range(start + 1, stop) if lines[i].strip() == expected]
        if len(found) != 1:
            raise ValueError("Customized feature assignment preserved: " + key)
        indices.extend(found)
    for index in sorted(indices, reverse=True):
        del lines[index]
    result = "".join(lines).encode("utf-8")
    expected_data = dict(parsed)
    expected_data["features"] = {key: value for key, value in features.items() if key not in selected}
    if tomllib.loads(result.decode("utf-8")) != expected_data:
        raise ValueError("Unrelated native features changed")
    return result


def json_projection(payload: bytes | None, prior: dict | None, desired: dict | None) -> bytes:
    """Merge/remove only receipt-bound named members and discovery entries."""
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("Duplicate JSON configuration member")
            result[key] = value
        return result
    data = {} if payload is None else json.loads(payload.decode("utf-8"), object_pairs_hook=unique)
    if type(data) is not dict:
        raise ValueError("JSON configuration must be an object")
    if prior:
        for key, value in prior["members"].items():
            if key in data and data[key] != value:
                raise ValueError("Modified owned JSON member preserved")
            data.pop(key, None)
        entries = data.get("entries", [])
        if type(entries) is not list:
            raise ValueError("Invalid discovery entries")
        for entry in prior["entries"]:
            if entries.count(entry) > 1:
                raise ValueError("Ambiguous owned discovery entry")
            if entry in entries:
                entries.remove(entry)
        if "entries" in data:
            data["entries"] = entries
    if desired:
        for key, value in desired["members"].items():
            if key in data:
                raise ValueError("Unowned named JSON member preserved")
            data[key] = value
        if desired["entries"]:
            entries = data.setdefault("entries", [])
            if type(entries) is not list:
                raise ValueError("Invalid discovery entries")
            for entry in desired["entries"]:
                if entry in entries:
                    raise ValueError("Unowned discovery entry preserved")
                entries.append(entry)
    return (json.dumps(data, ensure_ascii=True, indent=2) + "\n").encode("utf-8")
