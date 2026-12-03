include!("../../publication-match/tests/support/protocol_cases.rs");

fn matcher_command(serial: bool) -> Command {
    let mut command = Command::new(env!("CARGO_BIN_EXE_orche-native"));
    command.arg("publication-match");
    if serial {
        command.arg("--serial");
    }
    command
}

#[test]
fn invalid_dispatch_does_not_emit_a_protocol_or_reminder() {
    for args in [
        &[][..],
        &["unknown"],
        &["mcp-usage-reminder", "extra"],
        &["publication-match", "--bogus"],
        &["publication-match", "--serial", "extra"],
    ] {
        let out = Command::new(env!("CARGO_BIN_EXE_orche-native"))
            .args(args)
            .output()
            .unwrap();
        assert_eq!(out.status.code(), Some(2), "{args:?}");
        assert!(out.stdout.is_empty(), "{args:?}");
        assert!(!out.stderr.is_empty(), "{args:?}");
    }
}
