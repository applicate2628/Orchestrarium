"""Journal a selected install commit in its transaction's existing private custody.

The caller owns admission, a qualified bundle member, receipt leases and the
complete selected binding. No discovery, history replay, release or recovery
decision is made here. A normal transaction retires these temporary witnesses.
"""
from __future__ import annotations

from contextlib import ExitStack
import ctypes
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import uuid


_MAGIC = b"ORCHEHS\x02"
_BEGIN = bytes(9)
_COMMIT = b"\x03" + bytes(8)
_BINDING = "selected-binding.json"
_EVENTS = "selected-events.bin"


class JournalError(RuntimeError):
    """Only bounded status names escape the selected recorder."""


def _fail(code):
    raise JournalError("E_SELECTED_JOURNAL_" + code)


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _load(path, digest, node_type):
    # Hold the verified ordinary image against content changes and replacement
    # across LoadLibrary. The package's publisher/namespace is the launcher's
    # existing authority, not established by this consistency check.
    with node_type(path, purpose="readonly") as image:
        if (not image.ordinary_single_link()
                or image.basic().attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
                or image.digest() != digest):
            _fail("MODULE_DRIFT")
        lib = ctypes.CDLL(str(path), winmode=0x00000800)  # dependencies: System32 only
    binding_t = ctypes.c_uint8 * 32
    u64, u32 = ctypes.c_uint64, ctypes.c_uint32
    try:
        start, append, close = lib.orche_journal_begin_v1, lib.orche_journal_append_v1, lib.orche_journal_close_v1
    except AttributeError:
        raise JournalError("E_SELECTED_JOURNAL_ABI") from None
    start.argtypes = (ctypes.c_size_t, ctypes.POINTER(binding_t), ctypes.POINTER(u64))
    append.argtypes, close.argtypes = (u64, u32, u64), (u64,)
    for fn in (start, append, close):
        fn.restype = u32
    return start, append, close


def make_factory(qualified_dll_path, qualified_sha256):
    """Make a lazy capability, not a CLI or a request to locate a DLL."""
    path = Path(qualified_dll_path)
    if (os.name != "nt" or not path.is_absolute()
            or not isinstance(qualified_sha256, str)
            or re.fullmatch("[0-9a-f]{64}", qualified_sha256) is None):
        _fail("QUALIFICATION")
    def factory(transaction, binding_record):
        return _Recorder(transaction, binding_record, path, qualified_sha256)
    return factory


