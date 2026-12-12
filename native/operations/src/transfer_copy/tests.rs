use super::*;

#[test]
fn destination_is_one_ordinary_unreserved_leaf() {
    for name in ["file", "copy-2026", "получатель"] {
        assert!(validate_destination(OsStr::new(name)).is_ok());
    }
    for name in [
        "",
        ".",
        "..",
        r"..\sibling",
        r"C:\raw",
        "a/b",
        r"a\b",
        "named:stream",
        "trailing ",
        "trailing.",
        STAGE_LEAF,
        ".ORCHE-COPY-STAGE-V1",
    ] {
        assert!(validate_destination(OsStr::new(name)).is_err(), "{name}");
    }
}

fn probe(message: &str) {
    println!("ORCHE_COPY {message}");
    io::stdout().flush().unwrap();
}

fn pause(message: &str) -> bool {
    probe(message);
    let mut reply = String::new();
    !matches!(io::stdin().read_line(&mut reply), Ok(0) | Err(_)) && reply.trim_end() == "advance"
}

fn fixture_dir(var: &str, leaf: &str) -> PathBuf {
    let dir = PathBuf::from(std::env::var_os(var).expect("native copy fixture path"));
    assert_eq!(dir.file_name(), Some(OsStr::new(leaf)));
    let case = dir.parent().expect("fixture case");
    assert!(
        case.file_name()
            .unwrap()
            .to_string_lossy()
            .starts_with("case-")
    );
    let fixture = case.parent().expect("fixture root");
    assert!(
        fixture
            .file_name()
            .unwrap()
            .to_string_lossy()
            .starts_with("orche-copy-fixture-")
    );
    assert!(dir.is_dir());
    dir
}

#[test]
#[ignore = "child of the explicit two-volume native copy fixture; not a distributed command"]
fn native_copy_child() {
    let source = fixture_dir("ORCHE_COPY_TEST_SOURCE", "original");
    let store = fixture_dir("ORCHE_COPY_TEST_STORE", "owner");
    let receiver = fixture_dir("ORCHE_COPY_TEST_RECEIVER", "receiver");
    let mode = std::env::var("ORCHE_COPY_TEST_MODE").expect("fixture mode");
    let destination = std::env::var_os("ORCHE_COPY_TEST_LEAF").expect("fixture destination name");
    // SAFETY: only the isolated fixture runner creates and uses these three ordinary
    // directories. The orchestrating test retains its private access throughout.
    let (source, receiver, store) = unsafe {
        (
            MappedStageDirectory::bind(&source).unwrap(),
            MappedStageDirectory::bind(&receiver).unwrap(),
            MappedStageDirectory::bind(&store).unwrap(),
        )
    };
    let result = match mode.as_str() {
        "start" | "resume" => copy_private_tree(
            &source,
            &receiver,
            &store,
            &destination,
            if mode == "start" {
                CopyMode::Start
            } else {
                CopyMode::Resume
            },
        ),
        "cut-write" | "cut-rename" | "late-occupied" | "fail-receipt" | "resume-guarded" => {
            if mode == "fail-receipt" {
                journal::fail_receipt_write_once();
            }
            let mut written = 0;
            copy_with_observer(
                &source,
                &receiver,
                &store,
                &destination,
                if mode == "resume-guarded" {
                    CopyMode::Resume
                } else {
                    CopyMode::Start
                },
                |phase, path| {
                    match phase {
                        Phase::BeforeFileCreate => probe(&format!(
                            "write {}",
                            path.file_name().unwrap().to_string_lossy()
                        )),
                        Phase::BeforePublish => probe("rename-request"),
                        _ => (),
                    }
                    match (mode.as_str(), phase) {
                        ("cut-write", Phase::AfterFirstFile) => pause("first-recorded"),
                        ("cut-write", Phase::AfterStagedWriteBeforeRecord) => {
                            written += 1;
                            written != 2 || pause("write-gap")
                        }
                        ("cut-rename" | "late-occupied", Phase::BeforePublish) => {
                            pause("ready-to-rename")
                        }
                        ("cut-rename", Phase::AfterPublish) => pause("renamed"),
                        ("resume-guarded", Phase::BeforePublish) => pause("recovered-stage"),
                        _ => true,
                    }
                },
            )
        }
        _ => panic!("unsupported fixture mode"),
    };
    probe(&format!("outcome {result:?}"));
}
