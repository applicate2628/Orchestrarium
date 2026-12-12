//! Optional, same-process adapter for the installer's already-admitted file.
//!
//! This layer owns neither admission, paths, receipt leases, nor settlement.
use super::frames::{DurableWrite, Session, event_frame};
use std::collections::HashMap;
use std::fs::File;
use std::io;
use std::panic::catch_unwind;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, LazyLock, Mutex};

const OK: u32 = 0;
// This call did not write an event; it does not classify earlier effects.
const REFUSED: u32 = 1;
// The caller must preserve evidence and reconcile; no automatic retries.
const UNRESOLVED: u32 = 2;

type Slot = Arc<Mutex<Option<Session<File>>>>;
static SESSIONS: LazyLock<Mutex<HashMap<u64, Slot>>> = LazyLock::new(|| Mutex::new(HashMap::new()));
static NEXT_SESSION_ID: AtomicU64 = AtomicU64::new(1);

unsafe fn duplicate_file(raw: usize) -> io::Result<File> {
    #[cfg(windows)]
    {
        use std::os::windows::io::{BorrowedHandle, RawHandle};
        if raw == 0 || raw == usize::MAX {
            return Err(io::Error::new(
                io::ErrorKind::InvalidInput,
                "invalid file handle",
            ));
        }
        // The caller guarantees a live borrowed file HANDLE, not a CRT descriptor.
        let handle = unsafe { BorrowedHandle::borrow_raw(raw as RawHandle) };
        handle.try_clone_to_owned().map(File::from)
    }
    #[cfg(unix)]
    {
        use std::os::fd::BorrowedFd;
        let fd = i32::try_from(raw)
            .map_err(|_| io::Error::new(io::ErrorKind::InvalidInput, "invalid file descriptor"))?;
        // The caller guarantees the descriptor stays open through this call.
        let handle = unsafe { BorrowedFd::borrow_raw(fd) };
        handle.try_clone_to_owned().map(File::from)
    }
}

/// Begin and sync one operation. Writes a nonzero, process-local token on success.
/// Statuses: 0 acknowledged, 1 refused without writing, 2 outcome unresolved.
///
/// # Safety
/// The caller must pass a live, synchronous file handle with ordinary read/write
/// access (a native Windows HANDLE or Unix descriptor); it must point to a
/// create-only file admitted by the unique installer writer. The caller must
/// not change the file or shared cursor from begin through close. A non-null
/// operation points to 32 initialized bytes; a non-null output points to an
/// aligned writable u64 that starts at zero. The two allocations do not alias.
#[unsafe(no_mangle)]
pub unsafe extern "C" fn orche_journal_begin_v1(
    raw: usize,
    operation: *const [u8; 32],
    out: *mut u64,
) -> u32 {
    catch_unwind(|| {
        if operation.is_null() || out.is_null() || !out.is_aligned() {
            return REFUSED;
        }
        if unsafe { *out } != 0 {
            return REFUSED;
        }
        let binding = unsafe { *operation };
        let Ok(mut file) = (unsafe { duplicate_file(raw) }) else {
            return REFUSED;
        };
        let Ok(header) = super::frames::prepare_begin(&mut file, binding) else {
            return REFUSED;
        };
        let mut token = NEXT_SESSION_ID.load(Ordering::Relaxed);
        loop {
            let Some(next) = token.checked_add(1) else {
                return REFUSED;
            };
            match NEXT_SESSION_ID.compare_exchange_weak(
                token,
                next,
                Ordering::Relaxed,
                Ordering::Relaxed,
            ) {
                Ok(_) => break,
                Err(current) => token = current,
            }
        }
        let mut state = Session {
            sink: file,
            uncertain: false,
        };
        if state.record(&header).is_err() {
            return UNRESOLVED;
        }
        let slot = Arc::new(Mutex::new(Some(state)));
        let Ok(mut sessions) = SESSIONS.lock() else {
            return UNRESOLVED;
        };
        sessions.insert(token, slot);
        unsafe { *out = token };
        OK
    })
    .unwrap_or(UNRESOLVED)
}

fn append_event<W: DurableWrite>(state: &mut Session<W>, tag: u32, ordinal: u64) -> u32 {
    if state.uncertain {
        return UNRESOLVED;
    }
    let Ok(frame) = event_frame(tag, ordinal) else {
        return REFUSED;
    };
    match state.record(&frame) {
        Ok(()) => OK,
        Err(_) => UNRESOLVED,
    }
}

/// Sync a single event on a begun token. A failed write or sync poisons the token.
#[unsafe(no_mangle)]
pub extern "C" fn orche_journal_append_v1(token: u64, tag: u32, ordinal: u64) -> u32 {
    catch_unwind(|| {
        let slot = match SESSIONS.lock() {
            Ok(sessions) => sessions.get(&token).cloned(),
            Err(_) => return UNRESOLVED,
        };
        let Some(slot) = slot else { return REFUSED };
        let Ok(mut state) = slot.lock() else {
            return UNRESOLVED;
        };
        match state.as_mut() {
            Some(state) => append_event(state, tag, ordinal),
            None => REFUSED,
        }
    })
    .unwrap_or(UNRESOLVED)
}

