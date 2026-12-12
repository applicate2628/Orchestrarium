//! Journal for the isolated, ordinary NTFS transfer profile.
//! The caller owns a trusted operation directory outside either transferred tree.
//! A destination, CLI path, timestamp, file content, or handle number cannot confer ownership.
//! This protocol does not authorize removal and does not claim reboot/power-loss durability.
use super::*;
use std::io::{BufRead, BufReader};
use std::os::windows::ffi::OsStringExt;
use std::path::Component;

fn checksum(data: &[u8]) -> Outcome<String> {
    let mut hasher = gix_hash::hasher(gix_hash::Kind::Sha256);
    hasher.update(data);
    hasher
        .try_finalize()
        .map(|id| id.to_string())
        .map_err(|_| Stop::IntegrityBackend)
}
fn generation(file: &File) -> Outcome<String> {
    Ok(format!(
        "{}@{}",
        id_for(file)?.1,
        file.metadata()?.creation_time()
    ))
}

fn hex(s: &str, len: usize) -> bool {
    s.len() == len
        && s.bytes()
            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
}
fn valid_generation(s: &str) -> bool {
    s.split_once('@')
        .and_then(|(id, t)| id.split_once(':').map(|(volume, id)| (volume, id, t)))
        .is_some_and(|(volume, id, t)| {
            volume.parse::<u64>().is_ok() && hex(id, 32) && t.parse::<u64>().is_ok()
        })
}
fn encode_relative(p: &Path) -> String {
    p.as_os_str()
        .encode_wide()
        .map(|w| format!("{w:04x}"))
        .collect()
}
fn decode_relative(encoded: &str) -> Outcome<PathBuf> {
    if encoded.is_empty() || encoded.len() % 4 != 0 || !hex(encoded, encoded.len()) {
        return Err(Stop::JournalMalformed);
    }
    let raw = (0..encoded.len())
        .step_by(4)
        .map(|i| u16::from_str_radix(&encoded[i..i + 4], 16).map_err(|_| Stop::JournalMalformed))
        .collect::<Outcome<Vec<_>>>()?;
    let parsed = PathBuf::from(std::ffi::OsString::from_wide(&raw));
    let mut path = PathBuf::new();
    for c in parsed.components() {
        let Component::Normal(name) = c else {
            return Err(Stop::JournalMalformed);
        };
        path.push(name);
    }
    if path.as_os_str().is_empty() || encode_relative(&path) != encoded {
        return Err(Stop::JournalMalformed);
    }
    Ok(path)
}

// The release projection contains every ordinary member by relative UTF-8 path,
// kind and file digest. Placement-dependent inode, volume and timestamps stay
// in the existing journal binding and are not part of the cross-volume proof.
fn release_member_name(path: &Path) -> Outcome<String> {
    let mut out = String::new();
    for part in path.components() {
        let Component::Normal(name) = part else {
            return Err(Stop::Unsupported);
        };
        if !out.is_empty() {
            out.push('/');
        }
        out.push_str(name.to_str().ok_or(Stop::Unsupported)?);
    }
    Ok(out)
}

