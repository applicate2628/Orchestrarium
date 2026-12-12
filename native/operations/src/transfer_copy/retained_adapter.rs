//! One stock-retention attempt inside the authenticated launcher process.
//! The ABI creates private scopes and settles its own capability; it does not
//! take a caller's source path, Windows handles, operation callbacks, or resume.
use super::owned_windows::{Authority, CreatedDirectory};
use super::*;
use crate::mapped_stage_windows::RetainedVolumePath;
use std::os::windows::ffi::OsStringExt;
use std::panic::{AssertUnwindSafe, catch_unwind};
use std::sync::Mutex;
use std::thread::{self, ThreadId};

#[repr(C)]
struct CoordinatesV1 {
    preparation: *const u16,
    preparation_len: usize,
    receiver: *const u16,
    receiver_len: usize,
    preparation_parent: [u64; 3],
    receiver_parent: [u64; 3],
    release_bytes: [u8; 32],
}

struct OwnedAttempt {
    id: u64,
    caller: ThreadId,
    stage: CreatedDirectory,
    receiver: CreatedDirectory,
    journal: CreatedDirectory,
    release_bytes: [u8; 32],
    started: bool,
    // Keep the exact directories through the standard full-seal readback.
    _readback: Option<(MappedStageDirectory, File)>,
}

struct LiveAttempts {
    current: Option<OwnedAttempt>,
    next_id: u64,
}
static ACTIVE: Mutex<LiveAttempts> = Mutex::new(LiveAttempts {
    current: None,
    next_id: 1,
});

const OBSERVED: u32 = 0;
const REFUSED: u32 = 1;
const OCCUPIED: u32 = 2;
const DESTINATION_POSSIBLE: u32 = 3;
const INDETERMINATE: u32 = 4;

fn boundary(action: impl FnOnce() -> Outcome<()>) -> u32 {
    match catch_unwind(AssertUnwindSafe(action)) {
        Ok(Ok(())) => OBSERVED,
        Ok(Err(Stop::Occupied)) => OCCUPIED,
        Ok(Err(Stop::DestinationMayAlreadyExistSourceRetained { .. })) => DESTINATION_POSSIBLE,
        Ok(Err(_)) => REFUSED,
        Err(_) => INDETERMINATE,
    }
}

fn parent_identity(file: &File) -> Outcome<[u64; 3]> {
    let id = info(file)?;
    Ok([
        u64::from(id.volume),
        (u64::from(id.hi) << 32) | u64::from(id.lo),
        file.metadata()?.creation_time(),
    ])
}

fn owned_parent(
    owner: &Authority,
    coordinate: &RetainedVolumePath,
    generation: [u64; 3],
) -> Outcome<(MappedStageDirectory, RetainedVolumePath)> {
    let path = coordinate.as_path();
    let directory = RetainedVolumePath::checked(path.parent().ok_or(Stop::Unsupported)?)?;
    // SAFETY: the trusted launcher keeps the verified existing parent and
    // its ordinary ancestry live. Repeat the directory and generation checks.
    let binding = unsafe { MappedStageDirectory::bind_retained_volume(&directory) }?;
    let current = binding
        .operation_binding()
        .1
        .last()
        .ok_or(Stop::Unsupported)?;
    require_ntfs(current)?;
    if parent_identity(current)? != generation {
        return Err(Stop::Unsupported);
    }
    let acl = OpenOptions::new()
        .access_mode(0x0002_0081)
        .share_mode(3)
        .custom_flags(OPEN_DIR_OR_FILE)
        .open(directory.as_path())?;
    if parent_identity(&acl)? != generation {
        return Err(Stop::Unsupported);
    }
    owner.verify_retention_parent(&acl)?;
    validate_destination(path.file_name().ok_or(Stop::Unsupported)?)?;
    Ok((binding, directory))
}

unsafe fn path(buffer: *const u16, units: usize) -> Outcome<RetainedVolumePath> {
    if buffer.is_null() || units == 0 || units > isize::MAX as usize / 2 {
        return Err(Stop::Unsupported);
    }
    // SAFETY: the binding caller retains this contiguous UTF-16 input until
    // the synchronous call returns. The path is owned before any OS operation.
    let raw = unsafe { std::slice::from_raw_parts(buffer, units) };
    if raw.contains(&0) {
        return Err(Stop::Unsupported);
    }
    Ok(RetainedVolumePath::checked(Path::new(
        &OsString::from_wide(raw),
    ))?)
}

