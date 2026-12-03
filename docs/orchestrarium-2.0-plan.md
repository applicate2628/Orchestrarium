# Orchestrarium 2.0 product plan

Status: December 3 active queue; November 24 source and receiving checkpoints retained. The earlier audit used
main `14a4e74a` and the peeled pre-SDK tag `3d8ac64b`. SDK checkpoint `e8edb957`
was subsequently published; selected-source qualification at `7f9ad79a` and the
applicable main corrections retain their own evidence below and in
[the SDK execution record](sdk-execution.md#current-main-integration-audit-2026-11-24).
The final [pre-SDK source checkpoint](https://github.com/applicate2628/Orchestrarium/tree/baseline-pre-sdk-2026-11-24)
was published and verified at `6835523c` (tree `55235639`) before SDK merge;
package and installed receiving retain their own evidence.
The October outcomes remain in the register, not as prerequisites for every
release. This plan does not authorize provider calls, publication, installation,
or merges.

## Contents

- [Active delivery queue](#active-delivery-queue)
- [November delivery checkpoint](#current-delivery-order-and-completed-work)
- [2026-11-24 audit context](#2026-11-24-audit-context)
- [Open ticket closeout](#open-ticket-closeout)
- [Goal and boundary](#goal-and-boundary)
- [General mechanisms, revisable plans](#general-mechanisms-revisable-plans)
- [Existing foundation and known limits](#existing-foundation-and-known-limits)
- [Outcome register](#outcome-register)
- [Delivery decisions and next slices](#delivery-decisions-and-next-slices)
- [Design economy and verification](#design-economy-and-verification)
- [Terms and Abbreviations](#terms-and-abbreviations)

## Active delivery queue

This section replaces the older delivery order for pending work. The November
checkpoint and outcome register below remain evidence and product scope, not a
second queue. Track each fix at its existing code owner, PR or ticket; attach
evidence there, not in duplicate planning documents. Main reviewed:
`f6154aa578f28be72dd1828c2ddd23104c7b8daf`. PR candidates, installed versions and
historical tests are independent states.

| ID | Work and accountable owner | Depends on | Done when |
| --- | --- | --- | --- |
| A | **Urgent delivery.** Scanner and publication owner: [#70](https://github.com/applicate2628/Orchestrarium/pull/70), empty verified range, source coverage and subject diagnostics. ProcessRunner owner: [#73](https://github.com/applicate2628/Orchestrarium/pull/73), Windows failed launch, descendants/readers, cleanup and diagnostics. Installer owner: [#74](https://github.com/applicate2628/Orchestrarium/pull/74), bounded recovery, repeat and rollback. Keep these independently shippable. | No dependency between fixes; installation and publication retain their actual prerequisites. | Up-to-date verified tip is informational with no receipt or push authority; unknown or incomplete coverage is not clean. Provenance remains bound to the actual source and target. For Runner, child success and unsettled cleanup remain distinct; exact Windows bytes must pass failed-launch, ordinary and cancellation cases. Installer must preserve foreign state, recover known inert drift, explain actionable refusal, repeat safely and roll back owned state. |
| B | **Workflow and design.** Shared routing owner: one deterministic workflow decision for current evidence before dispatch (discovery and read-only diagnosis may precede it); Codex and supported projections consume the same policy. UX owns user-visible decisions; architecture owns changed technical guarantees. Lead accepts their compatibility and QA verifies independently. | Reuse existing shared operating model, current UI continuity contract and Wave GUI v2 candidate where still applicable. | A known file, cosmetic label or named role never substitutes for an accepted affected contract and a discriminatory check. A rejected shortcut is not an automatic full chain. Compare a route that skips essential work, an unnecessarily heavy route, an unsupported/unauthorized route, and a valid bounded fix. Return only required owners, missing evidence and scoped holds. A plain audit or architecture review consumes a pinned existing baseline and scoped guarantees, not a fabricated design change or release. Reclassify the same task only on new material evidence. The selector evaluates known inputs; it does not prove prose, launch, or grant authority. |
| C | **Roles, skills and model ranking.** Existing selection owner, [#71](https://github.com/applicate2628/Orchestrarium/pull/71) for resolver changes. Keep model policy with its existing ranking owner, separate from #71 skill handoff. Read-only archivist and independent scientific review get explicit appropriate admission; bounded writes are separate. | Consumes B's decision contract for end-to-end qualification; resolver-local tests and catalog fixes run independently. | Mandatory method and additional installed skills can coexist. From task to role to skill returned and content bound to the exact package and revision, actual delivery and verified access: record these separately. Discovery, selection, or a harness-only file open cannot prove access by the worker. Unknown access is not evidence against an unrelated verified result. Use a shared registry and installed candidates grouped by relevance; lead decides among matches and can assign a role additional skills. Ordinary skill discovery without the resolver remains discoverable; missing mandatory input holds only dependent work. |
| D | **Review correctness.** Review state owner plus shared review policy: reject fresh contradictory PASS, settle exhausted attempts without fictitious verdicts, route REVISE to the actual fix owner. | No dependency on the workflow or model changes; B and C consume its verified result when combined. | Fresh PASS with outstanding blockers cannot converge. An exhausted required angle with no remaining applicable retry and all required execution settled ends unresolved. Active, pending or unclassified execution cannot close it. The same independent review angle rechecks the correction. Historical readback and unchanged useful coverage survive. |
| E | **Work-items and validation.** Lifecycle/checker owner [#72](https://github.com/applicate2628/Orchestrarium/pull/72); validator root owner separate. | Independent owner tests; use D's evidence semantics at workflow acceptance. | Explicit root never falls back, repository/copy/fixture/trash scopes stay distinct, missing active status is typed, and archive checks include unsettled launches. Update the board via the existing mutator and distinguish content freshness from the Git revision of a specific verification. Lead decides closure; archivist handles multi-item/drift reconciliation. Confirm authorized non-delivery outcomes separately, never as delivered. |
| F | **Rust and SDK/installer integration.** [#21](https://github.com/applicate2628/Orchestrarium/pull/21) scanner and native hook owners; [#19](https://github.com/applicate2628/Orchestrarium/pull/19) SDK; [#17](https://github.com/applicate2628/Orchestrarium/pull/17) distribution. HOT SHIP belongs at the installer boundary. | #17/#21/#19 are merged source history, not pending PRs (the #19 merge is the reviewed main). Qualify Rust parity before activating the new native route, not before unrelated delivery on an unchanged verified route. | Verify exact hook registration/inventory, native handoff and old/new parity on actual inputs, both Git object formats and matched scale. Keep one installer and a quick atomic trusted update with scoped rollback, not a bypass or second publisher. Git shell/wrapper choice is not scanner ownership; an unmet publication guarantee gives the exact remedy. |
| G | **Rules, skills, project map.** Shared governance/delivery owners, VAK rules and skill [#75](https://github.com/applicate2628/Orchestrarium/pull/75). | Rules-only delivery can proceed separately where receiving can be verified. | Short invariant-based rules and on-demand guidance, no historical duplicate as authority. Generate the Lead-facing map from real decision output with source/proposed/installed labels. Keep the current HTML a prototype until checked, not a second authority. The VAK path accepts incomplete sets, requires two-sided evidence for material externally sourced or normative conclusions (document anchor and exact supporting passage, page plus clause when paginated; normative and formal claims require the operative official edition). Verify codes, official quoted names and journal status at the relevant date, formulas and cross-document consistency; test artifact and installed client separately. |
| H | **Integration, tests, release and closeout.** Lead owns composition; QA and independent reviewers own acceptance; the installer and target owner provide receiving evidence, Lead decides closure, and the archivist handles delegated archive mechanics. | Per-slice checks below; do not batch an urgent accepted fix behind unrelated blockers. | Check exact integrated revision and risk-dependent contracts; use normal publication and verify ref/PR readback. Roll out promptly as each target is ready; Wave has priority, not veto power over other independent targets. A genuinely shared registration changes only after all its consumers have exact retained bytes; host-native trust is per machine. Ticket closure uses each ticket's promise: source, publish, install and observed use are separate; never require a wider receiving surface than promised. |

**Current release evidence.** Remote heads checked: #70 `6eba8062`, #71
`8110d567`, #72 `044ac301`, #73 `c8127d61`, #74 `26dcb55b`, #75 `fcf8997a`,
#76 `ddfe4981`, and #77 `998e2bd5`. A matching published candidate is not proof
of install.
Independent fast-forwards preserve the narrow scopes: #71 exact skill identity
handoff, #72 unresolved archive reporting and exact ledger-row indexing, #73
Windows failed-launch custody, and #74 clear early installer failure diagnostics.
Do not replay unchanged source or isolated receiving checks; installed rollout
and actual work-item closure remain separate.
#70's tested tree `3d514a8b` was recovered intact as local commit `d60735d8`
on the then-current draft base. Existing exact-tree tests are reusable.
The independently shippable scanner composition is published at `6eba8062` (tree
`c0239039`, retained matcher `2543fa2e`). On ASUS the native Windows slice
passed 113 tests and 162 subchecks, with eight skips. Two cases failed before
execution because the embedded Python did not have the repository root on its
import path; both passed on the same tree with the corrected test invocation.
The Windows x64 development bundle installed in a separate ASUS project;
all three installed scanner projections match the source. The installed
native Git callback accepted a clean transfer and refused a synthetic finding
without changing the local receiver in both SHA-1 and SHA-256. A repeated
push remained non-creditable. All six installed range checks report an exact
equal tip as informational (exit 3, no receipt). Wave active receiving is
still separate; the isolated fixture did not update the active runtime.

**Standalone scanner notice correction before shipment.** The isolated V4
manifest and file hashes match, but the notice document names matcher
614b004c while the included matcher is 2543fa2e. Do not release that
package. The Distribution owner must recover or produce an exact matcher
receipt and validate the selected crate/native/runtime texts against it.
Rebuild and verify the package manifest and ordinary retained receiving;
reuse evidence only for unchanged artifact bytes and runtime inputs. Source
and tested scan behavior are unchanged. Evidence SHA-256 afffbab53a7f559603024d78e59c3736556c6c2e2bf276dba52b743b33b874b0.

Wave fresh standalone recovery: the five Rust blobs matched local 6eba8062
and passed the locked GNU LLVM release build and five native tests. Matcher
f61b1714 is a new binary, not the previously tested 2543fa2e. Build receipt
fc00e165 binds exact sources, Cargo compiler/link records, static PCRE2 and
PE imports. The independently reconstructed 81-source notice document
bcc4a975 names f61b1714 and was read back. It uses verified locked crate
archives, PCRE2 10.46 and Unicode 16.0.0 texts, embedded SLJIT license, and
installed Rust/Clang64 notices. Wave assembled and retained the corrected
package with the same 685 application files as the previously qualified
6eba8062 composition and unchanged runtime evidence, replacing only the
matcher and matching notices. The retained manifest digest is
9ad0a10ab978bed49809a6a36b9f7f3124c3a9f44aaa9de9fecb44e03a1d010f.
Isolated normal Codex project preview/apply both exited 0. Both SHA-1 and
SHA-256 native Git callbacks accepted the clean file-only transfer and
blocked a synthetic finding without altering the receiver; exact equal
tips returned exit 3/no receipt and no transfer. The corrected package
supersedes the mismatched development bundle. The source is published;
the ordinary Wave hooks-only preview passed all twelve targets. The exact
release is retained on Wave, ASUS and cReCS; the common registration is
still on c785fbfc. The transfer archive was verified against all 1,901
files and 289 directories. Comet is offline; receive it before changing
the OneDrive-shared pointer. Active Wave use remains a separate check.
The isolated fixture changed no active hooks.

The #73 published
failed-launch candidate is not the later runner settlement follow-up. Qualify
#74's existing cold-install correction independently from broader recovery and
HOT SHIP. The critical-checkpoint candidate is now in
[Draft PR 77](https://github.com/applicate2628/Orchestrarium/pull/77)
at `998e2bd5`. Its first preview selected the wrong checkout; the captured
Git history read could not find the selected commit there. The correct
checkout verified the exact object and passed the same ordinary preview
and both fresh checks on transfer. Native model selection and actual
reviewer use on the working fleet remain unverified.

**Current workflow qualification.** `b91a4f69` passed all 163 review-state tests
on ASUS. The structural exhausted-retry candidate `6cfb6e8e` passed 182 tests
and 69 subchecks. It is not ready to ship: require positive settlement from the
existing execution owner for all actual dispatches, including retry ancestors,
before callers may use the unresolved stop. Ranking candidate
`a6886579` passed 79 tests and 12 subchecks on both Python 3.13 and 3.15
with captured Codex model/list fixtures. A terminal response alone is not a complete catalog: require the
recorded cursor chain from the first request, keep legacy filters as partial
evidence, and keep actual host receiving independent. Both are local commits.

**Current integrated skill and model selection.** Local 3e8d670f binds the
exact installed-skill choice to the approved critical reviewer selection
without treating selection as proof of reading. On ASUS the full source run
reported 254 pass, one skip and 92 subchecks; two adjacent work-item cases
stopped importing a missing jsonschema in the Python 3.15 test environment.
Both then passed on the same staged tree in a separate cached Python 3.13
environment with that dependency. Do not label this a fully green 3.15 run
or evidence of native Lead/worker execution. Joint local composition
03ff519b preserves the UI admission rules, exact choice handoff and critical
review trigger; 73 focused tests and 747 subchecks passed. Preserve the
separate prior installer evidence; only the changed composition was qualified
here. Next: agreed receiving route and live adoption evidence, without
replaying unaffected checks or making an unauthorized model call.

**Current validation qualification.** Local `ec317420` passed 20 source/CLI
tests: an explicit pack root is authoritative and an invalid root cannot report
another pack's PASS. Local `8edfab77` (Draft #72 base) passed eight tests and
three subchecks: strict archive scans report already-derived open launches,
without rewriting the archive or invalidating explicit triage. Positive closure
and historical custody retain their existing owner; this is not a migration or
an installed rollout. The older missing-status patch is superseded here:
the active category already uses shared status capture and carries absent
and disappearing status regressions. Do not cherry-pick the old patch.
The local 1229c3de composition with ledger lookup c157f873 passes 13 Windows
checks: archive open launches, absent or invalid active status, and exact
historical-row custody. No live receiving or publication is implied.

**Current installer projection diagnostics.** Local `7822691b` on Draft
#74 identifies transport-projection preflight and committed verification
failures through the existing typed diagnostic owner, without printing raw
exceptions or changing the fail-closed contract. Twenty-one focused
checks passed; a stock isolated CLI refused stale governance with
`E_TRANSPORT_PROJECTION_PARITY` / `projection-preflight` and left its
destination and staging unchanged. The exact `7822691b` Windows migration
and rollback slice also passed nine checks. `972b73a9` already carries the
cold native-ABI correction and correctly checks the link identity; do not
reapply the parallel equivalent patch.

Local follow-up `e8554de2` resolves the required Codex CLI before changing
hook registration and gives the normal PATH / CODEX_BIN remedy if it cannot
be resolved. Five focused tests passed; a stock Windows CLI preview succeeded
without writes, then apply correctly refused and preserved the original target.
No change to the trust checks or working profiles. Publication remains separate.
Local compatibility tree 748a41c9 applies only the latest #74 diagnostic delta
alongside #73 runner 304a507b. Six selected Windows checks passed, including
early cancellation, already expired deadlines, and typed installer failures.
The PRs remain independently shippable; this is not an integrated release.

**Current Rust scanner comparison.** On retained source `c785fbfc`, the
Python and packaged Rust matcher produced identical clean output and native
proof-set digests for SHA-1 and SHA-256: one outgoing commit over 1,024
published commits and 64 outgoing commits with 2,048 changed files. A
separate SHA-1 new-ref case, whose pre-push row has no old tip, covered
all 1,088 selected commits. Local receiver refs were unchanged. The
comparison exercised the shared scanner with a native-format fixture
payload, not a registered Git callback. Reuse the parity evidence; the
unreplicated timings do not establish a speedup. Qualify the ordinary
callback and selected release separately. A controlled cancellation after
the actual Windows Rust worker handshake on the large SHA-256 case returned
a refusal; all scan-owned Git and matcher processes signaled exit, the
scratch directory was empty, and a fresh scan reproduced the prior proof
without changing receiver refs. This qualifies a fresh retry at that
boundary, not paused-state resume or real Git callback cancellation.

**Current SHA-256 Git callback qualification.** The actual Git pre-push
callback on c785fbfc, using two disposable SHA-256 file-transport repositories,
accepted the clean update and refused a synthetic annotated-tag finding; the
refusal left receiver refs empty. Both outcomes passed with source/Python
execution and with the exact retained runtime, whose declared Rust matcher
digest starts 2543fa2e. Gate, runner, scanner and matcher wiring bytes matched
the retained package. This is a local fixture result, not a callback registered
in a working repository or permission to publish. Keep the installed ordinary
receiving and release checks separate. Local test-only commit 8844ddaf
preserves these cases in the ordinary suite: six SHA-1 and two SHA-256
callbacks passed with the exact retained runtime.

**Current matched scanner timing.** Four sequential balanced-order Python/Rust
pairs per SHA-256 fixture retain the same reports and proof sets, with receiver
refs unchanged. Full-scan medians: 0.842/0.840 s for the small outgoing range and
6.349/7.117 s for 2,048 outgoing paths (Python/Rust). The paired median at the
large size was 1.12 times Python. This nonexclusive Windows fixture does not
show a speedup; do not extrapolate the elapsed times or weaken coverage. Measure
the expensive phase before changing the matching or Git process boundaries.
An observer on the large fixture counted 2,048 nonempty Rust match calls
(ten median rows per call), with 0.839 s total awaited matcher time. Git
selection took 0.33-0.35 s on both backends. Awaited time includes the worker
and transport; it is not a causal decomposition. Test bounded batching of
ordered rows where the same profile applies, preserving path and finding
order, deadlines, cancellation, proof sets and failure handling. The local
plain-text candidate reduced 2,049 matcher exchanges to 17 without changing
the report or proof sets. Aligning the bounded window to allow the retained
Rayon fan-out reduced this to five exchanges. In four nonexclusive trials
per configuration, medians were 6.39 s Python, 6.50 s for the narrower
window with Rust, 6.22 s for the wide window with Rayon, and 6.40 s for
the wide window forced serial. These results do not establish a robust
full-scan lead. Exact local batching source 98d94fe3 passed 17 focused
native callback and lexical cases. Profiling then located 70,720 path
lexical checks for only 2,113 distinct paths; tree parsing itself used
about 0.10 s. Local 6463c31f reuses only already proven clean path
classification, with a bounded per-scan cache. It preserves occurrence
accounting, positive locators and review capture, and passed 13 focused
tests, five subchecks, and eight actual local SHA-1/SHA-256 callbacks.
On three paired large-fixture iterations, Rust fell from 7.04 to 4.64 s;
Python with the same shared fix measured 4.49 s. All exact proofs matched.
Do not pass this as a general Rust lead. Local fa0fc6c6 reuses the existing
bounded Git request owner for verified blob rereads, drains the previous
request plan, and preserves path order and duplicate-blob semantics. Nineteen
focused native and text checks passed. In three balanced exact-proof runs
per size and backend, large Rust measured 4.01 s against 4.44 s Python on
the same source; before this change, Rust measured 4.54 s. Small medians
were initially 0.88 s Rust and 0.81 s Python; an expanded 12-pair,
balanced-order comparison with exact proofs did not reproduce that
difference (0.910 s Rust, 0.930 s Python; the paired ratios span both sides
of parity). Do not add a small-range branch based on the initial noise.
The scanner-only PR70 receiving composition combines this performance
work with the verified range and diagnostics candidate, refreshes both
generated hook mirrors, and preserves the informational empty-range result
without a receipt. Exact staged tree c0239039 is qualifying local native
callbacks and failure behavior before building the Windows development
bundle. No working hook was changed. Preserve proof, budget and source
binding; keep the actual publication and rollout requirements separate.

**Current Rust reminder boundary.** On the intended f6154aa5 receiving source,
canonical and both client Python projections emit the same exact payload for
each event; the two events differ. All six processes exited with their input
pipes still open on malformed data. SessionStart remains the usage reminder;
UserPromptSubmit remains the turn anchor. The receipt records hashes of the exact bytes and
policy identity for future native checks; it is not installed invocation,
native selector qualification or provider execution. Reuse the existing
immutable descriptor and trust owner for the next native slice.

**Rust reminder executable qualification.** Local receiving commit 8b97ae4d
builds the single orche-native binary on ASUS using the unchanged Cargo.lock.
Two release integration tests pass. The executable matches the 1,931-byte
Python SessionStart oracle on seven inputs, exits with input open and
output closed, and rejects four invalid selector forms. The exact Windows
development bundle passes retain-only and executes the retained payload with
the same bytes. Use an ordinary, single-link staged copy of the Cargo output;
Cargo may hard-link its build output and the package must reject aliases.
The retained installer owner previews 12 stock predecessor registrations and
refuses an incorrect reminder digest without changing the fixture registration
or inventory. Public activation and actual client loading remain open.
Local 4ec0049b fixes the shared artifact refusal label (19 distribution tests).
Aliased files are still refused; the retained preview above predates this
message-only change.

**Scanner/reminder composition boundary.** The exact V4 scanner and V5
reminder payloads each passed their existing artifact checks. The current
Distribution builder refuses both selections together before creating output
(control SHA-256 67dc69f03c4725c327aa92e5eef2cf002d68c567fdd1091e771f3a167d937319).
Keep the scanner hotfix independent. Before a later combined rollout, the
Rust operations owner must qualify both operations from the one native CLI
and Distribution must bind both capabilities without silently dropping the
matcher or invalidating standalone predecessor manifests. Check combined
build, retain, normal and refused execution, and rollback separately from
the unchanged V4-only scanner route. Do not activate the reminder as a
replacement for the matcher.

ASUS prototype 41272af8feef30b68d12ec6afc3b7d0d28af625a exposes both commands
in one Rust executable with the existing pinned dependencies, scheduler and
wire implementation shared with the legacy build. The locked release suite
passed 21 tests (two need operator-provided fixtures). The binary matched the
current matcher byte-for-byte on eight serial/default controls, including
malformed framing and batches across the 4,096-row threshold, and emitted
the exact reminder payload. Wire evidence SHA-256
304ab09b71446ca2af2b65ba4b0a69c1bdc5d9fbc7dc2ece8c24160cad8388ba.
This is local executable proof, not combined package admission. Preserve the
current standalone installer and scanner release while closing that seam.

Follow-up fdfd90bf4db84035650b3a1208e49ab7bfb87c4a runs the same wire tests through both
entry points, in serial and default scheduling, with separate unified
invalid-selector coverage (24 unified and five legacy passes). The deployed
scanner resolver currently recognizes V4 but refuses the V5 development
reminder envelope before execution; this is not a Python fallback or an
accepted scanner replacement. Read-only control SHA-256 4751df2d0e2e0ae71402a52e048ae88d869ecdc5da75a3229d7a47b7351fc42f.
The combined envelope must bind one executable and its notice set, and each
consumer must issue a fixed selector via its existing launch owner. Do not
encode an arbitrary executable or argument list in the manifest. Preserve
V4 legacy invocation and V5 development isolation; refuse unknown or mixed
claims before writes or launch. Test altered digest, wrong capability or
selector, and duplicate fields alongside both positive consumers and the
normal installer retention path.

The exact combined prototype also has a Cargo JSON build receipt
(1cff5187552d032d1517cb8e3a99d2399adb635ae98e5cd5fcf95491adc2bd76),
with matching executable bytes, 68 compiled dependency rows, a static
PCRE2 link declaration, and observed Windows PE imports. An existing
scanner-only notice set is not automatically the combined notice set.
Distinguish measured compile inputs, native imports and distribution duties;
check actual shipped components and their text hashes before package admission.

Exact combined-source candidate 7459ed4b43c7c788d57d23396d2b348fb2366028
uses the separate 6eba8062 scanner baseline, not the older prototype base.
All scanner execution files stayed byte-identical. Sixteen prototype files
carried over exactly; the health owner also retained the linked-target
qualification from the scanner branch and both sets of tests. Parallel
ASUS suites passed 93 hook-health tests and 19 distribution tests (52
subtests). Next: implement the single combined envelope on this source;
neither the V4 scanner hotfix nor the development V5 reminder is modified.

Isolated envelope source c0fde3dd1a76d02f2cab54e7ea3e577a0a18338f adds the strict V6 development
build/retain record: one fixed executable and one notice digest. The
notice must name the exact executable SHA-256 before writes and on readback.
Legacy schemas are unchanged; mixed inputs and mismatched notices refuse
before creating output. ASUS suite: 21 passes plus 52 subtests (two RED
controls before implementation); evidence SHA-256 f698322a742c442424150c7b57122f6b546a55b47960a49876c53e1f0c42fc7d.
Development source ddfe4981fba6f66243589aabd73e460385d640d5 binds both consumers
through their existing owners. The matcher dispatches a fixed argument vector;
the reminder still binds the explicitly selected retained release and digest.
On ASUS, two entry-specific tests initially failed for missing V6 bindings.
Broad verification produced 137 passes, 2 skips and 105 passed subtests; its one
failure was a new test expecting one launch across six two-mode scenarios.
The corrected assertion passed on a focused rerun of all twelve launches.
On Wave, the locked offline GNU LLVM build compiled the same Rust source.
Binary SHA-256 43e02fd6ad8e53a4e5e4a2ccfcd844d6532d4287e00d86c5c8ddadde0e44396a
has no new imports compared with the standalone build; both commands executed
and unknown commands refused. Build-specific notices bind 169 texts and
the exact executable, SHA-256 11457ae40d7b9dce826594d8675d4bd56ebab8f961471b00b4a311e237ba31a4.
The normal assembler and retention owner received all 686 application files.
Retained manifest SHA-256 9198b9ec7fc62337dd2b736584c77017f9e176b7c86ccb7a3b144050419fbff3.
Wave bound and ran the fixed reminder through the packaged installer owner
(1,931 exact bytes), and its native Git callback accepted clean content,
reported an equal tip without a receipt, and refused a synthetic finding
without changing the receiver (SHA-1 and SHA-256 local fixtures). Evidence
SHA-256 547e9b616ac16489e5d9e22f78ace88b9622336d2998d589baf4567b24acd040.
The exact development source is in [Draft PR 76](https://github.com/applicate2628/Orchestrarium/pull/76),
stacked on PR 70. The normal installer preview against an isolated linked
registration rendered 12 owned rows, including the fixed native reminder
command under SessionStart; rendered inventory SHA-256
f0d29625b93ac0c52c7ed698141a09bbcd3814f8f4e38807ed5a7c0e28d36ed4.
Live registration, native client firing and independent review remain
separate; no active registration changed.

[Draft PR 70](https://github.com/applicate2628/Orchestrarium/pull/70) now points
to standalone scanner 6eba80625375244413041f609b18d100b2716b67 after an
ordinary fast-forward with fresh clean V3 and V4 scans (six commits, 73
objects, 23 blobs, 29 paths). GitHub readback confirmed the exact commit.
The guarded target-local command owns the exact Git invocation and callback;
generic remote shell sends are not admitted by this result. Next: Wave-first
receiving of the published candidate through the normal installed path.
A verified Git bundle preserves the separate combined development tip for
recovery; it is not publication.

**A/F - release boundaries.** Pre-push review and release-note checks bind the
actual agreed source, destination and outgoing range, not an empty or unrelated
index. Preserve ordinary V3+V4, the narrowly admitted annotated-tag V4 case, and
informational up-to-date/no-receipt as distinct outcomes. A blocked workflow
reports the verified next normal step without weakening the underlying check.
For delivery bind source, package manifest/runtime/notices and exact retained
preimage; verify the installer-owned atomic update/rollback separately from
post-success restore, native trust and ordinary smoke. An offline shared
consumer defers only that shared registration change; independent local updates
continue. SDK source, retained package, isolated install, native local and
provider-live proofs are not interchangeable.

**Current UI workflow qualification.** Local source `85a3297c` passed 20
source and isolated projection checks. It conditions the short route on
preserved behavior and a falsifying check; requires the UX owner for material
user-facing changes and both owners when architectural guarantees change; and
requires acceptance to verify preferences through their real entry, visible
effect and persistence boundary. Deterministic route selection and real product UI
acceptance remain separate. An existing example is NablaFrontend
[`d2cb625a` appearance ownership](https://github.com/applicate2628/NablaFrontend/blob/d2cb625a644e3710e94a0a2599ae2116b5229174/docs/SHARED_APPEARANCE_IMPLEMENTATION.md#L17-L45):
product Settings should exercise the existing owner and observe saved selection
and accepted rendering after relaunch. Isolated projections are not installed
or live Lead acceptance.

**Current shared rules composition.** The staged UI and common readability rules
are bound to the generated external governance capsule. The exact staged tree
c1cc844e passed 300 checks, with two Windows projection tests still failing:
a linked root reported an extended path spelling and a historical projection
migration attempted to encode a target before acquiring native creator bindings.
Both failures also reproduced on the unchanged parent, independently of the
rules. Local installer fix 3605cf71 initializes the shared native ABI without
creating a node before encoding the projection target. Its isolated cold
migration and 63 neighboring rollback, projection and cleanup cases passed
(one platform case skipped). The linked-root spelling case is separate:
Windows supplies the extended spelling. Test-only 61adcf1f verifies the actual
preimage, referent identity, mandatory migration refusal and unchanged bytes
instead of requiring the caller's spelling. Four linked and migration tests
passed on that installer branch. Local composition 875bad07 (tree ee9b0fb0)
passed all 11 targeted seam tests with regenerated governance, including both
previously failing cases. All four isolated installer cases for canonical
UI contract delivery across client and installation scopes passed on this same
tree. Next: authorized publication and receiving on the agreed release route;
isolated installation is not a working-profile rollout or live Lead adoption.

**macOS receiving:** The authorized Intel macOS host has Rust 1.99.1 and
managed Python 3.13. Its clean archived checkout 091dcbf7 preserved the
existing E_POSIX_DISPOSAL_UNQUALIFIED hold during an isolated Codex dry-run
and did not touch the test home or staging root. The test workspace was
removed after readback; the user's dirty source checkout was not edited.
Select an exact supported installer candidate before qualifying the normal
path. Do not bypass the hold; x86_64 evidence is not ARM64 acceptance.
On the same Intel Mac, the exact five matcher blobs from `6eba8062`
passed the locked optimized Cargo suite (five tests, including wire ordering
across the parallel threshold). The Mach-O x86-64 executable linked only to
system libraries; no PCRE2 dynamic library was required. Temporary test copies
were moved to Trash. This does not qualify the macOS installer, full scanner
or ARM64. The historical POSIX-admitted installer `6613ed01` (tree `b8cfbbe7`)
passed an isolated Codex project preview and apply on Intel Mac when the
existing Codex executable was bound with `CODEX_BIN`. The apply ran in a
Commander root context with empty HOME and CODEX_HOME; an unprivileged
control without the CLI on PATH failed at command resolution before native
inventory verification, and the failed candidate left no installed hook.
Transient projects were moved to Trash. Full current distribution and
unprivileged receiving with a resolved CLI remain separate.

Intel macOS development notice follow-up ada44b0ca717c063b90cb9ae704f95602f5066dc
(based on 6eba8062) adds the 15 license texts declared by the exact CPython
3.15.2 Intel full-build metadata. Both upstream archives and all committed
notice blobs matched the recorded digests. The existing builder selects only
its target notice tree on macOS-x64, Windows-x64 and Linux-x64. This is a
local source result, not an assembled package or a matcher admission.
The authenticated stock Intel install-only archive has 1,802 members and an
x86-64 Mach-O interpreter. Its site-packages is populated by README.txt, pip
and pip-26.3.dist-info, with three pip launchers. It is not a stdlib-only
input. Prepare a separate stdlib-only projection, accounting for every excluded
file and comparing preserved members byte-for-byte. Keep the upstream archive
intact and retain the existing builder rejection of the unprojected tree.
Source layout follow-up e88c8b21cda3c0733d226a8f8b624f02ebea2f9f adds a regression for exact
Intel notice selection and applies the existing build and refusal tests:
15 tests plus 62 subtests passed (evidence SHA-256 43cd10e5f57514ac5fb4cc26f40b2bbcbf0bc04423b24b370e4da06104a2a397).
Native execution is still unverified for this archive.
Next: Distribution owner qualifies the exact runtime tree and isolated
non-root receiving on Intel macOS. Qualify the Rust matcher admission
separately through the shared launcher, preserving the refusal checks.

**B - UI acceptance.** Before code on a material interface change, a UX owner
delivers the existing UX contract and traceable UXA -> acceptance criterion ->
observed evidence. For a material visual decision, accept a render or exact
accepted visual reference under the relevant constraints before code. Use a
walkthrough for changed behavior and keep native runtime proof separate. Verify interruption, recovery and
preserved input when applicable. Reuse stock behavior; justify overrides. The
architect settles changed boundaries before acceptance of dependent UX. Use NablaWorkbench #3/#4 as distinct native and prototype
evidence, not a like-for-like release comparison. Test geometry, labels, focus,
keyboard and overflow across useful states, narrow sizes, long text and scaling.
E.g. a widened busy status slot can pass Workbench's final screenshot and focus
policy assertions while moving the action target; check the actual busy state.
Use offscreen/headless by default; use an isolated native display only for a
property that depends on it. Images alone do not qualify behavior.

**User-controlled preferences.** For persistent behavior meant to be user
configurable, the product/design owner specifies its scope, default and whether
it can be changed, reset or disabled. UX specifies a discoverable control and
feedback in the appropriate built-in surface: app-wide preferences such as
language and theme are reachable from Settings; document or workspace choices
belong to their own scope. Reuse the existing control surface, not a duplicate
toggle for every feature. For OS- or admin-managed values, identify the actual
owner and explain where it can be changed or why it cannot. Engineering wires
the real state, and QA starts at the ordinary UI entry: find the current value,
change it, observe the effect, reopen or restart when the choice should persist,
and restore the default or disable it where supported. A hidden command, a
config-file edit or an API-only test does not prove that the user can do this.
A missing control for a promised user choice is incomplete delivery.

**Current native skill-selection qualification.** Local `f429c424`
binds the selected profession skill to its file snapshot and precedence.
Edits, missing inputs, access failures and a newly preferred candidate
require a new selection; a change to an unused lower-priority candidate
does not. The change passed 81 tests and 12 subchecks. Combined source
`595b50d5` with exact host model/effort observation passed 109 tests
and 45 subchecks. This verifies a current choice before dispatch, not
model reading, real host handoff or #71 skill resolver receiving.

**C - quality-first ranking.** Lead supplies the expected result and risk; the
resolver keeps the real task class, then applies deterministic ranking. Keep
recommendation, exact supported pairs, authorization and execution distinct.
Astra High is a preferred independent option for consequential planning,
architecture, broad audits, difficult behavioral bugs, and novel mathematical,
physical or algorithmic decisions. Astra Extra High is available when coupled
invariants, high uncertainty, irreversible decisions or unresolved material
disagreement justify it. No forced Astra on routine work; no cheap-first or
extra paperwork merely because the chosen profile differs from the default.
Track explicit availability, authorization, recommendation and observed execution
separately, including Fast if observed. Do not infer supported pairs from two
independent inventories or silently substitute a weak model. This does not
change Lead selection or provider authorization. If the preferred tuple needs
exact approval (e.g. ordinary planning or engineering outside current scoped
Astra routes), show it as pending, not resolved. Never relabel the task for quota.
Astra need not run High before xhigh when the initial evidence warrants xhigh.

**Skill-open evidence.** A selected, current skill is not an open. Codex
[emits its implicit signal before command preparation](https://github.com/openai/codex/blob/rust-v0.173.0/codex-rs/core/src/tools/handlers/unified_exec/exec_command.rs#L157-L174).
The existing #71 probe candidate `bab44569` checks a recorded terminal
App Server item tied to the selected asset and exact agent thread, turn and
item. A failed, empty, truncated, unrelated or contradictory read does not
confirm opening. The full matching terminal output proves returned text,
not delivery into the model context or application of its instructions.
The 17 tests and 22 subchecks used fixtures only; no new live run is implied.

**D - bug hunting and review loop.** Read the matching skill before diagnosis.
Start with a falsifiable violated invariant and the last verified fact. Group
only findings with a shared demonstrated cause. Fix at that owner, run reported,
normal, neighbor and negative/regression cases. Two independent internal
reviews by nonauthors, preferably different models, produce independent first
verdicts before seeing each other's results and challenge them with
counterexamples. Settle disagreements with the smallest discriminating check;
retain dissent/unknown if evidence remains insufficient. Reuse unchanged proofs; rerun affected angles for a bounded material delta.
Do a full round when explicitly requested or when required baseline coverage
cannot support the gate. A bounded routine change does not inherit a formal
multi-lane review gate merely because it appears in this queue. An advisory reviewer cannot replace an
independent verdict. Read-only audit findings do not authorize gated actions.

**H - batch protocol.** First trace the whole chain on a local pilot using the
existing test runner; validate controls, observability and result retention
before starting the batch. Inventory all installed roles, skills, hooks and workflow routes; map each to
applicable deterministic, local-model or native checks, or explain N/A, blocked
or unauthorized. Avoid a full Cartesian product. Run no-model controls first.
Use identical prompts/inputs for baseline and changed arm, only one behavioral
variable at a time, with negative cases and an untouched holdout selected before
scoring. Measure skill access, role admission, hook firing and behavior
separately. Qualify the final composition independently of ablation pairs. Put verified fixtures in the repo. Report
unique eligible cells and exact matrix size; report attempts and retries
separately. A valid wrong answer is a failed cell, not invalid transport. Persist manifest, revisions, model settings, output and terminal
state; resume missing cells, do not erase failures or double count. Use local
Qwen 14B non-thinking as baseline, thinking selectively and 0.6B thinking as
non-priority floor within its approved run scope. Log generation progress and distinguish time/length/transport
from valid answers. No cloud benchmark without its own approval. Retain discretionary hooks only when useful evidence supports them; favor
precise non-blocking guidance. Preserve checks required by real operation guarantees. Measure quality, false prompts, elapsed time
and cost per accepted result, not first-response speed.

**Current workflow matrix.** [PR #71](https://github.com/applicate2628/Orchestrarium/pull/71)
owns the [case inventory](https://github.com/applicate2628/Orchestrarium/blob/23f331c18cda8728b4a1d114971fec5e6aa7c6a9/tests/fixtures/workflow-qualification-matrix-20261127.json):
272 planned cells (96 offline and 176 local Qwen 14B non-thinking). The
eight added pairs cover invariant acceptance, distinct guarantees, discoverable
settings, busy-state layout, critical versus ordinary model ranking, actual
skill-read evidence, review disagreement, and work-item closeout. Their
only intervention is the exact policy paragraph from the relevant source;
they are not proof of live hook, resolver, GUI, or publication behavior.
Use the separate native and deterministic checks above for those mechanisms.
Keep the confirmed invariant wording in [PR #80](https://github.com/applicate2628/Orchestrarium/pull/80);
store paired outcomes and provenance in #71 rather than duplicating the
matrix or results here. Finish the core fixes and open tickets before expanding
the batch beyond this scoped Wave delta. Do not promote a fixture to a
discriminating regression until its observed contrast is verified.

**First verification pass.** Start D with `python -m pytest -q
tests/test_review_loop_state_v2.py`. Start B/C with `tests/test_resolve_agents_mode.py`
and `tests/test_resolver_install_contract.py` plus the decision fixtures; E with
`tests/test_work_items_state_checker.py` and `tests/test_python_validator_runtime.py`.
A uses `tests/test_publication_safety_scanner.py`,
`tests/test_publication_gate.py`, and the affected actual-host fixture;
ProcessRunner's Windows owner suite is `tests/test_process_runner_windows_owner.py`.
For each new case, keep its discriminating failure and exact corrected result
with the owner. A scope-level source PASS is not a release or installed PASS.

**Remaining audit classes.** Under A/F: publication relative-path resolution,
range selection, scanner scale/settlement, parent/child exit and FD/handle
ownership, receipt continuity, disjoint migrations and linked uninstall. Under
B/C: live projection shortcuts and heavy fallback, stale skill fingerprint,
invalid role/report shape, model availability/effort. Under D/E: fresh result
admission, currentness, premature traversal and finite timestamp validation.
Keep Copilot repeated-delta retention with its existing receiving owner. Preserve
the old evidence; group repairs by class while preserving each ticket's own
closure criteria.

## Current delivery order and completed work

Historical November 24 checkpoint. Use the active queue above for pending work.

Use three delivery steps. Keep the detailed evidence with each existing owner;
this register does not create a second implementation tracker.

1. **Reconcile and correct the source at its existing owners.** Preserve the
   [historical tagged standalone pre-SDK baseline](https://github.com/applicate2628/Orchestrarium/tree/baseline-pre-sdk-2026-11-23)
   after [PR53](https://github.com/applicate2628/Orchestrarium/pull/53) and the
   merged receiver-history correction [PR55](https://github.com/applicate2628/Orchestrarium/pull/55).
   Keep the small [PR54](https://github.com/applicate2628/Orchestrarium/pull/54),
   [PR56](https://github.com/applicate2628/Orchestrarium/pull/56),
   [PR57](https://github.com/applicate2628/Orchestrarium/pull/57),
   [PR58](https://github.com/applicate2628/Orchestrarium/pull/58),
   [PR59](https://github.com/applicate2628/Orchestrarium/pull/59),
   [PR60](https://github.com/applicate2628/Orchestrarium/pull/60) and
   [PR62](https://github.com/applicate2628/Orchestrarium/pull/62) follow-ups at their
   existing owners. Reconcile the dated release entries and verify the combined
   governance, source projections and selected audit modes. Retain the cancellation
   corrections at the scanner and SDK worker owners, and the uninstall control-state
   drift correction
   ([PR61](https://github.com/applicate2628/Orchestrarium/pull/61) for the current
   installer, with the SDK receipt path retained in PR19);
   regression tests must distinguish the old failure from completed cleanup or
   preserved state. Keep the same-owner installer update/retirement correction
   ([PR63](https://github.com/applicate2628/Orchestrarium/pull/63)) and the initially
   absent ledger read correction ([PR64](https://github.com/applicate2628/Orchestrarium/pull/64))
   with their existing owners. Carry only applicable deltas into SDK and retain
   each correction's own receiving evidence.
   Keep inherited lifecycle corrections as separate commits in the focused
   [PR65](https://github.com/applicate2628/Orchestrarium/pull/65) follow-up from main:
   staged-successor budgets, multi-bug rollback ownership,
   restricted topology observation, selected close subjects, legacy-parent
   compensation, pending-receipt settlement, historical PASS custody and empty
   scratch namespace currentness.
   Keep bounded Git status ordering in the separate repository-transfer
   [PR66](https://github.com/applicate2628/Orchestrarium/pull/66). Carry applicable corrections into SDK;
   they do not expand PR64's initially absent ledger scope.
   Keep shared test-only capability and target-order corrections in
   [PR67](https://github.com/applicate2628/Orchestrarium/pull/67), separate from
   installer behavior changes; SDK's receipt finalizer assertions remain local
   to its own integration.
   Reconcile SDK with current main using one integrated candidate,
   retaining current receiver/progress checks, exact ownership and rollback, and
   the selected-client installation contract. A conflict-free Git tree alone is
   not integration evidence.

2. **Qualify the selected releases in dependency order.**
   [PR21](https://github.com/applicate2628/Orchestrarium/pull/21) owns the independent
   Rust scanner slice, which releases before SDK. Verify full findings and receipt
   parity, both Git object formats, a small delta over large receiver history and
   large new disclosure, progress, interruption/resume, resource settlement and
   actual receiving on supported installation targets. Existing primitive probes
   do not qualify the complete scanner or permit lower protections. In parallel,
   [PR19](https://github.com/applicate2628/Orchestrarium/pull/19) and its
   `docs/sdk-execution.md` own SDK offline, package, platform and failure-path
   qualification; its release follows the selected Rust slice. Historical native
   runs apply only to their recorded source and route. Any further provider calls
   or installed receiving retain their own authorization. [PR18](https://github.com/applicate2628/Orchestrarium/pull/18)
   remains the historical design/evidence reference. [PR17](https://github.com/applicate2628/Orchestrarium/pull/17)
   independently qualifies PowerShell, POSIX and optional npm delivery of the same
   accepted platform payload through the existing installer. Do not bundle provider
   SDKs, create another installer or turn unrelated platform/migration work into a
   prerequisite without a demonstrated dependency.

3. **Close verified outcomes and continue the remaining product work.** Verify
   installed receiving wherever an open ticket requires it, then archive only the
   ticket whose actual closure conditions are met. Preserve unknown historical
   run outcomes. Native-role lifecycle, task-specific selection, empirical
   quality/cost feedback, conditional stopped cross-host continuation and optional
   preferences remain independently scoped outcomes 2, 3, 4, 6 and 7 below. Move
   optional instructions to on-demand guides only after checking installed entry
   points. Keep the Orche rebrand and English README/instruction cleanup separate
   from scanner/SDK qualification, preserving historical names and compatibility.

The SDK integration keeps one authored skill catalog and independent ordinary
copies for selected clients, as already specified by PR19 and PR17. Existing
shared installations are migration inputs: preserve their referents and foreign
state, use explicit selected-client migration, and refuse a transition that
would silently change an unselected client. Main's newer hook, transaction,
Windows access-rule and publication protections must survive that reconciliation.
This is a source integration contract, not evidence that a working installation
has been migrated or that a live provider route has been qualified.

Task-first ranking and scoped Astra authorization (PR43), latest confirmed model
families only (PR44), and exclusion of Low for every active choice (PR45) are
merged source changes, not remaining 2.0 implementation. The current Codex families
are Luna 6, Terra 6.1, Sol 6.2 and Astra 6.2. Existing role/task/host/approval
controls still apply. Do not substitute old examples or historical profiles for
the live policy. Completed routing changes do not prove a full comparative
quality/cost audit: outcome 4 below remains separate evidence work.

The critical checkpoint slice adds scientific author selection and risk-based independent review to the
existing Codex ordinary selector, without changing the Lead, default role pins,
or approval policy. See [Critical review checkpoints](../src.codex/skills/lead/operating-model.md#critical-review-checkpoints).
Installed selection and native role receiving are separate acceptance evidence.

The role-lifecycle remainder (outcome 2), conditional comparison mechanism
(outcome 3), stopped cross-host continuation (outcome 6) and optional named
preferences (outcome 7) remain independently scoped future outcomes. They do not
block current SDK delivery without an identified dependency. Rule-volume reduction
belongs to the successive SDK/Rust transitions, not a new pre-SDK rewrite.

The merged PR31 Windows replacement-security correction is historical. Do not
conflate tagged source, isolated installation checks and actual receiving on
any target with SDK or model-ranking completion.

### 2026-11-24 audit context

The earlier audit applied 28 relevant skills across four work lanes: integration
and governance, SDK runtime, installer, and scanner/release review. Applicable
PR54/56/57/58/59/60/62/64 changes were incorporated into the then-local PR19 candidate;
their existing PRs retain standalone ownership and receiving evidence. Detailed
integration findings stay with PR19, complete Rust scanner qualification with
PR21, and scanner cancellation and source-mirror corrections with PR60. This
plan records their sequence without creating another tracker or implementation PR.

The scanner follow-up also corrects a reproduced Linux deadlock between the
content reader and prior-disclosure process owners. It serializes their
ownership while retaining complete settlement, cancellation and deadline checks;
the original edited-blob case now completes on both applicable source branches.
Historical-custody admission exposed an SDK error-mapping regression under an
explicit event limit; the focused correction preserves the existing typed
refusal and caller ceiling. These are source corrections within step 1, not
new release workstreams.
The empty-scratch correction retains exact namespace/absence observations until
transaction completion without reinstating a historical-ledger veto for ordinary
close. Foreign late arrivals remain preserved; completion and rollback reports
distinguish the boundary at which the change was discovered.

Focused offline source checks passed for provider projections, shared governance,
scanner cancellation, Git object reads in both supported formats, and ledger
absence/currentness.
Native Windows runs supplied failure evidence used for focused corrections.
Recorded checkpoints include the real Claude install/reinstall fixtures and
linked-root receipt checks, Codex repeated and linked-root installations, exact
rollback and drift refusals, detached validation and selected public-output
checks. These are bounded results on recorded source revisions, not additive
suite totals or proof of the working installation. Interrupted runs without a
final result retain only their recorded partial observations.

The original 627-case lifecycle selection now has completed-attempt evidence
for every selected identity; all last 37 non-publication and eight publication
modules completed as well. Recorded failures and skips remain part of that
evidence, so these coverage statements do not mean a green combined suite.
All 495 originally selected modules have execution or collection evidence.
The shared lifecycle fixture port separately passed all 44 expanded cases on
the main-based candidate, retaining its own source/test hash bindings.
The repaired native legacy creator case reached recovery and passed on its
recorded source. At that earlier bounded native checkpoint, 14 class cases were
unexecuted. The later full `e8edb957` attempt completed all 32 methods across its
initial run and unfinished tail: 29 passed and three failed. Those failures and
their separate corrections remain part of the evidence below; the old unexecuted
count is not a current inventory.

At the earlier Rust checkpoint, 16 native primitive tests and framing/composition
comparisons passed, but the complete matcher could not compile offline because
`pcre2` was absent from that dependency cache. A guarded PR update also stopped
at authentication before the native callback, supplying no callback acceptance
or published-ref evidence. The unavailable dependency and authentication refusal
are historical blockers, not the current build or GitHub access status.

**Publication and receiving checkpoints, 2026-11-24.** The initial successful
publication checkpoint comprised authenticated GitHub command-line access and
eight guarded branch updates through the
[native Git publication path](target-local-publication.md), with fresh Version 3
and Version 4 checks and exact destination-ref readback. At that checkpoint,
PR54 merged as `b19ba4b0df3cdfdf14bc7a7bc616c3f6de5878f1`. Subsequent recorded
main acceptances include PR56-PR65 and
[PR68](https://github.com/applicate2628/Orchestrarium/pull/68); the existing PRs
retain their own source and receiving authority. SDK checkpoint `e8edb957` was
published through that path. Publication, merge and qualification remain separate;
existing remote-carrier restrictions still apply.

On PR21 source `0aa242623109d684a5b2be81a04cb806bfa1a81c`, five native matcher
tests and 38 complete Python/Rust scanner comparisons passed across 16 existing
methods and both Git object formats. An earlier bounded harness timeout remains
recorded; unfinished methods completed separately. The local combined candidate
`cee7521eca8e7d6aa5bcb21dc712eb035e22b632` passed independent integration review
and 19 native callback/progress/timeout receiving cases. At that earlier
checkpoint, standalone Windows runtime-library portability, other supported-host
qualification and acceptance of a working installation were still unqualified.

Later selected Windows x64 qualification used matcher worker `dd6c996f` with a
statically linked C runtime (CRT) and scanner source `cee7521e`. Five Rust tests,
62 complete Python/Rust comparisons (31 each for Git's SHA-1 and SHA-256
Secure Hash Algorithm formats), and five actual native Git scenarios passed;
the native callback scenarios used SHA-1, while SHA-256 was covered by complete
scanner comparisons. Final retained pre-SDK package source `8d1342e0` (tree
`55235639`) preserved that same worker, its verified notices and ten exact scanner
roles, with all 644 application files matching the selected source. Assembly,
retain-only operation, real read-only entrypoint help and retained-matcher
ownership readback passed. These source-bound checkpoints do not establish other-host
portability, complete large-project workload qualification, the SDK bundle, or
activation in the working installation. The existing Rust and SDK owners retain
those remaining boundaries; overlapping test selections are not added.

The three original `e8edb957` legacy failures received separate public-admission
(`143a1a8f`) and directory-origin (`d92a74e2`) corrections, with independent source
review and focused native receiving. The main port at `218d2f85` and selected SDK
source `7f9ad79a` retain their own receiving evidence. Original failures remain
preserved, and older partial intents are not automatically repaired. Detailed
source-bound counts, root-observation checks and remaining limits stay in the
[SDK execution record](sdk-execution.md#corrections-and-bounded-verification).
PR19 and PR65 retain their respective implementation authority; these checkpoints
do not establish combined full-suite, installed or provider acceptance.

Earlier attempts left six isolated Linux verifier cases unqualified because
`pytest` was unavailable to their required `-I` child; optional official ACP
dependencies were also unavailable in their recorded collection attempts. Two
earlier POSIX socket-boundary attempts stopped at socket creation before their
downstream special-file checks. These are historical environment observations,
not current-host diagnoses; the unqualified cases retain their own evidence gap.
No dependencies were installed or paid providers called for the later source
qualification. Full release qualification and actual installed receiving remain
with their existing owners in step 2.

## Open ticket closeout

This is an index into the existing shared bug inbox, not a second tracker.
The ticket owns its detailed evidence and disposition. Reconcile that record
before work; archive it only after verifying its actual closure conditions.

**Table 1. Open tickets, existing owners and closure evidence.**

| Ticket | Owner / next action | Closure evidence |
| --- | --- | --- |
| 2026-11-21 publication commit-message diagnostics | Native scanner, PR21; tagged diagnostics are historical completion of the original symptom, not the later scalability follow-up. | Current installed proof for the full agreed large-history, interruption/resume and receipt scope. |
| 2026-11-21 machine-path review | Lead/publication workflow, PR57; previously accepted content remains subject to the existing receiver and review scope. | Merge and verify the on-demand guidance at the intended Lead installation. Keep broader decision reuse separate. |
| 2026-11-23 active-only audit summary | Work-item checker, PR58. | Verify installed failure summaries in both modes with unchanged counts and exit status. Do not infer the six historical run outcomes. |
| 2026-11-21 R7 private output capture | Windows private-object owner with NablaMesh capture consumer. | Verify the supported capture and failure/cleanup contract; exact receiving and a new diagnostic run require their own authority. |
| 2026-11-21 Windows Job first settlement failure | ProcessRunner / Windows Job owner. | Demonstrate that the actual first failure survives finalization and is distinct from the child result; do not infer a cause for an unattributed run. |
| 2026-11-21 Windows Job handle preparation | Windows Job request/receipt owner. | Qualify exact request admission and an authoritative pre-create result with no child start; preserve ambiguous historical outcomes. |
| 2026-11-14 Windows Job close-on-pending | Existing capture/application owner; Global Lead helper is a matching source surface, not confirmed incident ownership. | Resolve ownership, verify pending versus settled outcomes and cleanup on the affected path, or document the verified external disposition. |
| 2026-11-04 standalone Codex instruction budget | Instruction installer and governance owners; deferred until after Rust/SDK. | Verify standalone installed loading and behavior without relying on a global install or raising limits. |

The already archived receiver-reachability defect (PR55) stays closed.

## Goal and boundary

Deliver better task-specific orchestration: choose sufficient admitted model/effort
profiles, add complementary expertise when useful, learn from verified outcomes,
complete the separately admitted native-role lifecycle, and retain safe future
continuation across hosts. Preserve functional ambition, not every mechanism from
earlier drafts.

npm distribution is owned by [PR17](https://github.com/applicate2628/Orchestrarium/pull/17),
and native Rust operations by [PR21](https://github.com/applicate2628/Orchestrarium/pull/21),
not the 2.0 release. Both are independently based on main. Outcomes 1 and 5 below retain their disposition and historical numbering,
not duplicate design or delivery obligations. Their qualified slices may ship in
current versions; 2.0 does not wait for them unless a selected outcome demonstrates
a concrete dependency.
This is the canonical scope, status, dependency and acceptance register for the
remaining 2.0 outcomes (2, 3, 4, 6 and 7), with external-project dispositions retained.
The [focused routing design](superpowers/specs/2026-09-04-adaptive-lead-model-routing-v2-design.md)
owns the proposed comparison contract, not the whole 2.0 roadmap. Current
[shared governance](../shared/AGENTS.shared.md), [Lead contract](../src.codex/skills/lead/SKILL.md),
[role policy](../shared/role-routing-policy.v1.json), [resolver](../scripts/resolve-agents-mode.py)
and [installer](../scripts/production_installer.py) remain the live owners.

**Change-Surface Contract**

- Intended change surface: this plan, the focused routing design, docs index and release note.
- Approved seams: remaining 2.0 product planning, external-project disposition, and a proposed advisory comparison at existing discovery → Lead → resolver boundaries.
- Protected surfaces: all runtime code, tests, schemas, installed packs, configuration, persistence, execution, review and publication gates.
- Blast radius: documentation only; no external contract or persisted-state migration.

Product Manager owns scope decisions; Lead sequences admitted delivery; Architect
owns any later structural boundary. The named specialist in each item owns its
future artifact, not new authority. Existing required independent reviews remain.
An unresolved decision blocks its dependent work only. Deferred does not mean
cancelled, and a proposal is not a commitment to a particular implementation.

## General mechanisms, revisable plans

Current shared governance already requires general solutions for unfamiliar
contract-valid scenarios; 2.0 does not introduce that rule. An unfamiliar task should
normally require new data and a revised plan, not a core branch, status or exception
list. Lead already revises sequence, grouping and
parallelism at plan checkpoints; this is not a new engine. Preserve accepted goals,
criteria, ownership, authorized effects, budgets, useful results and unresolved
obligations. Methods may adapt; material boundary changes use existing controls.
Replanning never resets retry lineage or waives required review and safety rules.
Parallelize independent read-only checks, hashing and tests only within explicit
worker/resource bounds; serialize writes to the same authoritative state and respect
dependencies. Collect results in deterministic order, propagate failures and settle
workers on cancellation. More threads are not a guarantee of lower total cost or
latency; compare against a measured baseline before claiming an optimization.

Instructions are not enforcement, and adding prose is not a reliability fix. The
recommended design is a short invariant core with task-relevant detail, without
hiding mandatory constraints, arbitrary token limits or a new context service.
For each critical property, distinguish within its existing design and acceptance:
- What the actual operation/host owner enforces before the effect, on which paths.
- What independent result readback or domain verification establishes afterward.
- What remains agent judgment or an uncontrolled-path limitation.

Prefer an existing operation that makes the valid path straightforward over manual
step lists, a hook per rule or new states. A supported alternate entrypoint must
preserve the same effect contract; a bypassable helper, advisory resolver or prompt
cannot establish machine enforcement. Direct host calls, shell or edits outside a
controlled boundary remain explicit limitations, not guarantees supplied by a
wrapper. The [Codex addendum](../src.codex/AGENTS.codex.md) explicitly records
incomplete edit-hook coverage and behavioral, not host-enforced, tool isolation.
Admit a concrete missing boundary separately if needed; do not prescribe a universal
gate or claim all semantic judgment can be automated.

Missing a scenario template is not itself a blocker when capability, permission
and evidence suffice. A real blocker holds dependent effects; independent work
continues unless actual shared-state or containment risk requires a wider stop.
Domain checks remain essential: proofs, software tests and installed readback are
not interchangeable. No runtime root cause is established by this plan.

## Existing foundation and known limits

- Exact native profile admission, task classification, host filtering, ready-lane
  scheduling, execution provenance, independent review and receiving already have
  owners. Reuse them; 2.0 does not introduce a second scheduler, registry service,
  ledger, policy authority or approval pipeline.
- External `auto` already uses task/lane-specific Codex/Claude priority profiles.
  Configured priority is not current comparative evidence: the
  [routing evidence notice](routing/full-v2-hard-r2-routing-evidence-2026-05-01.md)
  explicitly marks carried-over rankings `ASSUMPTION (UNVERIFIED)` after model
  changes. Requalification and measured preference are separate from permission
  and actual execution availability.
- Kimi is explicit-only through fixed `kimi-code/k3`, for policy-admitted read work
  or scoped engineering mapped to the existing external worker. It remains
  independently verified, nonauthorizing and outside `auto`. Grok is a
  classifier-only policy realization with execution unavailable, not an enabled
  worker. The [external dispatch contract](../src.codex/skills/lead/external-dispatch.md)
  controls real paths. A native-profile comparator cannot automatically cover them.
- [PR62](https://github.com/applicate2628/Orchestrarium/pull/62), merged on
  November 24, reconciled the `externalProvider` comment in
  [defaults](../shared/agents-mode.defaults.yaml) with the existing Kimi read and
  scoped-worker contract in [provider realization policy](../shared/role-routing-policy.v1.json).
  Configuration values, route admission and execution permissions are unchanged.
- [Installation rules](../INSTALL.md) retain limited create-only/hash-pinned native
  role handling and reserve broader adoption/update/deletion/reclaim for 2.0.
  [Runtime limitations](../README.md) include unavailable generic Windows command
  execution, unavailable generic POSIX Process Runner Version 1, and a source-only
  durable operation store and route activation registry. The historical Rust-to-2.0
  deferral in those runtime docs is superseded for sequencing by the independent native Rust
  project, not by enabling any unavailable path. These are repository facts, not
  provider guarantees or proof of behavior in a particular installed environment.

## Outcome register

### 1. npm skill-pack distribution

**Disposition:** extracted into the
[independent npm distribution project](https://github.com/applicate2628/Orchestrarium/pull/17); not a 2.0
release deliverable or prerequisite by default. Toolchain Engineer and Product
Manager retain package ownership there, including the unresolved package contract,
runtime prerequisites and installer-safe delivery. Consume outcome 2 only for
package actions that actually require its expanded native-role lifecycle.

### 2. Fuller native-role lifecycle

**Status:** explicit 2.0 remainder, partially served by today's limited installer.
**Owner:** Toolchain Engineer at the existing production installer.

Complete the admitted adoption, update, deletion and reclaim cases without taking
ownership of customized or ambiguous files. Today's source manifest is validation,
not proof of installed ownership; current narrow stock migrations do not establish
a general lifecycle. [README](../README.md) and [INSTALL](../INSTALL.md) explicitly
reserve the remaining work for 2.0. This is a capability gap, not evidence that
today's conservative refusals are unsafe.

**Recommended option:** extend the existing native-role planner and transaction
with recorded ownership reconciled against observed and desired state. Reuse the
canonical-skill reconciliation principle, not its skill-specific function or
receipt assumptions. Role files, configuration registrations and ownership evidence
form one coupled change; retain current rollback/readback. Update or remove only
proven-owned, unchanged content within the authorized transition. Foreign files
and unrelated configuration remain intact; filenames do not prove ownership.

**Alternatives and open decision:** continuing stock-hash migrations is the smallest
short-term bridge, not the general lifecycle. Legacy installs need explicit adoption
or refusal where evidence is missing. Versioned directories with pointer switching
would change provider paths, overrides and cleanup; do not prefer that larger design
without evidence. Define adoption/update/deletion/reclaim semantics with the existing
owner. Native-role removal is not whole-pack uninstall or shared-skill ownership.

**Acceptance:** independently read back files, registrations and ownership together;
probe managed rollback, customized or foreign roles, legacy adoption and repeated
apply. Existing transaction rollback does not prove crash-atomicity: test restart
after abrupt termination/power loss, reconcile partial persisted state before retry,
and preserve foreign changes. Reuse the existing owner, not a new recovery service.
New ordinary roles/releases should be data, not a migration branch each time.
Verify global/project and provider differences where they affect the accepted contract.
The independent npm distribution project consumes this owner only where its
package actions require this expanded lifecycle; it does not add a second package
state manager or make all distribution work depend on outcome 2.

### 3. Task-specific exact-profile choice and complementary work

**Status:** implemented task-first admission/routing foundation; a further measured
comparison mechanism remains conditional, not a replacement ranking project.
**Owner:** Lead, with any comparison extension at the existing resolver caller seam.

Compare already-admitted exact model/effort choices for a concrete task, and compare
whole useful routes rather than one universal model winner. Keep quality, scope
coverage and independent challenge ahead of cost and latency. Retain useful coverage
of the admitted task, different methods and falsification without mandatory role rosters or
provider-family quotas. Follow the [routing design](superpowers/specs/2026-09-04-adaptive-lead-model-routing-v2-design.md)
for eligibility, uncertainty, evidence and accounting semantics.

**Next decision and dependencies:** identify a real caller and walk its discovered
options through Lead into the actual resolver. Accept evidence inputs and output
consumer before coding. Prefer existing Lead judgment and its recorded rationale;
a pure comparator is conditional on demonstrated repeated comparison needs. Item 4
supplies comparative evidence, not new execution permission.
External comparison separately needs the real provider admission/availability path.
Insufficient comparative evidence need not prevent Lead from making an explained
admissible choice; it must not become a fabricated ranking or capability assumption.

Provider follow-through stays explicit: Lead and the existing external-routing
owner must requalify current Claude/Codex profiles before claiming measured
priorities. Evaluate Kimi only within its currently admitted explicit route; Product
Manager and the routing owner must separately decide, from evidence, whether any
future `auto` inclusion is wanted and admissible. For Grok, the existing adapter
and routing owners must first establish a concrete available execution path and
admission contract before comparison or consideration for `auto`. None of these
steps is automatic promotion, permission to launch, or a promised new integration.

**Acceptance:** useful task-specific rationale and bounded complementary assignments;
no extra admitted profiles, scope, fallback or authority; explicit insufficient or
incomparable evidence; whole-route cost including failed attempts and required
review; unchanged resolver/host controls. No claim of improved selection before a
matched comparison supports it.

### 4. Empirical evaluation and curated outcome feedback

**Status:** retained outcome; current-family advantage unverified.
**Owner:** QA Engineer with the relevant mathematical, scientific, engineering and
review specialists; Lead owns acceptance of routing evidence.

Use representative NablaCAD tasks in mathematics, numerical methods, C++,
computer-aided design (CAD), user interfaces (UI), review and recovery. Compare
matched task/input/acceptance conditions and record exact profile, harness, tools,
permissions, task context and observation date. Use fixed acceptance oracles and
held-out tasks where applicable; report sample size, post-review defects, omissions
and rework. Evaluate correctness, coverage, independent defect discovery and
accepted-result quality before economics. Include
all attempts, repeated context, correction, review and integration in cost/time;
keep unknown or incompatible units explicit rather than manufacturing savings.

**Next decision and dependencies:** select a small representative corpus and its
acceptance oracles, admissible candidates, data permissions and approved budget.
Existing runs may supply evidence where applicable; new provider or paid runs are
not authorized by this plan. Start evaluation design alongside item 3, then use
verified results to judge whether a comparison mechanism earns its complexity.

**Acceptance:** reproducible matched evidence, unsuccessful and abandoned attempts
included, with uncertainty and limitations visible. Curate accepted outcomes into
later decisions through the existing run journal and [curated lessons](lessons.md),
not a new learning subsystem. Keep run facts distinct from generalizable lessons,
with provenance and expiry or invalidation after model, harness, tool, permission
or material task changes. Negative results must not disappear through success-only
selection. No autonomous policy
promotion, background learning service or universal provider ranking follows.

Optional independent blind proposals, named-artifact cross-critique, Lead synthesis
and empirical arbitration may help demanding cases. Reuse the existing independent
review route: do not impose extra stages, new roles, peer-chat infrastructure or
mandatory paid reviews. Tests, proofs, counterexamples and measurements resolve
checkable disagreement; majority agreement does not establish truth.

### 5. Hybrid SDK coordination, native operations and portability

**Disposition:** extracted into the
[Historical SDK design PR18](https://github.com/applicate2628/Orchestrarium/pull/18),
[SDK implementation PR19](https://github.com/applicate2628/Orchestrarium/pull/19) and
[npm PR17](https://github.com/applicate2628/Orchestrarium/pull/17) and
[native Rust PR21](https://github.com/applicate2628/Orchestrarium/pull/21),
together with outcome 1. Each owning document retains its own boundaries and
qualification; the two projects are independent, not stacked PRs. Lead and
existing operation owners retain their responsibilities. Qualified slices may ship
in current versions; no runtime migration or provider activation follows from this
2.0 plan, and no duplicate implementation is retained here.

### 6. Safe cross-host continuation

**Status:** retained, deferred future direction; not a comparison prerequisite.
**Owner:** Lead for admission; Architect and existing persistence/receiving owners
for the eventual boundary.

The existing [manual repository transfer](../src.codex/skills/manual-repo-transfer/SKILL.md)
contract already covers portable/local inventory, writer freeze and verified restore;
Lead already has a recovery contract. Preserve dirty/staged/local-only state as applicable,
without forcing a clean commit or copying credentials as project state. The gap is
verified orchestration-aware continuation, not inventing archive transfer.

**Recommended first option:** connect existing transfer and Lead recovery for an
explicitly stopped handoff: verify prior writer stop/exclusion, received artifacts,
open obligations/dispatches, current host capabilities and the next admissible step.
Reuse existing records; do not add a transfer service by default. An unknown external
job outcome must be reconciled before retry, not interpreted as a fresh start.

**Alternative and open decision:** decide whether stopped handoff meets the actual
need. Live/concurrent takeover remains conditional and retained, not cancelled.
If the old host could resume writes to the same authoritative target, a claimed stop
is insufficient: require verified exclusion. Live takeover requires atomic ownership
change and commit-time rejection of stale writers; local locks or a ledger alone do
not prove it. The independent native Rust project is a dependency only
if the chosen scenario requires a qualified runtime extension; extracting outcome 5
does not admit takeover or block stopped-handoff work by default.

**Acceptance:** restore accepted context and outstanding obligations; reject stale
results and unsupported concurrent takeover without changing ownership. Verify old-
writer exclusion, capability changes, interruption/recovery, cancellation and terminal
settlement at actual owners. The [routing design](superpowers/specs/2026-09-04-adaptive-lead-model-routing-v2-design.md)
retains this boundary without imposing a new lease, registry or ledger service.

### 7. Optional named policy preferences from PR #5

**Status:** unresolved optional product decision, not a mandatory framework.
**Owner:** Product Manager for need; existing instruction/handoff owner if retained.

The old proposal packaged two named choices: `lean-implementation` and
`complexity-review`, for lean implementation and complexity-focused review. Simplicity, smallest coherent fixes, owner-first changes
and independent architecture review already belong to mandatory governance. They
must not become optional switches. Ordinary scoped instructions can already request
extra review focus.

The recommended option now is ordinary task-specific instructions, not a selector.
The unresolved distinct capability is persistent named opt-in preferences, narrowed by
project restrictions and applicable task/provider context. Decide whether that
convenience solves a recurring need before retaining a selector. Persistence and
context filtering are not equivalent to generic prompt text; do not call them
implemented merely because ordinary instructions work today.

**Dependencies and acceptance if retained:** define the actual choices and consumer;
no selection leaves prompts unchanged, projects may restrict but not enable choices,
malformed owned restrictions fail visibly, and explicit selection still respects
restrictions. Optional guidance cannot weaken governance or grant provider/role
permission. Reuse existing handoff, prompt composition and installation. No new
policy platform, hook, transport, mandatory review stage or plugin runtime. If not
needed, explicitly retire the mechanism rather than silently losing the outcome.

## Delivery decisions and next slices

Remaining 2.0 outcomes are 2, 3, 4, 6 and 7; they are not all mandatory for the
first release. Outcomes 1 and 5 now have independent project ownership and rollout,
not a hidden 2.0 dependency. Current admission, replanning, review, recovery and
generalization governance are the foundation, not new deliverables. Product Manager
and Lead must accept the release scope; an open optional choice holds only its
dependent slice.

**Next bounded work, independently where inputs and owners permit:**
1. Toolchain Engineer with Architect: define native-role ownership transitions and
   the legacy-adoption boundary (item 2), using the existing installer transaction.
   Implement only after that contract is accepted. The independent npm distribution
   project consumes this owner only for package actions that need the expanded
   lifecycle, not as a second ownership manager.
2. Lead and QA Engineer: trace one real admitted routing caller and select matched
   evaluation tasks/oracles (items 3–4). Start from existing rationale and evidence;
   identify missing comparative evidence without launching providers. New runs need
   approved candidates, data and budget. A comparator remains a later decision based
   on demonstrated benefit, not the first implementation deliverable.

**Separate conditional decisions:** choose a concrete stopped-handoff need before
item 6; live takeover is a separate conditional capability, not an implication of
runtime migration. Decide named preferences in item 7 only if ordinary instructions
fail a recurring need. Neither these choices nor Kimi `auto`/Grok integration block
independent work above. The extracted projects retain their own admission, owners,
implementation boundaries and evidence; their npm/native/SDK designs are not repeated
or selected for delivery here. No optional outcome is silently lost.

After accepting a remaining 2.0 slice, implement and independently review its
smallest coherent owner-local change against its outcome's acceptance and the
failure probes below. For release, verify the selected installed/platform matrix
and actual task outcomes; settle each retained 2.0 outcome as delivered, deferred
with owner/next step, or explicitly retired with rationale. Outcomes 1 and 5 remain
externally owned, not unfinished 2.0 obligations. A plan or comparator alone is not
2.0.
Historical Claude research PR16 and instruction-preservation PR15 are closed,
without a GitHub merge record. That disposition alone proves neither delivery nor
absence of their corrections. Any concrete remaining defect belongs to its current
source owner, not a revived research project or an automatic 2.0 prerequisite.

Current-source reconciliation, not a claim about PR merge state or installed behavior:
- [b719ef77](https://github.com/applicate2628/Orchestrarium/commit/b719ef77bd2ebfad44daa7088c71595c9825403b)
  integrates the PR #9 Russian advisory correction; the hook behavior already existed.
- [2e91ebee](https://github.com/applicate2628/Orchestrarium/commit/2e91ebeeb4cd693c13cea714f995cc3389972268)
  integrates the PR #14 Windows private-permission correction through native descriptor
  rendering, preserving exact access checks. Do not carry it as a new 2.0 fix.
- [54c11111](https://github.com/applicate2628/Orchestrarium/commit/54c11111a4fe1eb1073d2a259165edeca8a519ef) seals the
  publication transcript input frontier; [3a542fc5](https://github.com/applicate2628/Orchestrarium/commit/3a542fc5827d3b80c3203bf94943e900a95a4ba2)
  unifies current decision admission and native normalization custody. Reuse these
  owner-level corrections, not new parallel guards or a new state engine. Their scoped
  checks do not prove universal agent enforcement or installed receiving.
Those historical commits do not establish every later installer correction or
current installed behavior. The later Kimi comment correction was received
separately through PR62; it does not add a provider route or qualify installation.

## Design economy and verification

**Generalization acceptance under current governance:** later implementation must
demonstrate these properties, not add another governance framework:
- A previously unlisted task within existing capabilities can use a new plan without
  adding a task-specific core branch, status or exception; genuine new capabilities
  still require an admitted owner and contract, not a generic bypass.
- A permitted plan revision preserves accepted results, remaining obligations,
  identity and budget, while material boundary changes reach existing controls.
- Skipped instructions or omitted manual steps do not bypass claimed machine
  guarantees on supported effect paths. Test alternative entrypoints and stale state;
  report uncontrolled paths and semantic judgment limits, not false enforcement.
- Repeated requests and delayed results neither duplicate effects nor accept stale
  results. Reconcile uncertain prior effects before retry; otherwise hold the affected
  action. Event replay alone does not prove exactly-once external execution, and an
  unknown outcome must not become success.
- Unrelated authorized work remains possible during a local blocker unless the actual
  dependency or containment boundary requires stopping it too.

Test these properties with varied inputs and failure points at the actual owner,
not only scripted happy paths. Retain domain-specific and integration checks; do not
add a new schema, state service or mandatory stage just to express these properties.

Earlier PR #8/#13 proposals are historical inputs, not parallel normative manuals.
Keep exact-profile evidence, complementary work, empirical challenge, full-attempt
accounting and safe future recovery. Do not carry speculative schema bundles,
universal effort-intent scales, arbitrary fixed ceilings, duplicate ownership,
phrase-presence tests or stronger blanket human escalation. Budget and data-boundary
requirements remain in the focused routing contract and existing owners.

This documentation change is accepted only after scope review, local-link checks,
diff-surface inspection and preservation of existing release-note bytes/line endings.
These checks do not prove runtime behavior, installed compatibility or benchmarks.
Later implementation needs the probes under its own outcome and current gates.

## Terms and Abbreviations

- Exact profile: an admitted model and its model-local effort setting.
- Lead: current orchestration owner, not a new scheduler.
- Harness: the execution tools, instructions and environment around a model.
- npm: package registry/tooling ecosystem; no package or command is selected here.
- CAD / UI / CLI: computer-aided design / user interface / command-line interface.
- POSIX: portable operating-system interface family used by Unix-like systems.
- PR: pull request; a proposal is not evidence that its changes have landed.
- Admission: existing permission and policy eligibility, distinct from ranking.
- Empirical arbitration: settling checkable disagreement with observed evidence.
- SDK: software development kit; [PR18](https://github.com/applicate2628/Orchestrarium/pull/18) owns historical design.
  [PR19](https://github.com/applicate2628/Orchestrarium/pull/19) owns current SDK
  implementation and qualification, not this remaining 2.0 roadmap.
- ACP: Agent Client Protocol, used by supported provider adapters.
- PCRE2: Perl Compatible Regular Expressions, version 2; a regular-expression
  matching dependency of the complete native publication scanner.