fn source_seal(
    origin: &mut BTreeMap<PathBuf, Held>,
    approved_release_bytes: Option<&[u8; 32]>,
) -> Outcome<String> {
    let mut h = gix_hash::hasher(gix_hash::Kind::Sha256);
    let domain = b"ORCHE source manifest 1";
    h.update(&(domain.len() as u64).to_le_bytes());
    h.update(domain);
    h.update(&(origin.len() as u64).to_le_bytes());
    let mut release = approved_release_bytes.map(|_| Vec::with_capacity(origin.len()));
    let mut piece = [0; 64 * 1024];
    for (name, entry) in origin {
        let path = encode_relative(name);
        let id = generation(&entry.handle)?;
        for field in [path.as_bytes(), id.as_bytes()] {
            h.update(&(field.len() as u64).to_le_bytes());
            h.update(field);
        }
        h.update(&[u8::from(entry.sig.dir)]);
        let mut content =
            (release.is_some() && !entry.sig.dir).then(|| gix_hash::hasher(gix_hash::Kind::Sha256));
        if !entry.sig.dir {
            let metadata = entry.handle.metadata()?;
            h.update(&metadata.last_write_time().to_le_bytes());
            h.update(&metadata.len().to_le_bytes());
            entry.handle.seek(SeekFrom::Start(0))?;
            let mut remaining = metadata.len();
            while remaining != 0 {
                let n = remaining.min(piece.len() as u64) as usize;
                entry.handle.read_exact(&mut piece[..n])?;
                h.update(&piece[..n]);
                if let Some(content) = &mut content {
                    content.update(&piece[..n]);
                }
                remaining -= n as u64;
            }
            if entry.handle.read(&mut piece[..1])? != 0 {
                return Err(Stop::SourceChanged);
            }
        }
        if let Some(release) = &mut release {
            if !name.as_os_str().is_empty() {
                let file = content
                    .map(|x| x.try_finalize())
                    .transpose()
                    .map_err(|_| Stop::IntegrityBackend)?;
                release.push((release_member_name(name)?, file));
            }
        }
    }
    if let (Some(mut members), Some(expected)) = (release, approved_release_bytes) {
        members.sort_unstable_by(|left, right| left.0.cmp(&right.0));
        // Only stock bundle material can consume this copy-specific admission.
        for needed in [
            "bundle.json",
            "launch.py",
            "app/install.py",
            "python/python.exe",
            "native/orche-retained-copy.dll",
            "native/RETAINED-COPY-NOTICES.txt",
        ] {
            if !members
                .iter()
                .any(|(path, bytes)| path == needed && bytes.is_some())
            {
                return Err(Stop::Unsupported);
            }
        }
        let mut content = gix_hash::hasher(gix_hash::Kind::Sha256);
        content.update(b"ORCHE ordinary release bytes v1\0");
        content.update(&(members.len() as u64).to_le_bytes());
        for (path, file) in members {
            content.update(&(path.len() as u64).to_le_bytes());
            content.update(path.as_bytes());
            if let Some(file) = file {
                content.update(b"f");
                content.update(file.as_bytes());
            } else {
                content.update(b"d");
            }
        }
        if content
            .try_finalize()
            .map_err(|_| Stop::IntegrityBackend)?
            .as_bytes()
            != expected
        {
            return Err(Stop::SourceChanged);
        }
    }
    h.try_finalize()
        .map(|id| id.to_string())
        .map_err(|_| Stop::IntegrityBackend)
}

#[derive(Clone, Copy, PartialEq, Eq, Default)]
enum Progress {
    #[default]
    Copying,
    Ready,
    Observed,
}
struct Binding {
    store: String,
    journal: String,
    receiver: String,
    source: String,
    destination: String,
}
struct Member {
    generation: String,
    accepted: bool,
}
#[derive(Default)]
struct State {
    operation: Option<Binding>,
    stage: Option<String>,
    members: BTreeMap<PathBuf, Member>,
    progress: Progress,
}
impl State {
    fn record(&mut self, body: &str) -> Outcome<()> {
        match body.split(' ').collect::<Vec<_>>().as_slice() {
            [
                "orche-native-copy/1",
                store,
                journal,
                receiver,
                source,
                destination,
            ] if self.operation.is_none()
                && [*store, *journal, *receiver]
                    .into_iter()
                    .all(valid_generation)
                && hex(source, 64) =>
            {
                let leaf = decode_relative(destination)?;
                validate_destination(leaf.as_os_str()).map_err(|_| Stop::JournalMalformed)?;
                self.operation = Some(Binding {
                    store: (*store).into(),
                    journal: (*journal).into(),
                    receiver: (*receiver).into(),
                    source: (*source).into(),
                    destination: (*destination).into(),
                });
            }
            ["stage", id]
                if self.operation.is_some() && self.stage.is_none() && valid_generation(id) =>
            {
                self.stage = Some((*id).into());
            }
            ["pending", path, id]
                if self.stage.is_some()
                    && self.progress == Progress::Copying
                    && valid_generation(id) =>
            {
                let path = decode_relative(path)?;
                let std::collections::btree_map::Entry::Vacant(slot) = self.members.entry(path)
                else {
                    return Err(Stop::JournalMalformed);
                };
                slot.insert(Member {
                    generation: (*id).into(),
                    accepted: false,
                });
            }
            ["accepted", path] if self.progress == Progress::Copying => {
                let name = decode_relative(path)?;
                let m = self
                    .members
                    .get_mut(&name)
                    .filter(|m| !m.accepted)
                    .ok_or(Stop::JournalMalformed)?;
                m.accepted = true;
            }
            ["ready"]
                if self.stage.is_some()
                    && self.progress == Progress::Copying
                    && self.members.values().all(|m| m.accepted) =>
            {
                self.progress = Progress::Ready;
            }
            ["observed"] if self.progress == Progress::Ready => self.progress = Progress::Observed,
            _ => return Err(Stop::JournalMalformed),
        }
        Ok(())
    }
}

#[cfg(test)]
std::thread_local!(static FAIL_RECEIPT_WRITE: std::cell::Cell<bool> = const { std::cell::Cell::new(false) });

#[cfg(test)]
pub(super) fn fail_receipt_write_once() {
    FAIL_RECEIPT_WRITE.with(|flag| flag.set(true));
}

