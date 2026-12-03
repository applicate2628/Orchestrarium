use std::io;
use std::process::Command;

const PAYLOAD: &[u8] = include_bytes!(env!("ORCHE_REMINDER_PAYLOAD"));

fn reminder() -> Command {
    let mut cmd = Command::new(env!("CARGO_BIN_EXE_orche-native"));
    cmd.arg("mcp-usage-reminder");
    cmd
}

#[test]
fn emits_payload_on_an_ordinary_pipe() -> io::Result<()> {
    let output = reminder().output()?;
    assert_eq!(output.status.code(), Some(0));
    assert_eq!(output.stdout, PAYLOAD);
    assert!(output.stderr.is_empty());
    Ok(())
}

#[test]
fn succeeds_when_the_stdout_reader_is_already_closed() -> io::Result<()> {
    let (reader, writer) = io::pipe()?;
    drop(reader);
    let output = reminder().stdout(writer).output()?;
    assert_eq!(output.status.code(), Some(0));
    assert!(output.stderr.is_empty());
    Ok(())
}
