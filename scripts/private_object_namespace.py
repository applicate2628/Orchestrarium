"""Held private filesystem namespace and Windows object authority."""
from __future__ import annotations

from contextlib import contextmanager
import os
import stat
from pathlib import Path


def _close_windows_handle(handle: int, label: str) -> None:
    import ctypes
    from ctypes import wintypes
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
    kernel32.CloseHandle.restype = wintypes.BOOL
    if not kernel32.CloseHandle(wintypes.HANDLE(handle)):
        raise OSError(0, label, None, ctypes.get_last_error())


def _windows_file_information(handle: int):
    import ctypes
    from ctypes import wintypes

    class BY_HANDLE_FILE_INFORMATION(ctypes.Structure):
        _fields_ = [
            ("dwFileAttributes", wintypes.DWORD),
            ("ftCreationTime", wintypes.FILETIME),
            ("ftLastAccessTime", wintypes.FILETIME),
            ("ftLastWriteTime", wintypes.FILETIME),
            ("dwVolumeSerialNumber", wintypes.DWORD),
            ("nFileSizeHigh", wintypes.DWORD),
            ("nFileSizeLow", wintypes.DWORD),
            ("nNumberOfLinks", wintypes.DWORD),
            ("nFileIndexHigh", wintypes.DWORD),
            ("nFileIndexLow", wintypes.DWORD),
        ]

    info = BY_HANDLE_FILE_INFORMATION()
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.GetFileInformationByHandle.argtypes = [
        wintypes.HANDLE,
        ctypes.POINTER(BY_HANDLE_FILE_INFORMATION),
    ]
    kernel32.GetFileInformationByHandle.restype = wintypes.BOOL
    if not kernel32.GetFileInformationByHandle(wintypes.HANDLE(handle), ctypes.byref(info)):
        raise OSError(ctypes.get_last_error(), "GetFileInformationByHandle")
    return info


def _metadata_is_reparse(metadata: os.stat_result) -> bool:
    attributes = getattr(metadata, "st_file_attributes", 0)
    reparse_flag = getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0)
    return bool(reparse_flag and attributes & reparse_flag)


def reject_link(path: Path) -> None:
    metadata = path.lstat()
    if (
        stat.S_ISLNK(metadata.st_mode)
        or _metadata_is_reparse(metadata)
        or (hasattr(os.path, "isjunction") and os.path.isjunction(path))
    ):
        raise ValueError(f"'{path}' is a symlink/junction/reparse point; refusing to follow")


def validate_no_reparse_components(path: Path) -> None:
    if not path.is_absolute():
        raise ValueError(f"capture root '{path}' must be absolute")
    absolute = Path(os.path.abspath(path))
    current = Path(absolute.anchor)
    for part in absolute.parts[1:]:
        current /= part
        if os.path.lexists(current):
            reject_link(current)


class _NativeMetadataNameAbsent(FileNotFoundError):
    """Only the status of the requested immediate native name."""


def _record_metadata_cleanup(primary: BaseException | None, release: BaseException, resource: str) -> bool:
    """Keep primary exception identity; a provisional absence cannot hide failed cleanup."""
    prefer_release = primary is None or isinstance(primary, _NativeMetadataNameAbsent)
    selected = release if prefer_release else primary
    storage = BaseException.__dict__["__dict__"].__get__(selected, BaseException)
    evidence = dict.get(storage, "_orche_peer_metadata_cleanup", ())
    if type(evidence) is not tuple:
        evidence = ()
    descriptor = OSError.__dict__.get("winerror")
    number = descriptor.__get__(release, OSError) if descriptor and isinstance(release, OSError) else None
    code = number if type(number) is int and 1 <= number <= 0xFFFFFFFF else None
    storage["_orche_peer_metadata_cleanup"] = evidence + ((resource, code),)
    # Notes from another owner are optional display only. Do not touch an
    # existing non-list notes slot or let it replace an original failure.
    if "__notes__" not in storage or type(dict.get(storage, "__notes__")) is list:
        BaseException.add_note(selected, "native metadata cleanup incomplete: " + resource)
    return prefer_release


def _metadata_status_error(operation: str, status: int) -> OSError:
    number = status & 0xFFFFFFFF
    error = OSError(f"{operation} status=0x{number:08x}")
    error._orche_peer_metadata_ntstatus = number
    return error