pub(super) struct Journal {
    _store: File,
    file: File,
    state: State,
}
impl Journal {
    fn open(c: &Case, fresh: bool) -> Outcome<Self> {
        // Only this trusted, caller-controlled operation anchor can issue state.
        // On restart, the journal and this anchor must be the same generations.
        let root = &c.store;
        let store = c.holds[2].try_clone()?;
        if !store.metadata()?.is_dir() || store.metadata()?.file_attributes() & 0x400 != 0 {
            return Err(Stop::UnboundProgress);
        }
        let path = root.join("owner-journal-v1");
        let file = OpenOptions::new()
            .read(true)
            .write(true)
            .share_mode(0)
            .custom_flags(OPEN_DIR_OR_FILE)
            .create_new(fresh)
            .open(&path)
            .map_err(|e| match (fresh, e.raw_os_error()) {
                (false, Some(2)) => Stop::UnboundProgress,
                (_, Some(32)) => Stop::OperationInProgress,
                _ => collision(e),
            })?;
        let mut native = std::mem::MaybeUninit::<Info>::uninit();
        if unsafe { GetFileInformationByHandle(file.as_raw_handle(), native.as_mut_ptr()) } == 0 {
            return Err(io::Error::last_os_error().into());
        }
        let native = unsafe { native.assume_init() };
        if !file.metadata()?.is_file()
            || native.links != 1
            || native.attr & 0x4400 != 0
            || !default_stream_only(&path)?
        {
            return Err(Stop::UnboundProgress);
        }
        let mut journal = Self {
            _store: store,
            file,
            state: State::default(),
        };
        if !fresh {
            journal.read_records()?;
        }
        Ok(journal)
    }

    fn read_records(&mut self) -> Outcome<()> {
        self.file.seek(SeekFrom::Start(0))?;
        let mut reader = BufReader::new(&self.file);
        let mut line = Vec::new();
        loop {
            line.clear();
            if reader.read_until(b'\n', &mut line)? == 0 {
                break;
            }
            let frame = line.strip_suffix(b"\n").ok_or(Stop::JournalMalformed)?;
            let s = std::str::from_utf8(frame).map_err(|_| Stop::JournalMalformed)?;
            let (digest, body) = s.split_once(' ').ok_or(Stop::JournalMalformed)?;
            if checksum(body.as_bytes())? != digest {
                return Err(Stop::JournalMalformed);
            }
            self.state.record(body)?;
        }
        Ok(())
    }

    fn append(&mut self, body: &str) -> Outcome<()> {
        let digest = checksum(body.as_bytes())?;
        self.state.record(body)?;
        self.file.seek(SeekFrom::End(0))?;
        writeln!(self.file, "{digest} {body}")?;
        self.file.sync_all()?;
        Ok(())
    }

    pub(super) fn set_stage(&mut self, handle: &File) -> Outcome<()> {
        self.append(&format!("stage {}", generation(handle)?))
    }

    pub(super) fn bind_member(&mut self, name: &Path, file: &File) -> Outcome<()> {
        self.append(&format!(
            "pending {} {}",
            encode_relative(name),
            generation(file)?
        ))
    }

    pub(super) fn accept_member(&mut self, name: &Path) -> Outcome<()> {
        self.append(&format!("accepted {}", encode_relative(name)))
    }

    pub(super) fn ready(&mut self) -> Outcome<()> {
        if self.state.progress == Progress::Ready {
            Ok(())
        } else {
            self.append("ready")
        }
    }

    pub(super) fn record_observation(&mut self) -> Outcome<()> {
        self.write_observation_frame()
            .map_err(|reason| Stop::after(PublishedStep::Receipt, reason))
    }

    fn write_observation_frame(&mut self) -> Outcome<()> {
        #[cfg(test)]
        if FAIL_RECEIPT_WRITE.with(|flag| flag.replace(false)) {
            return Err(Stop::Io(112)); // Deterministic receipt I/O failure; not a disk-full claim.
        }
        self.append("observed")
    }
}

fn stage_handle(path: &Path, is_published: bool) -> Outcome<File> {
    let mut options = OpenOptions::new();
    options.share_mode(3).custom_flags(OPEN_DIR_OR_FILE);
    if is_published {
        options.read(true);
    } else {
        options.access_mode(0x10000 | 0x80 | 0x01);
    }
    Ok(options.open(path)?)
}