/// Release the duplicate; does not append, authorize, roll back, or recover.
/// After a successful close no in-flight or new call can write through this token.
#[unsafe(no_mangle)]
pub extern "C" fn orche_journal_close_v1(token: u64) -> u32 {
    catch_unwind(|| {
        let slot = {
            let mut sessions = SESSIONS.lock().unwrap_or_else(|err| err.into_inner());
            sessions.remove(&token)
        };
        let Some(slot) = slot else { return REFUSED };
        let mut state = slot.lock().unwrap_or_else(|err| err.into_inner());
        drop(state.take());
        OK
    })
    .unwrap_or(UNRESOLVED)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::hotship::{Event, frames::read_events};
    use std::{
        fs,
        io::{Seek, SeekFrom, Write},
        path::PathBuf,
    };

    #[cfg(unix)]
    use std::os::fd::AsRawFd;
    #[cfg(windows)]
    use std::os::windows::io::AsRawHandle;

    struct Fixture {
        file: File,
        path: PathBuf,
    }
    impl Fixture {
        fn new() -> Self {
            static NEXT_FIXTURE: AtomicU64 = AtomicU64::new(1);
            let suffix = NEXT_FIXTURE.fetch_add(1, Ordering::Relaxed);
            let path = std::env::temp_dir().join(format!(
                "orche-native-journal-{}-{suffix}",
                std::process::id()
            ));
            let file = fs::OpenOptions::new()
                .read(true)
                .write(true)
                .create_new(true)
                .open(&path)
                .unwrap();
            Self { file, path }
        }
        fn raw(&self) -> usize {
            #[cfg(unix)]
            return self.file.as_raw_fd() as usize;
            #[cfg(windows)]
            return self.file.as_raw_handle() as usize;
        }
        fn bytes(&self) -> Vec<u8> {
            fs::read(&self.path).unwrap()
        }
    }

    const OP: [u8; 32] = [0x37; 32];

    #[test]
    fn abi_records_one_stream_and_does_not_close_the_callers_handle() {
        let mut f = Fixture::new();
        let mut token = 0;
        assert_eq!(
            unsafe { orche_journal_begin_v1(f.raw(), &OP, &mut token) },
            OK
        );
        assert_ne!(token, 0);
        assert_eq!(orche_journal_append_v1(token, 0, 0), REFUSED);
        assert_eq!(orche_journal_append_v1(token, 3, 1), REFUSED);
        assert_eq!(orche_journal_append_v1(token, 1, 11), OK);
        assert_eq!(orche_journal_append_v1(token, 2, 11), OK);
        assert_eq!(orche_journal_append_v1(token, 3, 0), OK);
        assert_eq!(orche_journal_close_v1(token), OK);
        assert_eq!(orche_journal_close_v1(token), REFUSED);
        assert_eq!(orche_journal_append_v1(token, 4, 11), REFUSED);
        let decoded = read_events(f.bytes().as_slice(), OP).unwrap();
        assert_eq!(
            decoded,
            [
                Event::Begin,
                Event::Before(11),
                Event::After(11),
                Event::Commit
            ]
        );
        assert_eq!(f.file.seek(SeekFrom::End(0)).unwrap(), 76);
    }

    #[test]
    fn abi_refuses_before_writing_and_leaves_unrelated_tokens_separate() {
        let a = Fixture::new();
        let mut b = Fixture::new();
        let mut id = 0;
        assert_eq!(
            unsafe { orche_journal_begin_v1(usize::MAX, &OP, &mut id) },
            REFUSED
        );
        assert_eq!(
            unsafe { orche_journal_begin_v1(a.raw(), &[0; 32], &mut id) },
            REFUSED
        );
        assert_eq!(
            unsafe { orche_journal_begin_v1(a.raw(), &OP, std::ptr::null_mut()) },
            REFUSED
        );
        assert_eq!(id, 0);
        assert!(a.bytes().is_empty());
        b.file.write_all(b"existing").unwrap();
        assert_eq!(
            unsafe { orche_journal_begin_v1(b.raw(), &OP, &mut id) },
            REFUSED
        );
        assert_eq!(b.bytes(), b"existing");
        assert_eq!(id, 0);
        let c = Fixture::new();
        let mut later = 0;
        assert_eq!(unsafe { orche_journal_begin_v1(a.raw(), &OP, &mut id) }, OK);
        assert_eq!(
            unsafe { orche_journal_begin_v1(c.raw(), &[7; 32], &mut later) },
            OK
        );
        assert_ne!(later, id);
        assert_eq!(orche_journal_close_v1(id), OK);
        assert_eq!(orche_journal_append_v1(id, 1, 9), REFUSED);
        assert_eq!(orche_journal_append_v1(later, 1, 3), OK);
        assert_eq!(orche_journal_close_v1(later), OK);
        assert_eq!(
            read_events(a.bytes().as_slice(), OP).unwrap(),
            [Event::Begin]
        );
        assert_eq!(
            read_events(c.bytes().as_slice(), [7; 32]).unwrap(),
            [Event::Begin, Event::Before(3)]
        );
    }

    #[test]
    fn admitted_commit_sync_error_is_uncertain_and_permanently_poisoned() {
        use crate::hotship::frames::DurableWrite;
        struct Sink {
            bytes: Vec<u8>,
        }
        impl Write for Sink {
            fn write(&mut self, bytes: &[u8]) -> std::io::Result<usize> {
                self.bytes.extend_from_slice(bytes);
                Ok(bytes.len())
            }
            fn flush(&mut self) -> std::io::Result<()> {
                Ok(())
            }
        }
        impl DurableWrite for Sink {
            fn sync_record(&mut self) -> std::io::Result<()> {
                Err(std::io::Error::other("fixture sync acknowledgement lost"))
            }
        }
        let mut cut = Session {
            sink: Sink { bytes: Vec::new() },
            uncertain: false,
        };
        assert_eq!(append_event(&mut cut, 3, 0), UNRESOLVED);
        assert_eq!(cut.sink.bytes, [3, 0, 0, 0, 0, 0, 0, 0, 0]);
        assert_eq!(append_event(&mut cut, 4, 0), UNRESOLVED);
        assert_eq!(cut.sink.bytes.len(), 9);
    }
}
