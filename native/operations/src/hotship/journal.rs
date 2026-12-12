//! Isolated qualification of a cold-start observation. There is no I/O or mutation authority.
//! The caller owns plan/marker provenance, a coherent physical snapshot and its lifetime.
//! Old and new are distinct ordinary single-link objects. No inference about links,
//! inaccessible paths, ID reuse, malicious writers, or persistence after power failure.
use std::collections::HashSet;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Stamp {
    pub volume: u64,
    pub file_id: [u8; 16],
    pub digest: [u8; 32],
}
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Item {
    pub old: Stamp,
    pub new: Stamp,
}

/// None means positively observed absent in the bound namespace, never an I/O error.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub struct Slots {
    pub stage: Option<Stamp>,
    pub live: Option<Stamp>,
    pub retained: Option<Stamp>,
}

/// One ordinary writer. A forward step is either retain-old or publish-new, in plan order.
/// Retirement of independent items after commit may be recorded in any order.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Event {
    Begin,
    Before(usize),
    After(usize),
    Commit,
    BeforeRetire(usize),
    AfterRetire(usize),
}

#[derive(Debug, Clone, Copy)]
pub enum Marker<'a> {
    Absent,
    /// Raw, torn, foreign, unreadable, unsupported or otherwise unbound input. Never parse a prefix.
    Unbound,
    /// Canonical marker from the isolated Python v1 experiment; intentionally contains no effects.
    V1Fence,
    /// Caller has independently proved this entire stream and plan belong to the same operation
    /// and namespace. The observations below do not, themselves, establish those prerequisites.
    Bound(&'a [Event]),
}
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Observation {
    NoMarker,
    UnboundMarker,
    LegacyUnresolved,
    InvalidRecord,
    InvalidPlan,
    LayoutMismatch,
    /// Counts forward effect records versus the visible layout consistent with these records.
    Pending {
        recorded: usize,
        observed: usize,
    },
    /// Counts retirement records versus matching retained-name absences in this snapshot.
    /// Not proof of who retired an object, reclamation, power-loss persistence or operation success.
    Committed {
        recorded: usize,
        observed: usize,
    },
}

pub fn inspect(marker: Marker<'_>, plan: &[Item], observed: &[Slots]) -> Observation {
    use Event::*;
    use Observation::*;
    let events = match marker {
        Marker::Absent => return NoMarker,
        Marker::Unbound => return UnboundMarker,
        Marker::V1Fence => return LegacyUnresolved,
        Marker::Bound(e) => e,
    };
    let Some(total) = plan.len().checked_mul(2) else {
        return InvalidPlan;
    };
    if plan.is_empty() || observed.len() != plan.len() {
        return InvalidPlan;
    }
    let mut identities = HashSet::new();
    for i in plan {
        if i.old.volume != i.new.volume
            || ![i.old, i.new]
                .into_iter()
                .all(|s| identities.insert((s.volume, s.file_id)))
        {
            return InvalidPlan;
        }
    }
    let Some((Begin, rest)) = events.split_first() else {
        return InvalidRecord;
    };
    let mut advances = 0;
    let mut opened = None;
    let mut committed = false;
    let mut retired = HashSet::new();
    for &e in rest {
        match e {
            Before(n) if !committed && opened.is_none() && n == advances && n < total => {
                opened = Some(n)
            }
            After(n) if !committed && opened == Some(n) => {
                advances += 1;
                opened = None;
            }
            Commit if !committed && opened.is_none() && advances == total => committed = true,
            BeforeRetire(i)
                if committed && opened.is_none() && i < plan.len() && !retired.contains(&i) =>
            {
                opened = Some(i)
            }
            AfterRetire(i) if committed && opened == Some(i) => {
                retired.insert(i);
                opened = None;
            }
            _ => return InvalidRecord,
        }
    }
    let matches = |forward: usize, optional_absence: Option<usize>| {
        plan.iter()
            .zip(observed)
            .enumerate()
            .all(|(i, (item, seen))| {
                let expected = match forward.saturating_sub(2 * i) {
                    0 => Slots {
                        stage: Some(item.new),
                        live: Some(item.old),
                        retained: None,
                    },
                    1 => Slots {
                        stage: Some(item.new),
                        live: None,
                        retained: Some(item.old),
                    },
                    _ => Slots {
                        stage: None,
                        live: Some(item.new),
                        retained: if retired.contains(&i) || optional_absence == Some(i) {
                            None
                        } else {
                            Some(item.old)
                        },
                    },
                };
                expected == *seen
            })
    };
    if committed {
        let n = retired.len();
        if matches(advances, None) {
            return Committed {
                recorded: n,
                observed: n,
            };
        }
        if opened.is_some() && matches(advances, opened) {
            return Committed {
                recorded: n,
                observed: n + 1,
            };
        }
    } else {
        if matches(advances, None) {
            return Pending {
                recorded: advances,
                observed: advances,
            };
        }
        if opened.is_some() && matches(advances + 1, None) {
            return Pending {
                recorded: advances,
                observed: advances + 1,
            };
        }
    }
    LayoutMismatch
}

#[path = "frames.rs"]
pub mod frames;

#[cfg(all(any(unix, windows), feature = "hotship-journal-module"))]
#[path = "journal_ffi.rs"]
mod journal_ffi;
