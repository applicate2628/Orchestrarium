use std::io::{self, Write};
use std::process::ExitCode;

#[cfg(feature = "publication-cli")]
#[allow(dead_code)]
#[path = "../../publication-match/src/lib.rs"]
mod publication_engine;
#[cfg(feature = "publication-cli")]
#[path = "../../publication-match/src/protocol.rs"]
mod publication_protocol;

const PAYLOAD: &[u8] = include_bytes!(env!("ORCHE_REMINDER_PAYLOAD"));

fn emit(mut output: impl Write) {
    let _ = output.write_all(PAYLOAD).and_then(|()| output.flush());
}

fn main() -> ExitCode {
    let mut args = std::env::args_os().skip(1);
    let operation = args.next();
    #[cfg(feature = "publication-cli")]
    if operation.as_deref() == Some(std::ffi::OsStr::new("publication-match")) {
        let serial = match args.next().as_deref() {
            None => false,
            Some(flag) if flag == std::ffi::OsStr::new("--serial") && args.next().is_none() => true,
            _ => {
                let _ = writeln!(io::stderr().lock(), "expected publication-match [--serial]");
                return ExitCode::from(2);
            }
        };
        return match publication_protocol::run(serial) {
            Ok(()) => ExitCode::SUCCESS,
            Err(error) => {
                let _ = writeln!(io::stderr().lock(), "Error: {error:?}");
                ExitCode::FAILURE
            }
        };
    }
    if operation.as_deref() != Some(std::ffi::OsStr::new("mcp-usage-reminder"))
        || args.next().is_some()
    {
        let _ = writeln!(io::stderr().lock(), "expected mcp-usage-reminder");
        return ExitCode::from(2);
    }
    emit(io::stdout().lock());
    ExitCode::SUCCESS
}

#[cfg(test)]
mod tests {
    use super::*;

    #[derive(Default)]
    struct Output {
        bytes: Vec<u8>,
        fail_write: bool,
        fail_flush: bool,
        flushed: bool,
    }

    impl Write for Output {
        fn write(&mut self, bytes: &[u8]) -> io::Result<usize> {
            if self.fail_write && !self.bytes.is_empty() {
                return Err(io::Error::from(io::ErrorKind::BrokenPipe));
            }
            let size = bytes.len().min(7);
            self.bytes.extend_from_slice(&bytes[..size]);
            Ok(size)
        }

        fn flush(&mut self) -> io::Result<()> {
            self.flushed = true;
            if self.fail_flush {
                return Err(io::Error::from(io::ErrorKind::BrokenPipe));
            }
            Ok(())
        }
    }

    #[test]
    fn short_writes_are_completed() {
        let mut output = Output::default();
        emit(&mut output);
        assert_eq!(output.bytes, PAYLOAD);
        assert!(output.flushed);
    }

    #[test]
    fn partial_output_and_failed_flush_are_fail_open() {
        let mut partial = Output {
            fail_write: true,
            ..Output::default()
        };
        emit(&mut partial);
        assert_eq!(partial.bytes, &PAYLOAD[..PAYLOAD.len().min(7)]);
        assert!(!partial.flushed);

        let mut failed_flush = Output {
            fail_flush: true,
            ..Output::default()
        };
        emit(&mut failed_flush);
        assert_eq!(failed_flush.bytes, PAYLOAD);
        assert!(failed_flush.flushed);
    }
}