class _Recorder:
    def __init__(self, transaction, binding_record, path, digest):
        self.tx, self.path, self.digest = transaction, path, digest
        self._operation_id = uuid.uuid4().hex
        self.manifest = (json.dumps({
            "schema": "orche.selected-commit-journal.v1", "operation": self.operation_id,
            "nativeSha256": digest, "selection": binding_record,
        }, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode("utf-8")
        self.binding_sha256 = _sha(self.manifest)
        self.commit_sha256 = None
        self.stack = ExitStack()
        self.state, self.token = "new", ctypes.c_uint64()
        self.fd, self.event_origin, self.raw_handle = None, None, None
        self.native = None
        self.saw_begin = False

    @property
    def operation_id(self):
        return self._operation_id

    def __enter__(self):
        if self.state != "new":
            _fail("LIFECYCLE")
        self.state = "ready"
        return self

    def _record(self, path, node):
        # _advance composes only this newly acquired file in the existing
        # backup-root image. Never adopt an object by rescanning the directory.
        self.tx._advance(path, {path: node})

    def _create(self, parent, name):
        import msvcrt
        from private_object_namespace import WindowsPrivateObjectOwnerV1, _close_windows_handle
        # NtCreateFile FILE_CREATE, relative to the held transaction directory;
        # no pathname reopen. Files inherit its private DACL; share=0 excludes
        # conflicting readers, writers and replacement until this owner closes.
        raw = WindowsPrivateObjectOwnerV1.open_relative(
            parent.live_handle, name, directory=False, create=True)
        try:
            fd = msvcrt.open_osfhandle(raw, os.O_RDWR | os.O_BINARY)
        except BaseException:
            _close_windows_handle(raw, "selected journal file close")
            raise
        self.stack.callback(os.close, fd)
        path = self.root / name
        node = self.tx._capture_node(path, descriptor=fd, kind="file", data=_sha(b""))
        self._record(path, node)
        return path, fd, node

    def begin(self):
        if self.state != "ready":
            _fail("LIFECYCLE")
        self.state = "starting"
        tx = self.tx
        self.root = root = tx._temporary
        if not tx.enabled or root is None or tx.committed or tx._durable_commit_pending:
            _fail("TRANSACTION")
        parent = tx._bind_scalar_parent(root, tx._backup_root_state[root], self.stack)
        self.native = _load(self.path, self.digest, type(parent))
        manifest, mfd, _ = self._create(parent, _BINDING)
        tx._write_owned_file(manifest, mfd, (self.manifest,), self._record, self.binding_sha256)
        if tx._descriptor_bytes(mfd, path=manifest) != self.manifest:
            _fail("BINDING_DRIFT")
        self.events, self.fd, self.event_origin = self._create(parent, _EVENTS)
        import msvcrt
        self.raw_handle = msvcrt.get_osfhandle(self.fd)
        binding = (ctypes.c_uint8 * 32).from_buffer_copy(bytes.fromhex(self.binding_sha256))
        # An exception at the call boundary is not proof of a refusal. Explicit
        # clean refusal or acknowledgement settles this *pre-effect* flag.
        tx._selected_journal_begin_uncertain = True
        status = self.native[0](self.raw_handle, ctypes.byref(binding), ctypes.byref(self.token))
        if status == 1 and not self.token.value and os.fstat(self.fd).st_size == 0:
            tx._selected_journal_begin_uncertain = False
            _fail("BEGIN_REFUSED")
        if status != 0 or not self.token.value:
            _fail("BEGIN_UNRESOLVED")
        self.saw_begin = True
        tx._selected_journal_begin_uncertain = False
        try:
            if os.fstat(self.fd).st_size != len(self.header):
                _fail("BEGIN_READBACK_UNRESOLVED")
            self._record(self.events, tx._capture_node(self.events, descriptor=self.fd,
                kind="file", data=_sha(self.header)))
        except BaseException:
            tx._selected_journal_cleanup_uncertain = True
            raise
        self.state = "begun"

    @property
    def header(self):
        return _MAGIC + bytes.fromhex(self.binding_sha256) + _BEGIN

    def _close_native(self):
        if self.token.value:
            token, self.token = self.token, ctypes.c_uint64()
            # Remove ownership before the call: an uncertain close is never
            # sent twice. Do not touch the native shared cursor before close.
            self.state = "closing"
            if self.native[2](token) != 0:
                _fail("CLOSE_UNRESOLVED")
            self.state = "closed"

    def _observe_events(self):
        if self.fd is None:
            return None
        raw = self.tx._descriptor_bytes(self.fd, path=self.events)
        node = self.tx._capture_node(self.events, descriptor=self.fd, kind="file", data=_sha(raw))
        if not self.tx._same_origin(node, self.event_origin.python_identity, self.event_origin.native_proof):
            _fail("EVENT_IDENTITY")
        self._record(self.events, node)
        return raw

    def commit(self):
        if self.state != "begun" or not self.tx._durable_commit_pending:
            _fail("LIFECYCLE")
        self.state = "committing"
        if self.native[1](self.token, 3, 0) != 0:
            _fail("COMMIT_UNRESOLVED")
        self._close_native()
        raw = self._observe_events()
        if raw != self.header + _COMMIT:
            _fail("READBACK_UNRESOLVED")
        # A failed release is still inside commit_durable, so it cannot retire
        # beforeimages based on a close whose outcome is unknown.
        self.fd = None  # ExitStack now has sole ownership of physical closure.
        self.stack.close()
        self.commit_sha256 = _sha(raw)
        self.state = "verified"

    def __exit__(self, exc_type, primary, tb):
        if self.state == "done":
            return False
        cleanup = None
        try:
            self._close_native()
            if self.state == "closing":
                _fail("CLOSE_UNRESOLVED")
            if self.state != "verified":
                actual = self._observe_events()
                if (self.saw_begin and not self.tx._durable_commit_pending
                        and actual != self.header):
                    _fail("BEGIN_READBACK_UNRESOLVED")
        except BaseException as failure:
            cleanup = failure
            if not self.tx.committed and not self.tx._durable_commit_pending:
                self.tx._selected_journal_cleanup_uncertain = True
        try:
            self.stack.close()
        except BaseException as failure:
            if cleanup is None:
                cleanup = failure
            if not self.tx.committed and not self.tx._durable_commit_pending:
                self.tx._selected_journal_cleanup_uncertain = True
        self.state = "done"
        if cleanup is not None:
            if primary is None:
                raise JournalError("E_SELECTED_JOURNAL_CLEANUP_UNRESOLVED") from None
            BaseException.add_note(primary, "selected journal cleanup was not confirmed")
        return False
