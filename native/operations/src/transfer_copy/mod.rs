//! Source-preserving native Windows copy. The lifecycle owner supplies private
//! directory bindings; this operation never retires the source.
use crate::MappedStageDirectory;
use std::{
    collections::BTreeMap,
    ffi::{OsStr, OsString, c_void as Void},
    fs::{self, File, OpenOptions},
    io::{self, Read, Seek, SeekFrom, Write},
    os::windows::{
        ffi::OsStrExt,
        fs::{MetadataExt, OpenOptionsExt},
        io::AsRawHandle,
    },
    path::{Component, Path, PathBuf},
};
mod journal;
use journal::Journal;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum CopyMode {
    Start,
    Resume,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Receipt {
    ObservedCopySourceRetained,
    AlreadyObservedCopySourceRetained,
}

/// The step for which a successful rename may now be visible.
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum PublishedStep {
    Rename,
    Readback,
    Receipt,
}

#[derive(Debug)]
pub enum Stop {
    Occupied,
    Io(i32),
    Unsupported,
    DestinationMismatch,
    SourceChanged,
    Cancelled,
    UnboundProgress,
    JournalMalformed,
    OperationInProgress,
    IntegrityBackend,
    /// Reconcile the original operation; do not make a new copy. No source was removed.
    DestinationMayAlreadyExistSourceRetained {
        step: PublishedStep,
        reason: Box<Self>,
    },
}
impl Stop {
    fn after(step: PublishedStep, reason: Self) -> Self {
        Self::DestinationMayAlreadyExistSourceRetained {
            step,
            reason: Box::new(reason),
        }
    }
}
impl From<io::Error> for Stop {
    fn from(error: io::Error) -> Self {
        Self::Io(error.raw_os_error().unwrap_or(-1))
    }
}
impl std::fmt::Display for Stop {
    fn fmt(&self, out: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        write!(out, "{self:?}")
    }
}
impl std::error::Error for Stop {}
type Outcome<T> = Result<T, Stop>;

#[derive(Debug, PartialEq, Eq)]
enum Phase {
    BeforeFileCreate,
    AfterStagedWriteBeforeRecord,
    AfterFirstFile,
    BeforeReadback,
    BeforePublish,
    AfterPublish,
    BeforeReceipt,
}
const STAGE_LEAF: &str = ".orche-copy-stage-v1";

struct Case {
    src: PathBuf,
    out: PathBuf,
    store: PathBuf,
    destination: OsString,
    holds: [File; 3],
}
impl Case {
    fn stage(&self) -> PathBuf {
        self.out.join(STAGE_LEAF)
    }
    fn final_path(&self) -> PathBuf {
        self.out.join(&self.destination)
    }
}

#[repr(C)]
struct FenceId {
    vol: u64,
    id: [u8; 16],
}
#[link(name = "kernel32")]
unsafe extern "system" {
    fn GetFileInformationByHandleEx(h: *mut Void, kind: i32, out: *mut Void, len: u32) -> i32;
}
fn id_for(f: &File) -> Outcome<(u64, String)> {
    let mut i = FenceId {
        vol: 0,
        id: [0; 16],
    };
    // SAFETY: FileIdInfo writes exactly this live output structure for this handle.
    if unsafe {
        GetFileInformationByHandleEx(
            f.as_raw_handle(),
            18,
            (&mut i as *mut FenceId).cast(),
            std::mem::size_of::<FenceId>() as u32,
        )
    } == 0
    {
        return Err(io::Error::last_os_error().into());
    }
    let id: String = i.id.into_iter().map(|b| format!("{b:02x}")).collect();
    Ok((i.vol, format!("{}:{id}", i.vol)))
}
fn present(path: &Path) -> Outcome<bool> {
    match fs::symlink_metadata(path) {
        Ok(_) => Ok(true),
        Err(e) if e.raw_os_error() == Some(2) => Ok(false),
        Err(e) => Err(e.into()),
    }
}
fn validate_destination(name: &OsStr) -> Outcome<()> {
    let mut parts = Path::new(name).components();
    if !matches!(parts.next(), Some(Component::Normal(p)) if p == name) || parts.next().is_some() {
        return Err(Stop::Unsupported);
    }
    let units: Vec<_> = name.encode_wide().collect();
    if units.last().is_some_and(|c| matches!(*c, 32 | 46))
        || units
            .iter()
            .any(|c| matches!(*c, 0..=31 | 34 | 42 | 47 | 58 | 60 | 62 | 63 | 92 | 124))
        || name.to_string_lossy().eq_ignore_ascii_case(STAGE_LEAF)
    {
        return Err(Stop::Unsupported);
    }
    Ok(())
}
fn require_ntfs(handle: &File) -> Outcome<()> {
    use std::ptr::null_mut;
    use windows_sys::Win32::Storage::FileSystem::GetVolumeInformationByHandleW;
    let mut name = [0u16; 261];
    // SAFETY: this live directory handle is bound; only the name output is requested.
    let ok = unsafe {
        GetVolumeInformationByHandleW(
            handle.as_raw_handle(),
            null_mut(),
            0,
            null_mut(),
            null_mut(),
            null_mut(),
            name.as_mut_ptr(),
            name.len() as u32,
        )
    };
    if ok == 0 {
        return Err(io::Error::last_os_error().into());
    }
    if name[..5] != [78, 84, 70, 83, 0] {
        return Err(Stop::Unsupported);
    }
    Ok(())
}
fn holds_id(ancestors: &[File], identity: &(u64, String)) -> Outcome<bool> {
    for h in ancestors {
        if id_for(h)? == *identity {
            return Ok(true);
        }
    }
    Ok(false)
}
impl Case {
    fn bind(
        source: &MappedStageDirectory,
        receiver: &MappedStageDirectory,
        journal_store: &MappedStageDirectory,
        destination: &OsStr,
    ) -> Outcome<Self> {
        validate_destination(destination)?;
        let (s, sh) = source.operation_binding();
        let (o, oh) = receiver.operation_binding();
        let (j, jh) = journal_store.operation_binding();
        let sh0 = sh.last().ok_or(Stop::Unsupported)?;
        let oh0 = oh.last().ok_or(Stop::Unsupported)?;
        let jh0 = jh.last().ok_or(Stop::Unsupported)?;
        for h in [sh0, oh0, jh0] {
            require_ntfs(h)?;
        }
        let (si, oi, ji) = (id_for(sh0)?, id_for(oh0)?, id_for(jh0)?);
        if si.0 == oi.0
            || holds_id(jh, &si)?
            || holds_id(sh, &ji)?
            || holds_id(jh, &oi)?
            || holds_id(oh, &ji)?
        {
            return Err(Stop::Unsupported);
        }
        Ok(Self {
            src: s.to_owned(),
            out: o.to_owned(),
            store: j.to_owned(),
            destination: destination.to_owned(),
            holds: [sh0.try_clone()?, oh0.try_clone()?, jh0.try_clone()?],
        })
    }
}

/// Copy one ordinary tree between distinct local NTFS volumes without replacing a
/// destination or retiring the source. Keep all bindings private to one owner.
/// The store is a dedicated directory outside the source and receiver trees.
/// For resume, supply the same three bound directory generations and the same
/// normal destination leaf. Only positively verified success yields a receipt.
/// This qualifies process-loss recovery, not reboot or power-loss durability.
pub fn copy_private_tree(
    source: &MappedStageDirectory,
    receiver: &MappedStageDirectory,
    journal_store: &MappedStageDirectory,
    destination: &OsStr,
    mode: CopyMode,
) -> Result<Receipt, Stop> {
    copy_with_observer(
        source,
        receiver,
        journal_store,
        destination,
        mode,
        |_, _| true,
    )
}

fn copy_with_observer(
    source: &MappedStageDirectory,
    receiver: &MappedStageDirectory,
    journal_store: &MappedStageDirectory,
    destination: &OsStr,
    mode: CopyMode,
    observe: impl FnMut(Phase, &Path) -> bool,
) -> Outcome<Receipt> {
    let case = Case::bind(source, receiver, journal_store, destination)?;
    journal::execute(&case, mode == CopyMode::Start, observe, None, None)
}

#[cfg(test)]
mod tests;

use std::ffi::c_void;
#[repr(C)]
struct Ft {
    lo: u32,
    hi: u32,
}
#[repr(C)]
struct Info {
    attr: u32,
    created: Ft,
    accessed: Ft,
    written: Ft,
    volume: u32,
    size_hi: u32,
    size_lo: u32,
    links: u32,
    id_hi: u32,
    id_lo: u32,
}
#[repr(C)]
struct Stream {
    size: i64,
    name: [u16; 296],
}
#[link(name = "kernel32")]
unsafe extern "system" {
    fn GetFileInformationByHandle(f: *mut c_void, out: *mut Info) -> i32;
    fn FindFirstStreamW(
        name: *const u16,
        level: i32,
        record: *mut Stream,
        flags: u32,
    ) -> *mut c_void;
    fn FindNextStreamW(search: *mut c_void, record: *mut Stream) -> i32;
    fn FindClose(search: *mut c_void) -> i32;
}
#[repr(C)]
struct IoStatusBlock {
    status_or_pointer: usize,
    information: usize,
}
#[link(name = "ntdll")]
unsafe extern "system" {
    fn NtSetInformationFile(
        file: *mut c_void,
        io: *mut IoStatusBlock,
        data: *mut c_void,
        size: u32,
        class: i32,
    ) -> i32;
    fn RtlNtStatusToDosError(status: i32) -> u32;
}
fn wide(p: &OsStr) -> Outcome<Vec<u16>> {
    let mut w: Vec<_> = p.encode_wide().collect();
    if w.contains(&0) {
        return Err(Stop::Unsupported);
    }
    w.push(0);
    Ok(w)
}
fn default_stream_only(p: &Path) -> Outcome<bool> {
    let name = wide(p.as_os_str())?;
    let mut record = std::mem::MaybeUninit::<Stream>::zeroed();
    let search = unsafe { FindFirstStreamW(name.as_ptr(), 0, record.as_mut_ptr(), 0) };
    if search as isize == -1 {
        let e = io::Error::last_os_error();
        return if e.raw_os_error() == Some(38) {
            Ok(true)
        } else {
            Err(e.into())
        };
    }
    struct Search(*mut c_void);
    impl Drop for Search {
        fn drop(&mut self) {
            unsafe {
                FindClose(self.0);
            }
        }
    }
    let _held = Search(search);
    loop {
        let d = unsafe { record.assume_init_ref() };
        let n = d
            .name
            .iter()
            .position(|&u| u == 0)
            .ok_or(Stop::Unsupported)?;
        if !d.name[..n].iter().copied().eq("::$DATA".encode_utf16()) {
            return Ok(false);
        }
        if unsafe { FindNextStreamW(search, record.as_mut_ptr()) } == 0 {
            let e = io::Error::last_os_error();
            return if e.raw_os_error() == Some(38) {
                Ok(true)
            } else {
                Err(e.into())
            };
        }
    }
}
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
struct Signature {
    dir: bool,
    volume: u32,
    hi: u32,
    lo: u32,
}
struct Held {
    sig: Signature,
    handle: File,
    modified: Option<std::time::SystemTime>,
}
fn inventory(root: &Path, sharing: u32) -> Outcome<BTreeMap<PathBuf, Held>> {
    fn visit(
        root: &Path,
        rel: PathBuf,
        sharing: u32,
        out: &mut BTreeMap<PathBuf, Held>,
    ) -> Outcome<()> {
        let full = root.join(&rel);
        // FILE_FLAG_OPEN_REPARSE_POINT | FILE_FLAG_BACKUP_SEMANTICS; share-read only.
        // This holds existing ordinary source files against writes and deletes.
        let h = OpenOptions::new()
            .read(true)
            .share_mode(sharing)
            .custom_flags(0x0020_0000 | 0x0200_0000)
            .open(&full)?;
        let m = h.metadata()?;
        let mut rec = std::mem::MaybeUninit::<Info>::uninit();
        if unsafe { GetFileInformationByHandle(h.as_raw_handle(), rec.as_mut_ptr()) } == 0 {
            return Err(io::Error::last_os_error().into());
        }
        let rec = unsafe { rec.assume_init() };
        let dir = m.is_dir();
        let flags = rec.attr;
        if (!dir && !m.is_file())
            || flags
                & (0x0040
                    | 0x0200
                    | 0x0400
                    | 0x0800
                    | 0x1000
                    | 0x4000
                    | 0x8000
                    | 0x40000
                    | 0x400000)
                != 0
            || (!dir && rec.links != 1)
            || !default_stream_only(&full)?
        {
            return Err(Stop::Unsupported);
        }
        let sig = Signature {
            dir,
            volume: rec.volume,
            hi: rec.id_hi,
            lo: rec.id_lo,
        };
        let modified = if dir { None } else { Some(m.modified()?) };
        if out
            .insert(
                rel.clone(),
                Held {
                    sig,
                    handle: h,
                    modified,
                },
            )
            .is_some()
        {
            return Err(Stop::Unsupported);
        }
        if dir {
            for ent in fs::read_dir(&full)? {
                visit(root, rel.join(ent?.file_name()), sharing, out)?;
            }
        }
        Ok(())
    }
    let mut m = BTreeMap::new();
    visit(root, PathBuf::new(), sharing, &mut m)?;
    Ok(m)
}
fn collision(e: io::Error) -> Stop {
    if e.kind() == io::ErrorKind::AlreadyExists {
        Stop::Occupied
    } else {
        e.into()
    }
}
fn same_bytes(a: &mut File, b: &mut File) -> Outcome<bool> {
    a.seek(SeekFrom::Start(0))?;
    b.seek(SeekFrom::Start(0))?;
    let mut remaining = a.metadata()?.len();
    if remaining != b.metadata()?.len() {
        return Ok(false);
    }
    let mut left = [0u8; 8192];
    let mut right = [0u8; 8192];
    while remaining != 0 {
        let n = remaining.min(left.len() as u64) as usize;
        a.read_exact(&mut left[..n])?;
        b.read_exact(&mut right[..n])?;
        if left[..n] != right[..n] {
            return Ok(false);
        }
        remaining -= n as u64;
    }
    Ok(a.read(&mut left[..1])? == 0 && b.read(&mut right[..1])? == 0)
}

fn info(f: &File) -> Outcome<Signature> {
    let mut rec = std::mem::MaybeUninit::<Info>::uninit();
    if unsafe { GetFileInformationByHandle(f.as_raw_handle(), rec.as_mut_ptr()) } == 0 {
        return Err(io::Error::last_os_error().into());
    }
    let i = unsafe { rec.assume_init() };
    Ok(Signature {
        dir: (i.attr & 0x10) != 0,
        volume: i.volume,
        hi: i.id_hi,
        lo: i.id_lo,
    })
}
const OPEN_DIR_OR_FILE: u32 = 0x00200000 | 0x02000000;
fn attr_pin(p: &Path) -> Outcome<File> {
    Ok(OpenOptions::new()
        .access_mode(0x80)
        .share_mode(7)
        .custom_flags(OPEN_DIR_OR_FILE)
        .open(p)?)
}
struct Captured {
    sig: Signature,
    _pin: Option<File>,
}
struct Active {
    origin: BTreeMap<PathBuf, Held>,
    stage_owner: File,
    out_owner: File,
    known: BTreeMap<PathBuf, Captured>,
}
struct Attempt {
    src: PathBuf,
    stage: PathBuf,
    dst: PathBuf,
    destination: OsString,
    active: Active,
    published: bool,
    released_file_pins: bool,
}
impl Active {
    fn record(&mut self, rel: PathBuf, p: &Path, expected: Option<Signature>) -> Outcome<()> {
        let pin = attr_pin(p)?;
        let sig = info(&pin)?;
        if expected.is_some_and(|e| e != sig)
            || self
                .known
                .insert(
                    rel,
                    Captured {
                        sig,
                        _pin: Some(pin),
                    },
                )
                .is_some()
        {
            return Err(Stop::DestinationMismatch);
        }
        Ok(())
    }
    fn same_source(&self, src: &Path) -> Outcome<()> {
        let now = inventory(src, 1)?;
        if self
            .origin
            .iter()
            .map(|(p, x)| (p, x.sig, x.modified))
            .ne(now.iter().map(|(p, x)| (p, x.sig, x.modified)))
        {
            Err(Stop::SourceChanged)
        } else {
            Ok(())
        }
    }
    fn inspect(&mut self, path: &Path, complete: bool) -> Outcome<BTreeMap<PathBuf, Held>> {
        // share READ|DELETE: copies can be read and the owner can rename the versioned
        // stage. Other writers are denied until these handles leave scope.
        let mut found = inventory(path, 5)?;
        if self.known.keys().ne(found.keys()) || (complete && self.origin.keys().ne(found.keys())) {
            return Err(Stop::DestinationMismatch);
        }
        for (p, node) in &mut found {
            let reference = self.origin.get_mut(p).ok_or(Stop::DestinationMismatch)?;
            if self.known.get(p).map(|x| x.sig) != Some(node.sig)
                || reference.sig.dir != node.sig.dir
                || reference.modified != node.modified
                || (!node.sig.dir && !same_bytes(&mut reference.handle, &mut node.handle)?)
            {
                return Err(Stop::DestinationMismatch);
            }
        }
        if info(&self.stage_owner)?
            != found
                .get(Path::new(""))
                .ok_or(Stop::DestinationMismatch)?
                .sig
        {
            return Err(Stop::DestinationMismatch);
        }
        Ok(found)
    }
}
#[repr(C)]
struct RenameInfo {
    flags: u32,
    root: *mut c_void,
    bytes: u32,
    first: [u16; 1],
}
fn publish_owner(owner: &File, parent: &File, leaf: &OsStr) -> Outcome<()> {
    // The FROM object is the original stage directory handle with DELETE access.
    // The checked destination leaf is relative to the live selected parent. No replace.
    let units = wide(leaf)?;
    let units = &units[..units.len() - 1];
    let bytes: u32 = units
        .len()
        .checked_mul(2)
        .and_then(|x| x.try_into().ok())
        .ok_or(Stop::Unsupported)?;
    let off = std::mem::offset_of!(RenameInfo, first);
    let n = std::mem::size_of::<RenameInfo>().max(
        off.checked_add(bytes as usize)
            .and_then(|v| v.checked_add(std::mem::size_of::<u16>()))
            .ok_or(Stop::Unsupported)?,
    );
    let n32: u32 = n.try_into().map_err(|_| Stop::Unsupported)?;
    let mut aligned = vec![0usize; n.div_ceil(std::mem::size_of::<usize>())];
    let ptr = aligned.as_mut_ptr().cast::<RenameInfo>();
    unsafe {
        (*ptr).flags = 0;
        (*ptr).root = parent.as_raw_handle();
        (*ptr).bytes = bytes;
        let name = ptr.cast::<u8>().add(off).cast::<u16>();
        std::ptr::copy_nonoverlapping(units.as_ptr(), name, units.len());
        *name.add(units.len()) = 0; // Length excludes NUL.
        // Both call sites hold a synchronous (non-overlapped) stage directory object.
        let mut ios = IoStatusBlock {
            status_or_pointer: 0,
            information: 0,
        };
        let status = NtSetInformationFile(owner.as_raw_handle(), &mut ios, ptr.cast(), n32, 10); // FileRenameInformation
        if status == 0 {
            return Ok(());
        }
        let code = RtlNtStatusToDosError(status);
        Err(if matches!(code, 80 | 183) {
            Stop::Occupied
        } else {
            Stop::Io(code as i32)
        })
    }
}
impl Attempt {
    fn new(a: &Case, active: Active) -> Self {
        Self {
            src: a.src.clone(),
            stage: a.stage(),
            dst: a.final_path(),
            destination: a.destination.clone(),
            active,
            published: false,
            released_file_pins: false,
        }
    }
    fn run(
        &mut self,
        journal: &mut Journal,
        mut fence: impl FnMut(Phase, &Path) -> bool,
        retain_observed_root: Option<&mut Option<File>>,
    ) -> Outcome<Receipt> {
        if self.published || self.released_file_pins {
            return Err(Stop::Occupied);
        }
        let (stage, dst) = (&self.stage, &self.dst);
        let a = &mut self.active;
        a.same_source(&self.src)?;
        // The owner admitted this exact stage generation and the known members.
        // Within the attempt, still validate names, identity, metadata and bytes.
        drop(a.inspect(stage, false)?);
        let todo: Vec<_> = a
            .origin
            .keys()
            .filter(|p| !a.known.contains_key(*p))
            .cloned()
            .collect();
        let mut first = true;
        for rel in todo {
            let path = stage.join(&rel);
            let input = a.origin.get_mut(&rel).ok_or(Stop::SourceChanged)?;
            if input.sig.dir {
                fs::create_dir(&path).map_err(collision)?;
                let directory = attr_pin(&path)?;
                journal.bind_member(&rel, &directory)?;
                a.record(rel.clone(), &path, Some(info(&directory)?))?;
                journal.accept_member(&rel)?;
                continue;
            }
            input.handle.seek(SeekFrom::Start(0))?;
            if !fence(Phase::BeforeFileCreate, &path) {
                return Err(Stop::Cancelled);
            }
            let mut file = OpenOptions::new()
                .write(true)
                .create_new(true)
                .share_mode(1)
                .open(&path)
                .map_err(collision)?;
            // Bind this new ID before its first content write. If binding fails,
            // later retries cannot infer ownership by path or contents.
            journal.bind_member(&rel, &file)?;
            let size = io::copy(&mut input.handle, &mut file)?;
            if size != input.handle.metadata()?.len() {
                return Err(Stop::SourceChanged);
            }
            let modified = input.modified.ok_or(Stop::Unsupported)?;
            file.set_times(fs::FileTimes::new().set_modified(modified))?;
            file.sync_all()?;
            if !fence(Phase::AfterStagedWriteBeforeRecord, stage) {
                return Err(Stop::Cancelled);
            }
            let id = info(&file)?;
            a.record(rel.clone(), &path, Some(id))?;
            journal.accept_member(&rel)?;
            drop(file);
            if first {
                first = false;
                if !fence(Phase::AfterFirstFile, stage) {
                    return Err(Stop::Cancelled);
                }
            }
        }
        if !fence(Phase::BeforeReadback, stage) {
            return Err(Stop::Cancelled);
        }
        let held_readback = a.inspect(stage, true)?;
        if !fence(Phase::BeforePublish, stage) {
            return Err(Stop::Cancelled);
        }
        a.same_source(&self.src)?;
        // Refresh membership after the callback, while known files are still held.
        drop(a.inspect(stage, true)?);
        journal.ready()?;
        drop(held_readback);
        for (p, k) in &mut a.known {
            if !p.as_os_str().is_empty() {
                drop(k._pin.take());
            }
        }
        self.released_file_pins = true; // An unsuccessful name effect cannot silently reacquire discarded member generations.
        publish_owner(&a.stage_owner, &a.out_owner, &self.destination).map_err(|reason| {
            if matches!(reason, Stop::Occupied) {
                reason
            } else {
                Stop::after(PublishedStep::Rename, reason)
            }
        })?;
        self.published = true;
        if !fence(Phase::AfterPublish, dst) {
            return Err(Stop::after(PublishedStep::Readback, Stop::Cancelled));
        }
        let readback = |reason| Stop::after(PublishedStep::Readback, reason);
        a.same_source(&self.src).map_err(readback)?;
        let final_receivers = a.inspect(dst, true).map_err(readback)?;
        a.same_source(&self.src).map_err(readback)?;
        if !fence(Phase::BeforeReceipt, dst) {
            return Err(Stop::after(PublishedStep::Receipt, Stop::Cancelled));
        }
        // For the isolated retention owner, keep the exact verified published
        // directory alive through its complete external seal readback. A new
        // open here would conflict with the existing DELETE-capable owner.
        let retained = if retain_observed_root.is_some() {
            Some(a.stage_owner.try_clone().map_err(|error| readback(error.into()))?)
        } else {
            None
        };
        journal.record_observation()?;
        if let Some(root) = retain_observed_root {
            *root = retained;
        }
        drop(final_receivers);
        Ok(Receipt::ObservedCopySourceRetained)
    }
}

#[cfg(any(test, feature = "retained-copy-module"))]
mod owned_windows;
#[cfg(feature = "retained-copy-module")]
mod retained_adapter;
#[cfg(test)]
mod caller_fixture;