fn restore_active(
    origin: BTreeMap<PathBuf, Held>,
    out_owner: File,
    root: &Path,
    is_published: bool,
    journal: &mut Journal,
) -> Outcome<Active> {
    let recorded = journal.state.stage.as_ref().ok_or(Stop::UnboundProgress)?;
    let owner = stage_handle(root, is_published)?;
    if generation(&owner)? != *recorded {
        return Err(Stop::DestinationMismatch);
    }
    let found = inventory(root, 5)?;
    if found.len() != journal.state.members.len() + 1
        || found
            .keys()
            .filter(|p| !p.as_os_str().is_empty())
            .ne(journal.state.members.keys())
    {
        return Err(Stop::UnboundProgress);
    }
    let signature = info(&owner)?;
    let mut known = BTreeMap::from([(
        PathBuf::new(),
        Captured {
            sig: signature,
            _pin: None,
        },
    )]);
    for (path, node) in found {
        if path.as_os_str().is_empty() {
            continue;
        }
        let expected = journal
            .state
            .members
            .get(&path)
            .ok_or(Stop::UnboundProgress)?;
        if expected.generation != generation(&node.handle)? {
            return Err(Stop::DestinationMismatch);
        }
        known.insert(
            path,
            Captured {
                sig: node.sig,
                _pin: Some(node.handle),
            },
        );
    }
    let mut active = Active {
        origin,
        stage_owner: owner,
        out_owner,
        known,
    };
    let full = journal.state.progress != Progress::Copying;
    drop(active.inspect(root, full)?);
    let pending = journal
        .state
        .members
        .iter()
        .filter(|(_, x)| !x.accepted)
        .map(|(name, _)| name.clone())
        .collect::<Vec<_>>();
    for file in pending {
        journal.accept_member(&file)?;
    }
    Ok(active)
}

pub(super) fn execute(
    c: &Case,
    fresh: bool,
    mut fence: impl FnMut(Phase, &Path) -> bool,
    approved_release_bytes: Option<&[u8; 32]>,
    retain_observed_root: Option<&mut Option<File>>,
) -> Outcome<Receipt> {
    if !fresh && (approved_release_bytes.is_some() || retain_observed_root.is_some()) {
        return Err(Stop::UnboundProgress);
    }
    let stage = c.stage();
    let final_path = c.final_path();
    let destination = encode_relative(Path::new(&c.destination));
    if fresh && (present(&stage)? || present(&final_path)?) {
        return Err(Stop::Occupied);
    }
    // Resume requires the existing owner's journal before inspecting the source.
    // A fresh operation must not consume its journal until it can read the source.
    let existing = if fresh {
        None
    } else {
        Some(Journal::open(c, false)?)
    };
    let mut origin = inventory(&c.src, 1)?;
    let seal = source_seal(&mut origin, approved_release_bytes)?;
    let out_owner = c.holds[1].try_clone()?;
    let parent = generation(&out_owner)?;
    let store = generation(&c.holds[2])?;
    if fresh && (present(&stage)? || present(&final_path)?) {
        return Err(Stop::Occupied);
    }
    let mut j = match existing {
        Some(journal) => journal,
        None => Journal::open(c, true)?,
    };
    let record = generation(&j.file)?;

    if fresh {
        j.append(&format!(
            "orche-native-copy/1 {store} {record} {parent} {seal} {destination}"
        ))?;
        fs::create_dir(&stage).map_err(collision)?;
        let owner = stage_handle(&stage, false)?;
        j.set_stage(&owner)?;
        let known = BTreeMap::from([(
            PathBuf::new(),
            Captured {
                sig: info(&owner)?,
                _pin: None,
            },
        )]);
        let active = Active {
            origin,
            stage_owner: owner,
            out_owner,
            known,
        };
        return Attempt::new(c, active).run(&mut j, fence, retain_observed_root);
    }

    let header = j.state.operation.as_ref().ok_or(Stop::UnboundProgress)?;
    if header.store != store
        || header.journal != record
        || header.receiver != parent
        || header.destination != destination
    {
        return Err(Stop::UnboundProgress);
    }
    if header.source != seal {
        return Err(Stop::SourceChanged);
    }
    match (present(&stage)?, present(&final_path)?, j.state.progress) {
        (true, false, Progress::Copying | Progress::Ready) => {
            let active = restore_active(origin, out_owner, &stage, false, &mut j)?;
            Attempt::new(c, active).run(&mut j, fence, None)
        }
        (false, true, Progress::Ready | Progress::Observed) => {
            let active =
                restore_active(origin, out_owner, &final_path, true, &mut j).map_err(|reason| {
                    if matches!(reason, Stop::DestinationMismatch | Stop::UnboundProgress) {
                        reason
                    } else {
                        Stop::after(PublishedStep::Readback, reason)
                    }
                })?;
            active
                .same_source(&c.src)
                .map_err(|reason| Stop::after(PublishedStep::Readback, reason))?;
            if j.state.progress == Progress::Observed {
                return Ok(Receipt::AlreadyObservedCopySourceRetained);
            }
            if !fence(Phase::BeforeReceipt, &final_path) {
                return Err(Stop::after(PublishedStep::Receipt, Stop::Cancelled));
            }
            j.record_observation()?;
            Ok(Receipt::ObservedCopySourceRetained)
        }
        _ => Err(Stop::UnboundProgress),
    }
}