unsafe fn begin(input: *const CoordinatesV1, attempt: *mut u64) -> Outcome<()> {
    // SAFETY: the launcher passes an initialized exact ABI record for the call.
    let input = unsafe { input.as_ref() }.ok_or(Stop::Unsupported)?;
    if attempt.is_null() {
        return Err(Stop::Unsupported);
    }
    let mut active = ACTIVE.try_lock().map_err(|_| Stop::OperationInProgress)?;
    if active.current.is_some() {
        return Err(Stop::OperationInProgress);
    }
    let id = active.next_id;
    let next_id = id.checked_add(1).ok_or(Stop::Unsupported)?;
    let prep = unsafe { path(input.preparation, input.preparation_len) }?;
    let receiving = unsafe { path(input.receiver, input.receiver_len) }?;
    let owner = Authority::current_user()?;
    let (pa, prep_parent) = owned_parent(&owner, &prep, input.preparation_parent)?;
    let (rb, recv_parent) = owned_parent(&owner, &receiving, input.receiver_parent)?;
    let left = pa.operation_binding().1.last().ok_or(Stop::Unsupported)?;
    let right = rb.operation_binding().1.last().ok_or(Stop::Unsupported)?;
    if id_for(left)?.0 == id_for(right)?.0 {
        return Err(Stop::Unsupported);
    }
    if present(prep.as_path())? || present(receiving.as_path())? {
        return Err(Stop::Occupied);
    }
    let label = |p: &Path| {
        p.file_name()
            .and_then(OsStr::to_str)
            .map(str::to_owned)
            .ok_or(Stop::Unsupported)
    };
    let prep_name = label(prep.as_path())?;
    let receiver_name = label(receiving.as_path())?;
    let private = CreatedDirectory::mint_retained(&owner, left, &prep_parent, &prep_name)
        .map_err(collision)?;
    let receiver = CreatedDirectory::mint_retained(&owner, right, &recv_parent, &receiver_name)
        .map_err(collision)?;
    let stage = private.child_retained(&owner, "stage").map_err(collision)?;
    let journal = private
        .child_retained(&owner, "journal")
        .map_err(collision)?;
    active.next_id = next_id;
    active.current = Some(OwnedAttempt {
        id,
        caller: thread::current().id(),
        stage,
        receiver,
        journal,
        release_bytes: input.release_bytes,
        started: false,
        _readback: None,
    });
    // SAFETY: this is the launcher's declared out-parameter; no native object
    // handle escapes. An id alone never selects files or a resumed attempt.
    unsafe { attempt.write(id) };
    Ok(())
}

#[unsafe(no_mangle)]
unsafe extern "C" fn orche_retained_release_begin_v1(
    input: *const CoordinatesV1,
    attempt: *mut u64,
) -> u32 {
    boundary(|| unsafe { begin(input, attempt) })
}

#[unsafe(no_mangle)]
extern "C" fn orche_retained_release_finish_v1(id: u64) -> u32 {
    boundary(|| {
        let mut active = ACTIVE.try_lock().map_err(|_| Stop::OperationInProgress)?;
        if !active
            .current
            .as_ref()
            .is_some_and(|a| a.id == id && a.caller == thread::current().id())
        {
            return Err(Stop::UnboundProgress);
        }
        let a = active.current.as_mut().ok_or(Stop::UnboundProgress)?;
        if a.started {
            return Err(Stop::UnboundProgress);
        }
        // A failed or indeterminate attempt never becomes a fresh retry.
        a.started = true;
        let input = a.stage.dos_path.join("bundle");
        // SAFETY: this is the one stock builder leaf under our still-open,
        // private stage, not a source selected by the binding caller.
        let input = RetainedVolumePath::checked(&input)?;
        let owned_source = unsafe { MappedStageDirectory::bind_retained_volume(&input) }?;
        if fs::read_dir(&a.receiver.dos_path)?.next().is_some()
            || fs::read_dir(&a.journal.dos_path)?.next().is_some()
        {
            return Err(Stop::Occupied);
        }
        let c = Case::bind(
            &owned_source,
            &a.receiver.binding,
            &a.journal.binding,
            OsStr::new("bundle"),
        )?;
        let mut readback = None;
        match journal::execute(
            &c,
            true,
            |_, _| true,
            Some(&a.release_bytes),
            Some(&mut readback),
        )? {
            Receipt::ObservedCopySourceRetained => {
                let verified = readback.ok_or(Stop::after(
                    PublishedStep::Readback,
                    Stop::DestinationMismatch,
                ))?;
                a._readback = Some((owned_source, verified));
                Ok(())
            }
            Receipt::AlreadyObservedCopySourceRetained => Err(Stop::UnboundProgress),
        }
    })
}

#[unsafe(no_mangle)]
extern "C" fn orche_retained_release_close_v1(id: u64) -> u32 {
    boundary(|| {
        let mut active = ACTIVE.try_lock().map_err(|_| Stop::OperationInProgress)?;
        if active
            .current
            .as_ref()
            .is_some_and(|a| a.id == id && a.caller == thread::current().id())
        {
            // Closing our owned handles never erases any partial output.
            drop(active.current.take());
        }
        Ok(())
    })
}