class WindowsPrivateObjectOwnerV1:
    """One Windows owner for protected current-user-only files and directories."""

    @staticmethod
    def current_user_security_descriptor():
        import ctypes
        from ctypes import wintypes

        TOKEN_QUERY = 0x0008
        TOKEN_USER_CLASS = 1

        class SID_AND_ATTRIBUTES(ctypes.Structure):
            _fields_ = [("Sid", ctypes.c_void_p), ("Attributes", wintypes.DWORD)]

        class TOKEN_USER(ctypes.Structure):
            _fields_ = [("User", SID_AND_ATTRIBUTES)]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
        kernel32.GetCurrentProcess.argtypes = []
        kernel32.GetCurrentProcess.restype = wintypes.HANDLE
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        advapi32.OpenProcessToken.argtypes = [
            wintypes.HANDLE,
            wintypes.DWORD,
            ctypes.POINTER(wintypes.HANDLE),
        ]
        advapi32.GetTokenInformation.argtypes = [
            wintypes.HANDLE,
            wintypes.DWORD,
            ctypes.c_void_p,
            wintypes.DWORD,
            ctypes.POINTER(wintypes.DWORD),
        ]
        advapi32.ConvertSidToStringSidW.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(wintypes.LPWSTR),
        ]
        advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW.argtypes = [
            wintypes.LPCWSTR,
            wintypes.DWORD,
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.POINTER(wintypes.DWORD),
        ]
        for function in (
            advapi32.OpenProcessToken,
            advapi32.GetTokenInformation,
            advapi32.ConvertSidToStringSidW,
            advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW,
        ):
            function.restype = wintypes.BOOL
        token = wintypes.HANDLE()
        if not advapi32.OpenProcessToken(
            kernel32.GetCurrentProcess(), TOKEN_QUERY, ctypes.byref(token)
        ):
            raise OSError(ctypes.get_last_error(), "OpenProcessToken")
        sid_text = wintypes.LPWSTR()
        try:
            size = wintypes.DWORD()
            advapi32.GetTokenInformation(
                token, TOKEN_USER_CLASS, None, 0, ctypes.byref(size)
            )
            if not size.value:
                raise OSError(ctypes.get_last_error(), "GetTokenInformation(size)")
            buffer = ctypes.create_string_buffer(size.value)
            if not advapi32.GetTokenInformation(
                token, TOKEN_USER_CLASS, buffer, size, ctypes.byref(size)
            ):
                raise OSError(ctypes.get_last_error(), "GetTokenInformation")
            token_user = ctypes.cast(buffer, ctypes.POINTER(TOKEN_USER)).contents
            if not advapi32.ConvertSidToStringSidW(
                token_user.User.Sid, ctypes.byref(sid_text)
            ):
                raise OSError(ctypes.get_last_error(), "ConvertSidToStringSidW")
            sid = sid_text.value
        finally:
            if sid_text:
                kernel32.LocalFree(sid_text)
            kernel32.CloseHandle(token)
        descriptor = ctypes.c_void_p()
        sddl = f"D:P(A;;FA;;;{sid})"
        if not advapi32.ConvertStringSecurityDescriptorToSecurityDescriptorW(
            sddl, 1, ctypes.byref(descriptor), None
        ):
            raise OSError(
                ctypes.get_last_error(),
                "ConvertStringSecurityDescriptorToSecurityDescriptorW",
            )
        try:
            rendered = wintypes.LPWSTR()
            try:
                render = advapi32.ConvertSecurityDescriptorToStringSecurityDescriptorW
                render.argtypes = [
                    ctypes.c_void_p,
                    wintypes.DWORD,
                    wintypes.DWORD,
                    ctypes.POINTER(wintypes.LPWSTR),
                    ctypes.POINTER(wintypes.DWORD),
                ]
                render.restype = wintypes.BOOL
                # Match actual readback, including Windows' well-known SID aliases.
                if not render(descriptor, 1, 0x00000004, ctypes.byref(rendered), None):
                    raise OSError(
                        ctypes.get_last_error(),
                        "ConvertSecurityDescriptorToStringSecurityDescriptorW",
                    )
                expected_sddl = rendered.value
                if not expected_sddl:
                    raise OSError("empty private object DACL")
                return descriptor, expected_sddl
            finally:
                if rendered:
                    kernel32.LocalFree(rendered)
        except BaseException:
            # Until successful return, the producer still owns the descriptor.
            kernel32.LocalFree(descriptor)
            raise

    @staticmethod
    def verify_handle_dacl(handle: int, expected_sddl: str) -> None:
        import ctypes
        from ctypes import wintypes

        DACL_SECURITY_INFORMATION = 0x00000004
        SE_FILE_OBJECT = 1
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
        kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        advapi32.GetSecurityInfo.argtypes = [
            wintypes.HANDLE,
            wintypes.DWORD,
            wintypes.DWORD,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_void_p),
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_void_p),
        ]
        advapi32.GetSecurityInfo.restype = wintypes.DWORD
        advapi32.ConvertSecurityDescriptorToStringSecurityDescriptorW.argtypes = [
            ctypes.c_void_p,
            wintypes.DWORD,
            wintypes.DWORD,
            ctypes.POINTER(wintypes.LPWSTR),
            ctypes.POINTER(wintypes.DWORD),
        ]
        advapi32.ConvertSecurityDescriptorToStringSecurityDescriptorW.restype = wintypes.BOOL
        descriptor = ctypes.c_void_p()
        dacl = ctypes.c_void_p()
        status = advapi32.GetSecurityInfo(
            wintypes.HANDLE(handle),
            SE_FILE_OBJECT,
            DACL_SECURITY_INFORMATION,
            None,
            None,
            ctypes.byref(dacl),
            None,
            ctypes.byref(descriptor),
        )
        if status != 0:
            raise OSError(status, "GetSecurityInfo")
        rendered = wintypes.LPWSTR()
        try:
            if not advapi32.ConvertSecurityDescriptorToStringSecurityDescriptorW(
                descriptor,
                1,
                DACL_SECURITY_INFORMATION,
                ctypes.byref(rendered),
                None,
            ):
                raise OSError(
                    ctypes.get_last_error(),
                    "ConvertSecurityDescriptorToStringSecurityDescriptorW",
                )
            if rendered.value != expected_sddl:
                raise OSError("private object DACL mismatch")
        finally:
            if rendered:
                kernel32.LocalFree(rendered)
            if descriptor:
                kernel32.LocalFree(descriptor)

    @classmethod
    def _open_verified_handle(
        cls,
        path: Path,
        *,
        directory: bool,
        share_delete: bool = True,
        write_dac: bool = False,
    ) -> int:
        import ctypes
        from ctypes import wintypes

        READ_CONTROL = 0x00020000
        WRITE_DAC = 0x00040000
        FILE_READ_ATTRIBUTES = 0x0080
        FILE_SHARE_READ = 0x00000001
        FILE_SHARE_WRITE = 0x00000002
        FILE_SHARE_DELETE = 0x00000004
        OPEN_EXISTING = 3
        FILE_FLAG_OPEN_REPARSE_POINT = 0x00200000
        FILE_FLAG_BACKUP_SEMANTICS = 0x02000000
        INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CreateFileW.argtypes = [
            wintypes.LPCWSTR,
            wintypes.DWORD,
            wintypes.DWORD,
            ctypes.c_void_p,
            wintypes.DWORD,
            wintypes.DWORD,
            wintypes.HANDLE,
        ]
        kernel32.CreateFileW.restype = wintypes.HANDLE
        flags = FILE_FLAG_OPEN_REPARSE_POINT | (
            FILE_FLAG_BACKUP_SEMANTICS if directory else 0
        )
        handle = kernel32.CreateFileW(
            str(path),
            READ_CONTROL
            | FILE_READ_ATTRIBUTES
            | 0x0001
            | (WRITE_DAC if write_dac else 0),
            FILE_SHARE_READ
            | FILE_SHARE_WRITE
            | (FILE_SHARE_DELETE if share_delete else 0),
            None,
            OPEN_EXISTING,
            flags,
            None,
        )
        if handle == INVALID_HANDLE_VALUE:
            raise OSError(ctypes.get_last_error(), "CreateFileW(private-object)")
        return int(handle)

    @classmethod
    def protect_handle_and_verify(cls, handle: int) -> None:
        import ctypes
        from ctypes import wintypes

        DACL_SECURITY_INFORMATION = 0x00000004
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        ntdll = ctypes.WinDLL("ntdll")
        kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        descriptor, expected_sddl = cls.current_user_security_descriptor()
        ntdll.NtSetSecurityObject.argtypes = [
            wintypes.HANDLE,
            wintypes.ULONG,
            ctypes.c_void_p,
        ]
        ntdll.NtSetSecurityObject.restype = ctypes.c_long
        try:
            status = ntdll.NtSetSecurityObject(
                wintypes.HANDLE(handle),
                DACL_SECURITY_INFORMATION,
                descriptor,
            )
            if status < 0:
                raise OSError(
                    f"NtSetSecurityObject status=0x{status & 0xFFFFFFFF:08x}"
                )
            cls.verify_handle_dacl(handle, expected_sddl)
        finally:
            if descriptor:
                kernel32.LocalFree(descriptor)

    @classmethod
    def protect_and_verify(cls, path: Path, *, directory: bool) -> None:
        import ctypes
        from ctypes import wintypes

        validate_no_reparse_components(path)
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.CloseHandle.restype = wintypes.BOOL
        handle = cls._open_verified_handle(
            path, directory=directory, write_dac=True
        )
        try:
            cls.protect_handle_and_verify(handle)
        finally:
            kernel32.CloseHandle(wintypes.HANDLE(handle))

    @classmethod
    def verify_existing(cls, path: Path, *, directory: bool) -> None:
        import ctypes
        from ctypes import wintypes

        validate_no_reparse_components(path)
        metadata = path.lstat()
        if (
            stat.S_ISLNK(metadata.st_mode)
            or _metadata_is_reparse(metadata)
            or (directory and not stat.S_ISDIR(metadata.st_mode))
            or (not directory and not stat.S_ISREG(metadata.st_mode))
        ):
            raise OSError("private object type")
        descriptor, expected_sddl = cls.current_user_security_descriptor()
        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel32.LocalFree.argtypes = [ctypes.c_void_p]
        try:
            handle = cls._open_verified_handle(path, directory=directory)
            primary = None
            try:
                cls.verify_handle_dacl(handle, expected_sddl)
            except BaseException as failure:
                primary = failure
                raise
            finally:
                if not kernel32.CloseHandle(wintypes.HANDLE(handle)):
                    release = OSError(ctypes.get_last_error(), "CloseHandle(private-object-verification)")
                    if primary is None:
                        raise release
                    primary.add_note(str(release))
        finally:
            if descriptor:
                kernel32.LocalFree(descriptor)

    @classmethod
    def ensure_directory(cls, path: Path) -> None:
        if path.exists():
            cls.verify_existing(path, directory=True)
            return
        path.parent.mkdir(parents=True, exist_ok=True)
        path.mkdir()
        try:
            cls.protect_and_verify(path, directory=True)
        except BaseException:
            try:
                path.rmdir()
            except OSError:
                pass
            raise

    @staticmethod
    def reject_named_streams(path: Path) -> None:
        import ctypes
        from ctypes import wintypes

        FindStreamInfoStandard = 0
        ERROR_HANDLE_EOF = 38
        INVALID_HANDLE_VALUE = ctypes.c_void_p(-1).value

        class WIN32_FIND_STREAM_DATA(ctypes.Structure):
            _fields_ = [
                ("StreamSize", ctypes.c_longlong),
                ("cStreamName", wintypes.WCHAR * 296),
            ]

        kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel32.FindFirstStreamW.argtypes = [
            wintypes.LPCWSTR,
            wintypes.DWORD,
            ctypes.POINTER(WIN32_FIND_STREAM_DATA),
            wintypes.DWORD,
        ]
        kernel32.FindFirstStreamW.restype = wintypes.HANDLE
        kernel32.FindNextStreamW.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(WIN32_FIND_STREAM_DATA),
        ]
        kernel32.FindNextStreamW.restype = wintypes.BOOL
        kernel32.FindClose.argtypes = [wintypes.HANDLE]
        data = WIN32_FIND_STREAM_DATA()
        handle = kernel32.FindFirstStreamW(
            str(path), FindStreamInfoStandard, ctypes.byref(data), 0
        )
        if handle == INVALID_HANDLE_VALUE:
            error = ctypes.get_last_error()
            if error == ERROR_HANDLE_EOF:
                return
            raise OSError(error, "FindFirstStreamW")
        try:
            while True:
                if data.cStreamName != "::$DATA":
                    raise OSError("named stream present")
                if not kernel32.FindNextStreamW(handle, ctypes.byref(data)):
                    error = ctypes.get_last_error()
                    if error != ERROR_HANDLE_EOF:
                        raise OSError(error, "FindNextStreamW")
                    break
        finally:
            kernel32.FindClose(handle)

    @classmethod
    def open_metadata_relative(cls, parent: int, name: str) -> int:
        """Open one existing child entry for attributes, without traversing or recalling it.

        The caller supplies an already held and admitted directory handle and
        owns the returned handle. Only native NAME_NOT_FOUND is translated to
        the missing-name result; other observation failures remain errors.
        """
        return cls.open_relative(
            parent, name, directory=False, create=False,
            missing_is_absent=True, _metadata_only=True,
        )

    @classmethod
    def hold_metadata_relative(cls, parent: int, name: str):
        """Hold the immediate metadata entry; yield None only for a missing name."""
        if not isinstance(parent, int) or parent <= 0:
            raise ValueError("metadata observation requires a held directory")
        return cls._hold_metadata(parent, name)

    @classmethod
    def hold_metadata_absolute(cls, path: Path):
        """Hold an already admitted absolute anchor without following its final entry."""
        return cls._hold_metadata(None, str(path))

    @classmethod
    @contextmanager
    def _hold_metadata(cls, parent: int | None, name: str):
        from ctypes import wintypes

        # Establish ownership of the native output slot before the call. Do
        # not wait for the returned Python integer to register cleanup.
        slot = wintypes.HANDLE()
        primary = None
        try:
            try:
                child = cls.open_relative(
                    parent, name, directory=False, create=False,
                    missing_is_absent=True, _metadata_only=True, _metadata_slot=slot,
                    _metadata_absolute=parent is None,
                )
            except _NativeMetadataNameAbsent:
                if slot.value is not None:
                    raise
                child = None
            yield child
        except BaseException as failure:
            primary = failure
            raise
        finally:
            handle = slot.value
            if handle is not None:
                slot.value = None
                try:
                    _close_windows_handle(handle, "metadata observation close failed")
                except BaseException as release:
                    if _record_metadata_cleanup(primary, release, "file-handle"):
                        raise

    @staticmethod
    def open_relative(
        parent: int, name: str, *, directory: bool, create: bool,
        security_descriptor: int | None = None,
        read_control: bool = False, collision_path: Path | None = None,
        missing_is_absent: bool = False,
        read_only: bool = False,
        _metadata_only: bool = False,
        _metadata_slot=None,
        _metadata_absolute: bool = False,
    ) -> int:
        """Root-relative native operation; read-only is for existing objects only."""
        if _metadata_slot is not None and (not _metadata_only or _metadata_slot.value is not None):
            raise ValueError("native output slot requires an unowned metadata-only observation")
        if _metadata_absolute and (
            not _metadata_only or _metadata_slot is None or parent is not None
            or not isinstance(name, str) or "\0" in name or not Path(name).is_absolute()
        ):
            raise ValueError("absolute metadata observation requires an admitted absolute path and owned slot")
        if _metadata_only:
            if not _metadata_absolute and (not isinstance(parent, int) or parent <= 0):
                raise ValueError("metadata observation requires a held directory")
            if not _metadata_absolute and (
                not isinstance(name, str)
                or name in {"", ".", ".."}
                or any(char in name for char in ("/", "\\", ":", "\0"))
            ):
                raise ValueError("metadata observation requires one immediate child name")
            if create or read_control or security_descriptor is not None or collision_path is not None:
                raise ValueError("metadata-only observation cannot request creation or security access")
        if read_only and create:
            raise ValueError("read-only relative open cannot create objects")
        name_bytes = 0 if _metadata_absolute else len(name.encode('utf-16-le'))
        # UNICODE_STRING carries lengths in 16-bit fields, including buffer space for NUL.
        if name_bytes + 2 > 0xFFFF:
            raise ValueError('name does not fit the native Unicode representation')
        import ctypes
        from ctypes import wintypes
        GENERIC_READ = 0x80000000
        GENERIC_WRITE = 0x40000000
        FILE_READ_ATTRIBUTES = 0x0080
        FILE_LIST_DIRECTORY = 0x0001
        SYNCHRONIZE = 0x00100000
        FILE_SHARE_READ = 0x00000001
        FILE_SHARE_WRITE = 0x00000002
        FILE_ATTRIBUTE_NORMAL = 0x00000080
        OBJ_CASE_INSENSITIVE = 0x00000040
        FILE_OPEN = 1
        FILE_CREATE = 2
        FILE_DIRECTORY_FILE = 0x00000001
        FILE_WRITE_THROUGH = 0x00000002
        FILE_SYNCHRONOUS_IO_NONALERT = 0x00000020
        FILE_NON_DIRECTORY_FILE = 0x00000040
        FILE_OPEN_REPARSE_POINT = 0x00200000
        FILE_OPEN_NO_RECALL = 0x00400000
        STATUS_OBJECT_NAME_COLLISION = ctypes.c_long(0xC0000035).value

        class UNICODE_STRING(ctypes.Structure):
            _fields_ = [
                ("Length", wintypes.USHORT),
                ("MaximumLength", wintypes.USHORT),
                ("Buffer", wintypes.LPWSTR),
            ]
        class OBJECT_ATTRIBUTES(ctypes.Structure):
            _fields_ = [
                ("Length", wintypes.ULONG),
                ("RootDirectory", wintypes.HANDLE),
                ("ObjectName", ctypes.POINTER(UNICODE_STRING)),
                ("Attributes", wintypes.ULONG),
                ("SecurityDescriptor", ctypes.c_void_p),
                ("SecurityQualityOfService", ctypes.c_void_p),
            ]
        class IO_STATUS_BLOCK(ctypes.Structure):
            _fields_ = [
                ("Status", ctypes.c_longlong),
                ("Information", ctypes.c_size_t),
            ]

        ntdll = ctypes.WinDLL("ntdll")
        ntdll.NtCreateFile.argtypes = [
            ctypes.POINTER(wintypes.HANDLE),
            wintypes.DWORD,
            ctypes.POINTER(OBJECT_ATTRIBUTES),
            ctypes.POINTER(IO_STATUS_BLOCK),
            ctypes.c_void_p,
            wintypes.ULONG,
            wintypes.ULONG,
            wintypes.ULONG,
            wintypes.ULONG,
            ctypes.c_void_p,
            wintypes.ULONG,
        ]
        ntdll.NtCreateFile.restype = ctypes.c_long

        converted_name = UNICODE_STRING()
        free_name = None
        primary = None
        try:
            if _metadata_absolute:
                convert = ntdll.RtlDosPathNameToNtPathName_U_WithStatus
                convert.argtypes = (wintypes.LPCWSTR, ctypes.POINTER(UNICODE_STRING),
                                    ctypes.c_void_p, ctypes.c_void_p)
                convert.restype = ctypes.c_long
                free_name = ntdll.RtlFreeUnicodeString
                free_name.argtypes = (ctypes.POINTER(UNICODE_STRING),)
                free_name.restype = None
                mapped = convert(name, ctypes.byref(converted_name), None, None)
                if mapped < 0:
                    raise _metadata_status_error("DOS path conversion", mapped)
                object_name = converted_name
            else:
                buffer = ctypes.create_unicode_buffer(name, name_bytes // 2 + 1)
                object_name = UNICODE_STRING(
                    name_bytes, name_bytes + 2, ctypes.cast(buffer, wintypes.LPWSTR),
                )
            attributes = OBJECT_ATTRIBUTES(
                ctypes.sizeof(OBJECT_ATTRIBUTES),
                wintypes.HANDLE(parent),
                ctypes.pointer(object_name),
                OBJ_CASE_INSENSITIVE,
                security_descriptor,
                None,
            )
            io_status = IO_STATUS_BLOCK()
            opened = wintypes.HANDLE() if _metadata_slot is None else _metadata_slot
            options = FILE_OPEN_REPARSE_POINT | FILE_SYNCHRONOUS_IO_NONALERT | (
                FILE_DIRECTORY_FILE if directory else FILE_NON_DIRECTORY_FILE | (0 if read_only else FILE_WRITE_THROUGH)
            )
            desired = (
                FILE_READ_ATTRIBUTES | SYNCHRONIZE | (FILE_LIST_DIRECTORY if read_only else 0)
                if directory
                else GENERIC_READ | SYNCHRONIZE | (0 if read_only else GENERIC_WRITE)
            )
            if read_control:
                desired |= 0x00020000
            share = FILE_SHARE_READ | FILE_SHARE_WRITE if directory else 0
            if _metadata_only:
                # Synchronize is required for the synchronous open; no data,
                # enumeration, security descriptor or write access is requested.
                options = FILE_OPEN_REPARSE_POINT | FILE_OPEN_NO_RECALL | FILE_SYNCHRONOUS_IO_NONALERT
                desired = FILE_READ_ATTRIBUTES | SYNCHRONIZE
                share = FILE_SHARE_READ | FILE_SHARE_WRITE
            status = ntdll.NtCreateFile(
                ctypes.byref(opened),
                desired,
                ctypes.byref(attributes),
                ctypes.byref(io_status),
                None,
                FILE_ATTRIBUTE_NORMAL,
                share,
                FILE_CREATE if create else FILE_OPEN,
                options,
                None,
                0,
            )
            if status < 0:
                if status == STATUS_OBJECT_NAME_COLLISION:
                    raise FileExistsError(183, "NtCreateFile(receipt)", str(collision_path) if collision_path is not None else None)
                code = status & 0xFFFFFFFF
                if missing_is_absent and (code == 0xC0000034 or (_metadata_absolute and code == 0xC000003A)):
                    error_type = _NativeMetadataNameAbsent if _metadata_only else FileNotFoundError
                    raise error_type(2, f"NtCreateFile status=0x{code:08x}")
                if _metadata_only:
                    raise _metadata_status_error("NtCreateFile", status)
                raise OSError(f"NtCreateFile status=0x{code:08x}")
            return int(opened.value)
        except BaseException as failure:
            primary = failure
            raise
        finally:
            # The converter owns this buffer, not the file slot. A failure
            # before it is released must not replace a classified open failure.
            if free_name is not None and ctypes.c_void_p.from_buffer(
                converted_name, UNICODE_STRING.Buffer.offset
            ).value:
                try:
                    free_name(ctypes.byref(converted_name))
                except BaseException as release:
                    if _record_metadata_cleanup(primary, release, "name-buffer"):
                        raise


class _CaptureNamespaceBinding:
    """Capture-owned namespace applicability and retained native bindings."""

    def __init__(self) -> None:
        self.root: Path | None = None
        self.entries: list[tuple[Path, int, object]] = []
        self.resources: list[int] = []
        self._uncertain_closes: set[tuple[bool, int]] = set()
        self._closed_resources: set[tuple[bool, int]] = set()
        self._close_issues: tuple[str, ...] = ()

    @staticmethod
    def _posix_authority(metadata: list[os.stat_result], *, final: bool) -> None:
        effective = os.geteuid()
        protected = False
        sticky_parent = False
        for current in metadata:
            mode = stat.S_IMODE(current.st_mode)
            if not stat.S_ISDIR(current.st_mode) or _metadata_is_reparse(current):
                raise OSError("capture namespace type unavailable")
            if not protected:
                if sticky_parent:
                    if current.st_uid != effective or mode & 0o022:
                        raise OSError("capture sticky transition is not owner-controlled")
                    sticky_parent = False
                elif current.st_uid not in {0, effective}:
                    raise OSError("capture namespace owner unavailable")
                elif mode & 0o022:
                    if current.st_uid == 0 and mode & stat.S_ISVTX:
                        sticky_parent = True
                    else:
                        raise OSError("capture namespace is exposed and writable")
                if current.st_uid == effective and not mode & 0o033:
                    protected = True
        if final and (
            not metadata or sticky_parent or metadata[-1].st_uid != effective
            or stat.S_IMODE(metadata[-1].st_mode) & 0o022
        ):
            raise OSError("capture root must be owner-controlled")

    @staticmethod
    def _windows_identity(handle: int) -> tuple[int, int, int]:
        info = _windows_file_information(handle)
        if not info.dwFileAttributes & 0x10 or info.dwFileAttributes & 0x400:
            raise OSError("capture namespace native type unavailable")
        return (info.dwVolumeSerialNumber, info.nFileIndexHigh, info.nFileIndexLow)

    @staticmethod
    def _close_windows(handle: int) -> None:
        _close_windows_handle(handle, "capture binding close failed")

    def _close_resource(self, resource: int, *, native: bool) -> None:
        key = (native, resource)
        if key in self._closed_resources:
            return
        if key in self._uncertain_closes:
            raise OSError("capture resource close effect unknown")
        self._uncertain_closes.add(key)
        if native:
            self._close_windows(resource)
        else:
            os.close(resource)
        self._closed_resources.add(key)
        self._uncertain_closes.discard(key)

    def _forget_closed_resource(self, resource: int, *, native: bool) -> None:
        # Consumers detach the observed-closed reference before acknowledgement.
        self._closed_resources.discard((native, resource))

    def close(self) -> tuple[str, ...]:
        issues: list[str] = []
        interruption: BaseException | None = None
        for resource in reversed(tuple(self.resources)):
            native = os.name == "nt"
            if (native, resource) in self._uncertain_closes:
                issues.append("capture-binding-close-effect-unknown")
                continue
            closed = False
            try:
                self._close_resource(resource, native=native)
                closed = True
                self.resources.remove(resource)
                self._forget_closed_resource(resource, native=native)
            except BaseException as failure:
                if closed or (native, resource) in self._closed_resources:
                    issues.append("capture-binding-close-bookkeeping-failed")
                else:
                    issues.extend(("capture-binding-close-failed", "capture-binding-close-effect-unknown"))
                if not isinstance(failure, Exception) and interruption is None:
                    interruption = failure
        if self._uncertain_closes:
            issues.append("capture-binding-close-effect-unknown")
        if self._closed_resources:
            issues.append("capture-binding-close-bookkeeping-failed")
        if not self.resources and not self._uncertain_closes and not self._closed_resources:
            self.entries.clear()
        self._close_issues = tuple(issues)
        if interruption is not None:
            raise interruption
        return self._close_issues

    def acquire(self, root: Path) -> None:
        if self.resources or self.root is not None:
            raise ValueError("capture namespace already acquired")
        self.root = root
        validate_no_reparse_components(root)
        if os.name == "nt":
            self._acquire_windows(root)
        else:
            self._acquire_posix(root)
        self.validate()

    def _acquire_posix(self, root: Path) -> None:
        required = (os.open, os.stat, os.mkdir, os.rmdir, os.unlink)
        if (
            any(operation not in os.supports_dir_fd for operation in required)
            or not hasattr(os, "O_NOFOLLOW") or not hasattr(os, "O_DIRECTORY")
        ):
            raise OSError("capture namespace descriptor capability unavailable")
        flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
        current = Path(root.anchor)
        anchor = os.open(current, flags)
        self.resources.append(anchor)
        self.entries.append((current, anchor, os.fstat(anchor)))
        self._posix_authority([entry[2] for entry in self.entries], final=False)
        for name in root.parts[1:]:
            parent = self.entries[-1][1]
            self.validate(final=False)
            try:
                opened = os.open(name, flags, dir_fd=parent)
            except FileNotFoundError:
                try:
                    os.mkdir(name, 0o700, dir_fd=parent)
                except FileExistsError:
                    pass  # A concurrent root ensure is verified by the same open.
                opened = os.open(name, flags, dir_fd=parent)
            self.resources.append(opened)
            current /= name
            self.entries.append((current, opened, os.fstat(opened)))
            self._posix_authority([entry[2] for entry in self.entries], final=False)

    def _acquire_windows(self, root: Path) -> None:
        import ctypes
        current = Path(root.anchor)
        opened = WindowsPrivateObjectOwnerV1._open_verified_handle(
            current, directory=True, share_delete=False
        )
        self.resources.append(opened)
        self.entries.append((current, opened, self._windows_identity(opened)))
        for name in root.parts[1:]:
            self.validate(final=False)
            parent = self.entries[-1][1]
            try:
                opened = WindowsPrivateObjectOwnerV1.open_relative(
                    parent, name, directory=True, create=False, missing_is_absent=True
                )
            except FileNotFoundError:
                descriptor, expected_sddl = WindowsPrivateObjectOwnerV1.current_user_security_descriptor()
                kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
                kernel32.LocalFree.argtypes = [ctypes.c_void_p]
                try:
                    try:
                        opened = WindowsPrivateObjectOwnerV1.open_relative(
                            parent, name, directory=True, create=True,
                            security_descriptor=descriptor, read_control=True,
                        )
                    except FileExistsError:
                        opened = WindowsPrivateObjectOwnerV1.open_relative(
                            parent, name, directory=True, create=False
                        )
                    else:
                        self.resources.append(opened)
                        WindowsPrivateObjectOwnerV1.verify_handle_dacl(opened, expected_sddl)
                        opened = None
                finally:
                    kernel32.LocalFree(descriptor)
                if opened is None:
                    opened = self.resources[-1]
                else:
                    self.resources.append(opened)
            else:
                self.resources.append(opened)
            current /= name
            self.entries.append((current, opened, self._windows_identity(opened)))

    @property
    def root_resource(self) -> int:
        if not self.entries or self.root is None or self.entries[-1][0] != self.root:
            raise OSError("capture root binding unavailable")
        return self.entries[-1][1]

    def validate(self, *, final: bool = True) -> None:
        if self._uncertain_closes or self._closed_resources:
            raise OSError("capture namespace close incomplete")
        if not self.entries:
            raise OSError("capture namespace binding unavailable")
        metadata: list[os.stat_result] = []
        for index, (path, resource, identity) in enumerate(self.entries):
            if os.name == "nt":
                current = WindowsPrivateObjectOwnerV1._open_verified_handle(
                    path, directory=True, share_delete=False
                )
                self.resources.append(current)
                primary: BaseException | None = None
                try:
                    if self._windows_identity(current) != identity or self._windows_identity(resource) != identity:
                        raise OSError("capture root identity changed")
                except BaseException as failure:
                    primary = failure
                    raise
                finally:
                    try:
                        self._close_resource(current, native=True)
                        self.resources.remove(current)
                        self._forget_closed_resource(current, native=True)
                    except BaseException:
                        if primary is None:
                            raise
                        primary.add_note("capture binding close incomplete")
            else:
                held = os.fstat(resource)
                current = (
                    os.stat(path.name, dir_fd=self.entries[index - 1][1], follow_symlinks=False)
                    if index else os.stat(path, follow_symlinks=False)
                )
                if (
                    (current.st_dev, current.st_ino) != (identity.st_dev, identity.st_ino)
                    or (held.st_dev, held.st_ino) != (identity.st_dev, identity.st_ino)
                ):
                    raise OSError("capture root identity changed")
                metadata.append(current)
        if os.name != "nt":
            self._posix_authority(metadata, final=final)


def publication_blob_stage_owner(root: Path | None = None):
    """Stage files remain anonymous or delete-on-close in this private namespace."""
    return publication_private_namespace(
        Path.home() / ".orche" / "publication-stage" if root is None else root
    )


@contextmanager
def publication_private_namespace(root: Path):
    """Hold and revalidate a dedicated, current-user-only local namespace."""
    root = Path(root)
    binding = _CaptureNamespaceBinding()

    def validate_private() -> None:
        binding.validate()
        if os.name == "nt":
            WindowsPrivateObjectOwnerV1.verify_existing(root, directory=True)
        else:
            leaf = os.fstat(binding.root_resource)
            if leaf.st_uid != os.geteuid() or stat.S_IMODE(leaf.st_mode) & 0o077:
                raise OSError("publication stage must be private to the current user")

    primary = None
    try:
        binding.acquire(root)
        validate_private()
        yield root
        validate_private()
    except BaseException as failure:
        primary = failure
        raise
    finally:
        try:
            issues = binding.close()
        except BaseException:
            if primary is None:
                raise
            primary.add_note("publication stage namespace close incomplete")
        else:
            if issues:
                if primary is None:
                    raise OSError("publication stage namespace close incomplete")
                primary.add_note("publication stage namespace close incomplete")
