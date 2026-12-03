include!("support/protocol_cases.rs");

fn matcher_command(serial: bool) -> Command {
    let mut command = Command::new(env!("CARGO_BIN_EXE_orche-publication-match"));
    if serial {
        command.arg("--serial");
    }
    command
}
