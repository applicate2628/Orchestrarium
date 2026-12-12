//! Versioned event encoding for an installer-owned, selected Hot Ship operation.
//!
//! The caller owns an ordinary, create-only file in the admitted namespace, its
//! single writer, an operation binding, and a restart-readable parent directory.
//! Sync here covers file data and metadata, not publication of the directory entry
//! or the target's filesystem effects. Frames alone never authorize recovery.

use super::Event;
use std::fs::File;
use std::io::{self, Read, Seek, Write};

const MAGIC: [u8; 8] = *b"ORCHEHS\x02";
const HEADER: usize = MAGIC.len() + 32;
const WIDTH: usize = 9;

/// Indicate whether the entire stream was readable with the expected identity.
#[derive(Debug)]
pub enum JournalReadError {
    /// The bytes are for a different operation or unsupported version.
    Unbound,
    /// The stream ends in a partial header or event; no prefix is returned.
    Torn,
    /// A complete frame is not canonical, or the required begin is invalid.
    Malformed,
    /// Not evidence of absence.
    Io(io::Error),
}

pub(super) trait DurableWrite: Write {
    fn sync_record(&mut self) -> io::Result<()>;
}

impl DurableWrite for &mut File {
    fn sync_record(&mut self) -> io::Result<()> {
        self.sync_all()
    }
}

#[cfg(all(any(unix, windows), feature = "hotship-journal-module"))]
impl DurableWrite for File {
    fn sync_record(&mut self) -> io::Result<()> {
        self.sync_all()
    }
}

pub(super) struct Session<W> {
    pub(super) sink: W,
    pub(super) uncertain: bool,
}

impl<W: DurableWrite> Session<W> {
    pub(super) fn record(&mut self, bytes: &[u8]) -> io::Result<()> {
        if self.uncertain {
            return Err(io::Error::other("journal write outcome is unresolved"));
        }
        self.uncertain = true;
        self.sink.write_all(bytes)?;
        self.sink.sync_record()?;
        self.uncertain = false;
        Ok(())
    }
}

/// Append events to the file already created by the unique installer writer.
///
/// This does not open paths, acquire the installer lease, or repair an old
/// journal. After any write or sync error an effect may exist on disk; another
/// append from the same session is prohibited until the caller reconciles it.
pub struct JournalWriter<'a>(Session<&'a mut File>);

impl<'a> JournalWriter<'a> {
    /// Write and sync the version, trusted operation binding, and Begin record.
    pub fn begin(file: &'a mut File, operation: [u8; 32]) -> io::Result<Self> {
        let start = prepare_begin(file, operation)?;
        let mut state = Session { sink: file, uncertain: false };
        state.record(&start)?;
        Ok(Self(state))
    }

    /// Write and sync one event supplied by the installer owner.
    ///
    /// The caller issues Commit only after independently verifying its writes
    /// and both receipts. The byte protocol does not validate their semantics.
    pub fn append(&mut self, event: Event) -> io::Result<()> {
        use Event::*;
        let (tag, index) = match event {
            Begin => return Err(io::Error::new(io::ErrorKind::InvalidInput, "journal already began")),
            Before(i) => (1, i),
            After(i) => (2, i),
            Commit => (3, 0),
            BeforeRetire(i) => (4, i),
            AfterRetire(i) => (5, i),
        };
        let ordinal = u64::try_from(index)
            .map_err(|_| io::Error::new(io::ErrorKind::InvalidInput, "journal index is not representable"))?;
        self.0.record(&event_frame(tag, ordinal)?)
    }
}

pub(super) fn prepare_begin(file: &mut File, operation: [u8; 32]) -> io::Result<[u8; HEADER + WIDTH]> {
    if operation == [0; 32] {
        return Err(io::Error::new(io::ErrorKind::InvalidInput, "operation binding absent"));
    }
    let metadata = file.metadata()?;
    if !metadata.is_file() {
        return Err(io::Error::new(io::ErrorKind::InvalidInput, "journal is not a regular file"));
    }
    if metadata.len() != 0 {
        return Err(io::Error::new(io::ErrorKind::AlreadyExists, "journal is not a new file"));
    }
    file.rewind()?;
    let mut start = [0; HEADER + WIDTH];
    start[..MAGIC.len()].copy_from_slice(&MAGIC);
    start[MAGIC.len()..HEADER].copy_from_slice(&operation);
    // Begin has tag and payload zero.
    Ok(start)
}

