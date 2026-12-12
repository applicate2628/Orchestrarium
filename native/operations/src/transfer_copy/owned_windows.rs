//! Owner-only creation of new directories under retained ordinary parents.
use super::*;
use std::os::windows::io::{FromRawHandle, OwnedHandle};
use std::ptr::{null, null_mut};

#[repr(C)]
struct TokenIdentity {
    sid: *mut Void,
    _attributes: u32,
}
#[repr(C)]
struct Acl {
    _revision: u8,
    _reserved: u8,
    _size: u16,
    count: u16,
    _reserved2: u16,
}
#[repr(C)]
struct AceHeader {
    kind: u8,
    flags: u8,
    length: u16,
}
#[repr(C)]
struct AllowAce {
    header: AceHeader,
    mask: u32,
    sid_start: u32,
}
#[repr(C)]
struct UnicodeName {
    length: u16,
    capacity: u16,
    buffer: *mut u16,
}
#[repr(C)]
struct ObjectAttributes {
    size: u32,
    root: *mut Void,
    name: *mut UnicodeName,
    flags: u32,
    descriptor: *mut Void,
    qos: *mut Void,
}

#[link(name = "kernel32")]
unsafe extern "system" {
    fn GetCurrentProcess() -> *mut Void;
    fn LocalFree(p: *mut Void) -> *mut Void;
}
#[link(name = "advapi32")]
unsafe extern "system" {
    fn OpenProcessToken(process: *mut Void, access: u32, token: *mut *mut Void) -> i32;
    fn GetTokenInformation(
        token: *mut Void,
        class: i32,
        info: *mut Void,
        len: u32,
        used: *mut u32,
    ) -> i32;
    fn ConvertSidToStringSidW(sid: *mut Void, result: *mut *mut u16) -> i32;
    fn ConvertStringSecurityDescriptorToSecurityDescriptorW(
        input: *const u16,
        revision: u32,
        result: *mut *mut Void,
        len: *mut u32,
    ) -> i32;
    fn GetSecurityInfo(
        file: *mut Void,
        kind: u32,
        flags: u32,
        owner: *mut *mut Void,
        group: *mut *mut Void,
        dacl: *mut *mut Acl,
        sacl: *mut *mut Acl,
        output: *mut *mut Void,
    ) -> u32;
    fn GetSecurityDescriptorControl(descriptor: *mut Void, control: *mut u16, rev: *mut u32)
    -> i32;
    fn GetAce(acl: *mut Acl, index: u32, out: *mut *mut Void) -> i32;
    fn EqualSid(a: *mut Void, b: *mut Void) -> i32;
}
#[link(name = "ntdll")]
unsafe extern "system" {
    fn NtCreateFile(
        handle: *mut *mut Void,
        access: u32,
        attributes: *mut ObjectAttributes,
        io: *mut IoStatusBlock,
        allocation: *const i64,
        file_attrs: u32,
        sharing: u32,
        disposition: u32,
        options: u32,
        extra: *const Void,
        len: u32,
    ) -> i32;
}

struct LocalAllocation(*mut Void);
impl Drop for LocalAllocation {
    fn drop(&mut self) {
        if !self.0.is_null() {
            // SAFETY: this pointer was returned by a Win32 API using LocalAlloc.
            unsafe {
                LocalFree(self.0);
            }
        }
    }
}

fn last_error_if_not_ok(ok: i32) -> io::Result<()> {
    if ok == 0 {
        Err(io::Error::last_os_error())
    } else {
        Ok(())
    }
}

