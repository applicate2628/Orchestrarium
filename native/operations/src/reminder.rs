use std::io::{self, Write};

const PAYLOAD: &[u8] = include_bytes!(env!("ORCHE_REMINDER_PAYLOAD"));

pub(super) fn emit() -> io::Result<()> {
    let stdout = io::stdout();
    emit_to(stdout.lock(), is_pipe(&stdout))
}

fn is_pipe(stdout: &io::Stdout) -> bool {
    use std::os::windows::io::AsRawHandle;
    use windows_sys::Win32::{
        Foundation::INVALID_HANDLE_VALUE,
        Storage::FileSystem::{FILE_TYPE_PIPE, GetFileType},
    };

    let handle = stdout.as_raw_handle();
    if handle.is_null() || handle == INVALID_HANDLE_VALUE {
        return false;
    }
    // SAFETY: query only the borrowed process handle, without taking ownership.
    unsafe { GetFileType(handle) == FILE_TYPE_PIPE }
}

fn emit_to(mut output: impl Write, pipe: bool) -> io::Result<()> {
    let write = output.write_all(PAYLOAD);
    if !pipe {
        // Ordinary or unidentified output remains advisory. No forced flush.
        return Ok(());
    }
    // Rust's line writer can send the buffered event at its newline, before
    // flush. Only a disconnected reader is benign during pipe settlement.
    match write.and_then(|()| output.flush()) {
        Err(error) if error.kind() == io::ErrorKind::BrokenPipe => Ok(()),
        result => result,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::ErrorKind::{BrokenPipe, InvalidInput, Other};

    #[derive(Default)]
    struct Output {
        bytes: Vec<u8>,
        after_first: Option<io::ErrorKind>,
        flush_error: Option<io::ErrorKind>,
        writes: usize,
        flushes: usize,
    }

    impl Write for Output {
        fn write(&mut self, bytes: &[u8]) -> io::Result<usize> {
            self.writes += 1;
            if self.writes > 1
                && let Some(error) = self.after_first
            {
                return Err(error.into());
            }
            let size = bytes.len().min(7);
            self.bytes.extend_from_slice(&bytes[..size]);
            Ok(size)
        }

        fn flush(&mut self) -> io::Result<()> {
            self.flushes += 1;
            self.flush_error.map_or(Ok(()), |error| Err(error.into()))
        }
    }

    #[test]
    fn short_pipe_writes_are_completed() {
        let mut output = Output::default();
        emit_to(&mut output, true).unwrap();
        assert_eq!(output.bytes, PAYLOAD);
        assert_eq!(output.flushes, 1);
    }

    #[test]
    fn ordinary_or_unknown_output_is_not_settled() {
        for after_first in [None, Some(Other)] {
            let mut output = Output {
                after_first,
                flush_error: Some(InvalidInput),
                ..Output::default()
            };
            emit_to(&mut output, false).unwrap();
            assert_eq!(output.flushes, 0);
            if after_first.is_none() {
                assert_eq!(output.bytes, PAYLOAD);
            }
        }
    }

    #[test]
    fn partial_pipe_write_only_absorbs_disconnection() {
        for error in [BrokenPipe, Other, InvalidInput] {
            let mut output = Output {
                after_first: Some(error),
                ..Output::default()
            };
            let result = emit_to(&mut output, true);
            assert_eq!(output.bytes, &PAYLOAD[..7]);
            assert_eq!((output.writes, output.flushes), (2, 0));
            if error == BrokenPipe {
                result.unwrap();
            } else {
                assert_eq!(result.unwrap_err().kind(), error);
            }
        }
    }

    #[test]
    fn pipe_flush_only_absorbs_disconnection() {
        for error in [BrokenPipe, Other, InvalidInput] {
            let mut output = Output {
                flush_error: Some(error),
                ..Output::default()
            };
            let result = emit_to(&mut output, true);
            assert_eq!(output.bytes, PAYLOAD);
            assert_eq!(output.flushes, 1);
            if error == BrokenPipe {
                result.unwrap();
            } else {
                assert_eq!(result.unwrap_err().kind(), error);
            }
        }
    }
}
