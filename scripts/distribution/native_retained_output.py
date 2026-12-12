"""Private Windows retention scope, not an installer or general transfer API."""
from __future__ import annotations

from contextlib import ExitStack
import ctypes
from ctypes import wintypes
import hashlib
import json
import os
from pathlib import Path
import sys


def release_bytes_proof(seal: bytes) -> bytes:
    """Project the already verified detached payload to the held-file ABI."""
    members = json.loads(seal)["members"]
    digest = hashlib.sha256(b"ORCHE ordinary release bytes v1\0")
    digest.update(len(members).to_bytes(8, "little"))
    for name in sorted(members):
        member = members[name]
        encoded = name.encode("utf-8")
        digest.update(len(encoded).to_bytes(8, "little"))
        digest.update(encoded)
        if member == ["directory"]:
            digest.update(b"d")
        elif len(member) == 3 and member[0] == "file":
            digest.update(b"f")
            digest.update(bytes.fromhex(member[1]))
        else:
            raise ValueError("Private retained copy supports only complete ordinary Windows bundles")
    return digest.digest()


class _CoordinatesV1(ctypes.Structure):
    _fields_ = [
        ("preparation", ctypes.POINTER(ctypes.c_uint16)), ("preparation_len", ctypes.c_size_t),
        ("receiver", ctypes.POINTER(ctypes.c_uint16)), ("receiver_len", ctypes.c_size_t),
        ("preparation_parent", ctypes.c_uint64 * 3), ("receiver_parent", ctypes.c_uint64 * 3),
        ("release_bytes", ctypes.c_ubyte * 32),
    ]


def _wide(path: Path):
    raw = str(path).encode("utf-16-le", "strict")
    return (ctypes.c_uint16 * (len(raw) // 2)).from_buffer_copy(raw)


def _selected_module(stack, kernel, namespace, binary: Path, digest: str, loader):
    # Hold each actual directory and the image against rename/replacement.
    # The release directory must already be owner-controlled and authenticated
    # by its channel. This check does not make a same-user process a sandbox.
    for directory in reversed(binary.parents):
        handle = namespace.WindowsPrivateObjectOwnerV1._open_verified_handle(
            directory, directory=True, share_delete=False)
        stack.callback(kernel.CloseHandle, handle)
    open_file = kernel.CreateFileW
    open_file.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                          wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    open_file.restype = wintypes.HANDLE
    file = open_file(str(binary), 0x80000000, 1, None, 3, 0x00200000, None)
    if file == ctypes.c_void_p(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    stack.callback(kernel.CloseHandle, file)
    loader(binary, digest)
    lib = ctypes.CDLL(str(binary), winmode=0x900)  # DLL directory and System32 only.
    module_filename = kernel.GetModuleFileNameW
    module_filename.argtypes = [wintypes.HMODULE, wintypes.LPWSTR, wintypes.DWORD]
    module_filename.restype = wintypes.DWORD
    capacity = max(len(str(binary)) + 2, 256)
    while True:
        actual = ctypes.create_unicode_buffer(capacity)
        length = module_filename(lib._handle, actual, capacity)
        if not length:
            raise ctypes.WinError(ctypes.get_last_error())
        if length < capacity:
            break
        capacity *= 2
    if not os.path.samefile(binary, actual.value):
        raise ValueError("Loaded retained copy module is not the pinned release image")
    return lib


def _result(code: int, phase: str) -> None:
    if code:
        detail = {
            1: "bound owner, volume or release bytes did not qualify",
            2: "a private attempt or its receiver already exists or is otherwise occupied",
            3: "private target copy may exist; exact receipt not observed",
            4: "native outcome is indeterminate; keep both scopes",
        }.get(code, "unrecognized native status")
        raise ValueError(f"Private retention {phase} failed ({code}): {detail}")


def prepare(root, preparation, receiver, pin, *, seal, runtime, namespace,
            binary, binary_digest, verify_binary, build_owned_stage) -> None:
    if sys.platform != "win32":
        raise ValueError("Private retained copy requires Windows on the target")
    proof = release_bytes_proof(seal)
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel.CloseHandle.restype = wintypes.BOOL
    with ExitStack() as stack:
        p, r = map(_wide, (preparation.path, receiver.path))
        candidate = _CoordinatesV1(p, len(p), r, len(r),
                                   (ctypes.c_uint64 * 3)(*preparation.generation),
                                   (ctypes.c_uint64 * 3)(*receiver.generation),
                                   (ctypes.c_ubyte * 32).from_buffer_copy(proof))
        lib = _selected_module(stack, kernel, namespace, binary, binary_digest, verify_binary)
        begin = lib.orche_retained_release_begin_v1
        begin.argtypes = [ctypes.POINTER(_CoordinatesV1), ctypes.POINTER(ctypes.c_uint64)]
        begin.restype = ctypes.c_uint
        finish = lib.orche_retained_release_finish_v1
        close = lib.orche_retained_release_close_v1
        for operation in (finish, close):
            operation.argtypes = [ctypes.c_uint64]
            operation.restype = ctypes.c_uint
        issued = ctypes.c_uint64()
        _result(begin(ctypes.byref(candidate), ctypes.byref(issued)), "admission")
        if not issued.value:
            raise ValueError("No private retained copy attempt was issued")
        stage = preparation.path / "stage" / "bundle"
        primary = None
        try:
            build_owned_stage(stage)
            runtime.verify_payload_seal(stage, seal, pin)
            _result(finish(issued), "copy")
            runtime.verify_payload_seal(receiver.path / "bundle", seal, pin)
            runtime.verify_payload_seal(stage, seal, pin)
        except BaseException as error:
            primary = error
            raise
        finally:
            try:
                _result(close(issued), "close")
            except ValueError as error:
                if primary is None:
                    raise
                primary.add_note(str(error))
