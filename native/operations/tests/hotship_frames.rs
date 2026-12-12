//! Selected Hot Ship journal byte contract. Ordinary files only; no installer writes.
use orche_native_operations::hotship::frames::{JournalReadError, JournalWriter, read_events};
use orche_native_operations::hotship::Event;
use std::fs::OpenOptions;
use std::io::{self, Cursor, Seek, SeekFrom, Write};
use std::path::PathBuf;

const PROOF: [u8; 32] = [9; 32];

fn arena() -> PathBuf {
    let name = format!("orche-journal-tests-{}", std::process::id());
    let p = std::env::temp_dir().join(name);
    // Each test gets a different create-only path within the caller's private scratch.
    std::fs::create_dir_all(&p).unwrap();
    p
}

fn fixture(name: &str, events: &[Event]) -> Vec<u8> {
    let p = arena().join(name);
    let mut file = OpenOptions::new().read(true).write(true).create_new(true).open(&p).unwrap();
    {
        let mut writer = JournalWriter::begin(&mut file, PROOF).unwrap();
        for &event in events {
            writer.append(event).unwrap();
        }
    }
    drop(file);
    std::fs::read(p).unwrap()
}

#[test]
fn native_file_round_trip_and_no_silent_commit() {
    let pending = fixture("pending.bin", &[Event::Before(0), Event::After(0)]);
    assert_eq!(read_events(Cursor::new(&pending), PROOF).unwrap(),
               [Event::Begin, Event::Before(0), Event::After(0)]);
    let complete = fixture("done.bin", &[Event::Before(0), Event::After(0), Event::Before(1),
        Event::After(1), Event::Commit, Event::BeforeRetire(0), Event::AfterRetire(0)]);
    let decoded = read_events(Cursor::new(&complete), PROOF).unwrap();
    assert_eq!(decoded[5], Event::Commit);
    assert_eq!(decoded.last(), Some(&Event::AfterRetire(0)));
}

#[test]
fn other_operation_is_unbound() {
    let bytes = fixture("other-proof.bin", &[Event::Commit]);
    assert!(matches!(read_events(Cursor::new(&bytes), [10; 32]), Err(JournalReadError::Unbound)));
    assert!(matches!(read_events(Cursor::new(&bytes), [0; 32]), Err(JournalReadError::Unbound)));
}

#[test]
fn a_torn_tail_or_noncanonical_commit_cannot_return_a_prefix() {
    let bytes = fixture("torn.bin", &[Event::Before(0), Event::Commit]);
    for cut in 1..9 {
        let stopped = &bytes[..bytes.len() - cut];
        assert!(matches!(read_events(Cursor::new(stopped), PROOF), Err(JournalReadError::Torn)));
    }
    let mut wrong = bytes;
    *wrong.last_mut().unwrap() = 1;
    assert!(matches!(read_events(Cursor::new(&wrong), PROOF), Err(JournalReadError::Malformed)));
}

#[test]
fn writers_never_adopt_nonempty_destination_or_add_a_second_begin() {
    let p = arena().join("existing.bin");
    let mut f = OpenOptions::new().read(true).write(true).create_new(true).open(&p).unwrap();
    f.write_all(b"other operation data").unwrap();
    assert_eq!(JournalWriter::begin(&mut f, PROOF).err().unwrap().kind(), io::ErrorKind::AlreadyExists);
    assert_eq!(std::fs::read(p).unwrap(), b"other operation data");
    let p = arena().join("begin.bin");
    let mut f = OpenOptions::new().read(true).write(true).create_new(true).open(&p).unwrap();
    f.seek(SeekFrom::Start(7)).unwrap();
    {
        let mut writer = JournalWriter::begin(&mut f, PROOF).unwrap();
        assert_eq!(writer.append(Event::Begin).unwrap_err().kind(), io::ErrorKind::InvalidInput);
        writer.append(Event::Before(0)).unwrap();
    }
    let data = std::fs::read(p).unwrap();
    assert_eq!(read_events(Cursor::new(&data), PROOF).unwrap(), [Event::Begin, Event::Before(0)]);
}