pub(super) fn event_frame(tag: u32, ordinal: u64) -> io::Result<[u8; WIDTH]> {
    if !matches!(tag, 1..=5) || (tag == 3 && ordinal != 0) || usize::try_from(ordinal).is_err() {
        return Err(io::Error::new(io::ErrorKind::InvalidInput, "invalid journal event"));
    }
    let mut frame = [0; WIDTH];
    frame[0] = tag as u8;
    frame[1..].copy_from_slice(&ordinal.to_le_bytes());
    Ok(frame)
}

fn required(reader: &mut impl Read, bytes: &mut [u8]) -> Result<(), JournalReadError> {
    reader.read_exact(bytes).map_err(|err| {
        if err.kind() == io::ErrorKind::UnexpectedEof {
            JournalReadError::Torn
        } else {
            JournalReadError::Io(err)
        }
    })
}

/// Decode all events from an independently bound, coherent file observation.
/// A valid stream is only data for the separate layout/state observer, never
/// proof that a commit was acknowledged or that a path can be replaced.
pub fn read_events(mut reader: impl Read, operation: [u8; 32]) -> Result<Vec<Event>, JournalReadError> {
    if operation == [0; 32] {
        return Err(JournalReadError::Unbound);
    }
    let mut header = [0; HEADER];
    required(&mut reader, &mut header)?;
    if header[..MAGIC.len()] != MAGIC || header[MAGIC.len()..] != operation {
        return Err(JournalReadError::Unbound);
    }
    let mut frame = [0; WIDTH];
    required(&mut reader, &mut frame)?;
    if frame != [0; WIDTH] {
        return Err(JournalReadError::Malformed);
    }
    let mut events = vec![Event::Begin];
    loop {
        match reader.read(&mut frame[..1]) {
            Ok(0) => return Ok(events),
            Ok(_) => {},
            Err(err) if err.kind() == io::ErrorKind::Interrupted => continue,
            Err(err) => return Err(JournalReadError::Io(err)),
        }
        required(&mut reader, &mut frame[1..])?;
        let ordinal = u64::from_le_bytes(frame[1..].try_into().expect("fixed frame width"));
        let index = usize::try_from(ordinal).map_err(|_| JournalReadError::Malformed)?;
        let event = match frame[0] {
            1 => Event::Before(index),
            2 => Event::After(index),
            3 if ordinal == 0 => Event::Commit,
            4 => Event::BeforeRetire(index),
            5 => Event::AfterRetire(index),
            _ => return Err(JournalReadError::Malformed),
        };
        events.push(event);
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[derive(Default)]
    struct Faulty {
        bytes: Vec<u8>,
        remaining: Option<usize>,
        sync_error: bool,
        syncs: usize,
    }

    impl Write for Faulty {
        fn write(&mut self, data: &[u8]) -> io::Result<usize> {
            let count = self.remaining.map_or(data.len(), |n| n.min(data.len()));
            if count == 0 {
                return Err(io::Error::other("fixture partial write"));
            }
            self.bytes.extend_from_slice(&data[..count]);
            self.remaining = self.remaining.map(|n| n - count);
            Ok(count)
        }

        fn flush(&mut self) -> io::Result<()> {
            Ok(())
        }
    }

    impl DurableWrite for Faulty {
        fn sync_record(&mut self) -> io::Result<()> {
            self.syncs += 1;
            if self.sync_error {
                Err(io::Error::other("fixture sync failed after the write"))
            } else {
                Ok(())
            }
        }
    }

    #[test]
    fn partial_write_never_permits_a_follow_up_append() {
        let mut state = Session {
            sink: Faulty { remaining: Some(3), ..Faulty::default() },
            uncertain: false,
        };
        assert!(state.record(&[1; WIDTH]).is_err());
        assert_eq!(state.sink.bytes, [1; 3]);
        assert_eq!(state.sink.syncs, 0);
        state.sink.remaining = None;
        assert!(state.record(&[2; WIDTH]).is_err());
        assert_eq!(state.sink.bytes, [1; 3]);
    }

    #[test]
    fn failed_sync_cannot_be_retried_as_another_event() {
        let mut state = Session {
            sink: Faulty { sync_error: true, ..Faulty::default() },
            uncertain: false,
        };
        assert!(state.record(&[1; WIDTH]).is_err());
        assert_eq!(state.sink.bytes, [1; WIDTH]);
        assert_eq!(state.sink.syncs, 1);
        state.sink.sync_error = false;
        assert!(state.record(&[2; WIDTH]).is_err());
        assert_eq!(state.sink.bytes, [1; WIDTH]);
        assert_eq!(state.sink.syncs, 1);
    }
}