pub(super) struct Authority {
    token_info: Vec<usize>,
    descriptor: LocalAllocation,
}
impl Authority {
    pub(super) fn current_user() -> io::Result<Self> {
        let mut token = null_mut();
        // SAFETY: the process pseudo-handle is not transferred; success initializes a new token handle.
        last_error_if_not_ok(unsafe { OpenProcessToken(GetCurrentProcess(), 8, &mut token) })?;
        let token = unsafe { OwnedHandle::from_raw_handle(token) };
        let mut size = 0;
        // SAFETY: TokenUser with no output buffer reports the exact required size.
        unsafe {
            GetTokenInformation(token.as_raw_handle(), 1, null_mut(), 0, &mut size);
        }
        if (size as usize) < std::mem::size_of::<TokenIdentity>() {
            return Err(io::Error::last_os_error());
        }
        let mut token_info = vec![0usize; (size as usize).div_ceil(std::mem::size_of::<usize>())];
        // SAFETY: the aligned writable buffer holds at least the requested size.
        last_error_if_not_ok(unsafe {
            GetTokenInformation(
                token.as_raw_handle(),
                1,
                token_info.as_mut_ptr().cast(),
                size,
                &mut size,
            )
        })?;
        let mut identity = Self {
            token_info,
            descriptor: LocalAllocation(null_mut()),
        };
        let mut sid_text = null_mut();
        // SAFETY: token_info retains the TOKEN_USER bytes and its validating SID.
        last_error_if_not_ok(unsafe { ConvertSidToStringSidW(identity.sid(), &mut sid_text) })?;
        let sid_buffer = LocalAllocation(sid_text.cast());
        // SAFETY: the API returned an allocated NUL-terminated Unicode SID.
        let sid_text = unsafe {
            let raw = sid_buffer.0.cast::<u16>();
            let count = (0..).take_while(|i| *raw.add(*i) != 0).count();
            String::from_utf16(std::slice::from_raw_parts(raw, count))
                .map_err(|_| io::Error::other("invalid token SID string"))?
        };
        // Protected DACL with only a full-access allow ACE for the real token user.
        let acl: Vec<_> = format!("O:{sid_text}D:P(A;OICI;FA;;;{sid_text})")
            .encode_utf16()
            .chain([0])
            .collect();
        // SAFETY: valid NUL-terminated SDDL input; on success Windows owns the descriptor allocation.
        last_error_if_not_ok(unsafe {
            ConvertStringSecurityDescriptorToSecurityDescriptorW(
                acl.as_ptr(),
                1,
                &mut identity.descriptor.0,
                null_mut(),
            )
        })?;
        Ok(identity)
    }

    fn sid(&self) -> *mut Void {
        // SAFETY: current_user filled a sufficiently aligned TOKEN_USER allocation.
        unsafe { (*self.token_info.as_ptr().cast::<TokenIdentity>()).sid }
    }

    pub(super) fn verify_private(&self, file: &File) -> io::Result<()> {
        self.verify_acl(file, 0x03)
    }

    #[cfg(feature = "retained-copy-module")]
    pub(super) fn verify_retention_parent(&self, file: &File) -> io::Result<()> {
        // Externally provisioned roots use the existing private object owner
        // policy. Newly created copy roots still require inheritable private ACL.
        self.verify_acl(file, 0x00)
    }

    fn verify_acl(&self, file: &File, inheritance_flags: u8) -> io::Result<()> {
        let mut descriptor = LocalAllocation(null_mut());
        let (mut owner, mut acl) = (null_mut(), null_mut());
        // SAFETY: READ_CONTROL is held; returned owner and ACL borrow the descriptor allocation.
        let error = unsafe {
            GetSecurityInfo(
                file.as_raw_handle(),
                1,
                5,
                &mut owner,
                null_mut(),
                &mut acl,
                null_mut(),
                &mut descriptor.0,
            )
        };
        if error != 0 {
            return Err(io::Error::from_raw_os_error(error as i32));
        }
        let denied = || {
            io::Error::new(
                io::ErrorKind::PermissionDenied,
                "owner-private directory required",
            )
        };
        let (mut control, mut revision) = (0, 0);
        // SAFETY: the owner and ACL are valid only while descriptor is live.
        last_error_if_not_ok(unsafe {
            GetSecurityDescriptorControl(descriptor.0, &mut control, &mut revision)
        })?;
        if owner.is_null()
            || acl.is_null()
            || control & 0x1000 == 0
            || unsafe { EqualSid(self.sid(), owner) != 1 || (*acl).count != 1 }
        {
            return Err(denied());
        }
        let mut ace = null_mut();
        last_error_if_not_ok(unsafe { GetAce(acl, 0, &mut ace) })?;
        // SAFETY: GetAce returned a validated ACL entry with a standard ACE header.
        let header = unsafe { ace.cast::<AceHeader>().as_ref() }.ok_or_else(denied)?;
        if header.kind != 0
            || header.flags & 0x0b != inheritance_flags
            || usize::from(header.length) < std::mem::size_of::<AllowAce>()
        {
            return Err(denied());
        }
        // SAFETY: the validated header confirms a sufficiently large ACCESS_ALLOWED_ACE.
        let entry = unsafe { &*ace.cast::<AllowAce>() };
        if entry.mask != 0x001f01ff
            || unsafe {
                EqualSid(
                    self.sid(),
                    std::ptr::addr_of!(entry.sid_start).cast_mut().cast(),
                )
            } != 1
        {
            return Err(denied());
        }
        Ok(())
    }
}

