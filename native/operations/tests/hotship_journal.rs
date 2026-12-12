use orche_native_operations::hotship as journal;
use Event::*;
use Observation::*;
use journal::*;

fn stamp(n: u8) -> Stamp {
    Stamp {
        volume: 7,
        file_id: [n; 16],
        digest: [n / 2; 32],
    }
}
fn plan() -> Vec<Item> {
    (0..3)
        .map(|i| Item {
            old: stamp(2 * i),
            new: stamp(2 * i + 1),
        })
        .collect()
}
fn initial(p: &[Item]) -> Vec<Slots> {
    p.iter()
        .map(|x| Slots {
            stage: Some(x.new),
            live: Some(x.old),
            retained: None,
        })
        .collect()
}
fn perform(slots: &mut [Slots], step: usize) {
    let s = &mut slots[step / 2];
    if step % 2 == 0 {
        s.retained = s.live.take();
    } else {
        s.live = s.stage.take();
    }
}
#[test]
fn every_issued_cut_has_distinct_before_between_after_observations() {
    let p = plan();
    let mut s = initial(&p);
    let mut e = vec![Begin];
    let pending = |recorded, observed| Pending { recorded, observed };
    assert_eq!(inspect(Marker::Bound(&e), &p, &s), pending(0, 0));
    for i in 0..2 * p.len() {
        e.push(Before(i));
        assert_eq!(inspect(Marker::Bound(&e), &p, &s), pending(i, i));
        perform(&mut s, i);
        assert_eq!(inspect(Marker::Bound(&e), &p, &s), pending(i, i + 1));
        e.push(After(i));
        assert_eq!(inspect(Marker::Bound(&e), &p, &s), pending(i + 1, i + 1));
    }
    e.push(Commit);
    let committed = |recorded, observed| Committed { recorded, observed };
    assert_eq!(inspect(Marker::Bound(&e), &p, &s), committed(0, 0));
    for i in 0..p.len() {
        e.push(BeforeRetire(i));
        assert_eq!(inspect(Marker::Bound(&e), &p, &s), committed(i, i));
        s[i].retained = None;
        assert_eq!(inspect(Marker::Bound(&e), &p, &s), committed(i, i + 1));
        e.push(AfterRetire(i));
        assert_eq!(inspect(Marker::Bound(&e), &p, &s), committed(i + 1, i + 1));
    }
}
#[test]
fn opaque_and_legacy_markers_never_imply_a_settled_or_permitted_effect() {
    let p = plan();
    let mut s = initial(&p);
    for i in 0..2 * p.len() {
        perform(&mut s, i)
    }
    assert_eq!(inspect(Marker::Absent, &p, &s), NoMarker);
    assert_eq!(inspect(Marker::V1Fence, &p, &s), LegacyUnresolved);
    assert_eq!(inspect(Marker::Unbound, &p, &s), UnboundMarker);
}
#[test]
fn planned_bytes_cannot_adopt_a_foreign_physical_object_even_after_commit() {
    let p = plan();
    let mut s = initial(&p);
    let mut e = vec![Begin];
    for i in 0..2 * p.len() {
        e.extend([Before(i), After(i)]);
        perform(&mut s, i)
    }
    e.push(Commit);
    let disposable_looking = s[1].retained.unwrap();
    s[1].retained = Some(Stamp {
        file_id: [250; 16],
        ..disposable_looking
    });
    let before = s.clone();
    assert_eq!(inspect(Marker::Bound(&e), &p, &s), LayoutMismatch);
    assert_eq!(s, before);
    s[1].retained = Some(Stamp {
        volume: 99,
        ..disposable_looking
    });
    assert_eq!(inspect(Marker::Bound(&e), &p, &s), LayoutMismatch);
    s[1].retained = Some(Stamp {
        digest: [250; 32],
        ..disposable_looking
    });
    assert_eq!(inspect(Marker::Bound(&e), &p, &s), LayoutMismatch);
}
#[test]
fn duplicate_links_conflicting_state_and_untold_multiple_effects_never_match() {
    let p = plan();
    let mut s = initial(&p);
    s[0].retained = s[0].live; // Non-atomic link/unlink fallback has two names.
    assert_eq!(
        inspect(Marker::Bound(&[Begin, Before(0)]), &p, &s),
        LayoutMismatch
    );
    let mut s = initial(&p);
    perform(&mut s, 0);
    assert_eq!(inspect(Marker::Bound(&[Begin]), &p, &s), LayoutMismatch);
    perform(&mut s, 1);
    assert_eq!(
        inspect(Marker::Bound(&[Begin, Before(0)]), &p, &s),
        LayoutMismatch
    );
    let mut s = initial(&p);
    s[2].stage = None;
    assert_eq!(
        inspect(Marker::Bound(&[Begin, Before(0)]), &p, &s),
        LayoutMismatch
    );
}
#[test]
fn missing_reordered_or_duplicate_events_are_not_recovered_from_a_prefix() {
    let p = plan();
    let s = initial(&p);
    for events in [
        vec![],
        vec![Begin, Begin],
        vec![Commit],
        vec![Begin, Commit],
        vec![Begin, After(0)],
        vec![Begin, Before(1)],
        vec![Begin, Before(0), Before(0)],
        vec![Begin, Before(0), After(1)],
        vec![Begin, BeforeRetire(0)],
        vec![Begin, AfterRetire(0)],
    ] {
        assert_eq!(
            inspect(Marker::Bound(&events), &p, &s),
            InvalidRecord,
            "events={events:?}"
        );
    }
    let mut e = vec![Begin];
    for i in 0..2 * p.len() {
        e.extend([Before(i), After(i)])
    }
    e.push(Commit);
    for bad in [
        Commit,
        Before(6),
        After(6),
        BeforeRetire(p.len()),
        AfterRetire(0),
    ] {
        let mut x = e.clone();
        x.push(bad);
        assert_eq!(inspect(Marker::Bound(&x), &p, &s), InvalidRecord)
    }
}
#[test]
fn ambiguous_plans_or_missing_slot_evidence_get_no_decision() {
    let mut p = plan();
    let s = initial(&p);
    assert_eq!(inspect(Marker::Bound(&[Begin]), &p, &s[0..1]), InvalidPlan);
    assert_eq!(inspect(Marker::Bound(&[Begin]), &[], &[]), InvalidPlan);
    p[1].old = p[0].new;
    assert_eq!(inspect(Marker::Bound(&[Begin]), &p, &s), InvalidPlan);
    let mut p = plan();
    p[0].new.volume += 1;
    assert_eq!(inspect(Marker::Bound(&[Begin]), &p, &s), InvalidPlan);
}
#[test]
fn after_commit_independent_retirements_follow_recorded_objects_not_index_order() {
    let p = plan();
    let mut s = initial(&p);
    let mut events = vec![Begin];
    for i in 0..2 * p.len() {
        events.extend([Before(i), After(i)]);
        perform(&mut s, i)
    }
    events.push(Commit);
    for (n, &i) in [2usize, 0, 1].iter().enumerate() {
        events.push(BeforeRetire(i));
        assert_eq!(
            inspect(Marker::Bound(&events), &p, &s),
            Committed {
                recorded: n,
                observed: n
            }
        );
        s[i].retained = None;
        assert_eq!(
            inspect(Marker::Bound(&events), &p, &s),
            Committed {
                recorded: n,
                observed: n + 1
            }
        );
        events.push(AfterRetire(i));
        let mut bad = events.clone();
        bad.push(BeforeRetire(i));
        assert_eq!(inspect(Marker::Bound(&bad), &p, &s), InvalidRecord);
    }
}