pub(super) struct CreatedDirectory {
    pub(super) dos_path: PathBuf,
    pub(super) binding: MappedStageDirectory,
    pub(super) creation_handle: File,
}
impl CreatedDirectory {
    #[cfg(test)]
    pub(super) fn mint(
        owner: &Authority,
        parent: &File,
        directory: &Path,
        leaf: &str,
    ) -> io::Result<Self> {
        Self::mint_with_binding(owner, parent, directory, leaf, |path| {
            // SAFETY: caller fixture controls the minted private tree.
            unsafe { MappedStageDirectory::bind(path) }
        })
    }

    #[cfg(feature = "retained-copy-module")]
    pub(super) fn mint_retained(
        owner: &Authority,
        parent: &File,
        directory: &crate::mapped_stage_windows::RetainedVolumePath,
        leaf: &str,
    ) -> io::Result<Self> {
        Self::mint_with_binding(owner, parent, directory.as_path(), leaf, |path| {
            let child = crate::mapped_stage_windows::RetainedVolumePath::checked(path)?;
            // SAFETY: this name comes from the held physical parent and its
            // exclusive private creation. No caller DOS name participates.
            unsafe { MappedStageDirectory::bind_retained_volume(&child) }
        })
    }

    fn mint_with_binding(
        owner: &Authority,
        parent: &File,
        directory: &Path,
        leaf: &str,
        bind: impl FnOnce(&Path) -> io::Result<MappedStageDirectory>,
    ) -> io::Result<Self> {
        validate_destination(OsStr::new(leaf)).map_err(io::Error::other)?;
        let mut name: Vec<_> = leaf.encode_utf16().collect();
        let size = u16::try_from(name.len() * 2).map_err(io::Error::other)?;
        let mut unicode = UnicodeName {
            length: size,
            capacity: size,
            buffer: name.as_mut_ptr(),
        };
        let mut attributes = ObjectAttributes {
            size: std::mem::size_of::<ObjectAttributes>() as u32,
            root: parent.as_raw_handle(),
            name: &mut unicode,
            flags: 0x40,
            descriptor: owner.descriptor.0,
            qos: null_mut(),
        };
        let mut result = null_mut();
        let mut io = IoStatusBlock {
            status_or_pointer: 0,
            information: 0,
        };
        // SAFETY: all pointers are live; FILE_CREATE and FILE_DIRECTORY_FILE mint a new
        // directory directly under the actual held parent. No unrestricted path is supplied.
        let status = unsafe {
            NtCreateFile(
                &mut result,
                0x0012_0081,
                &mut attributes,
                &mut io,
                null(),
                0x80,
                3,
                2,
                0x0020_0021,
                null(),
                0,
            )
        };
        if status != 0 {
            return Err(io::Error::from_raw_os_error(
                unsafe { RtlNtStatusToDosError(status) } as i32,
            ));
        }
        if result.is_null() {
            return Err(io::Error::other("create returned no directory handle"));
        }
        // SAFETY: this is the unique initial handle returned by successful FILE_CREATE.
        let file = unsafe { File::from_raw_handle(result) };
        if io.information != 2 || !file.metadata()?.is_dir() {
            return Err(io::Error::other("no fresh directory effect"));
        }
        owner.verify_private(&file)?;
        let path = directory.join(leaf);
        // The returned creation handle keeps the private child's generation.
        let binding = bind(&path)?;
        let (_, handles) = binding.operation_binding();
        let bound = handles
            .last()
            .ok_or_else(|| io::Error::other("missing current directory"))?;
        if id_for(bound).map_err(io::Error::other)? != id_for(&file).map_err(io::Error::other)? {
            return Err(io::Error::new(
                io::ErrorKind::PermissionDenied,
                "directory generation changed",
            ));
        }
        Ok(Self {
            dos_path: path,
            binding,
            creation_handle: file,
        })
    }

    #[cfg(test)]
    pub(super) fn child(&self, authority: &Authority, leaf: &str) -> io::Result<Self> {
        Self::mint(authority, &self.creation_handle, &self.dos_path, leaf)
    }

    #[cfg(feature = "retained-copy-module")]
    pub(super) fn child_retained(&self, authority: &Authority, leaf: &str) -> io::Result<Self> {
        let physical = crate::mapped_stage_windows::RetainedVolumePath::checked(&self.dos_path)?;
        Self::mint_retained(authority, &self.creation_handle, &physical, leaf)
    }
}
