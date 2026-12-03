# Local Orchestrarium distribution

The optional builder packages the existing installers and an independently
qualified standalone CPython runtime. It does not fetch Python, run a package
manager, activate a provider, or install either client. The ordinary source
installer is unchanged and does not require this bundle.

## SDK integration boundary

Selected clients receive independent ordinary copies. New installations do not
use a shared skill directory or client-to-client projection links. Explicit legacy
migration converts only the selected client's historical links; uninstall uses
that client's ownership records and must not remove another client's files.

This branch packages the selected-client SDK layout: `src.codex`,
`adapters/claude`, shared resources and branding. The root selector supports
`--clients` and `--list-clients`; installer lifecycle and ownership remain in
the common installer rather than the distribution wrapper.

The same standard-library base profile applies to this layout. Native
pre-SDK receiving evidence is not native acceptance of this revision.
The retained interpreter lifetime remains independent of any client uninstall.
Provider SDKs, when deliberately prepared via the separate official provider
setup, must use a separate environment. Do not modify the qualified retained
Python or use historical wheel locks to prepare a provider environment.

## Runtime profile and evidence

Use the cpython-stdlib-only profile: a standalone CPython 3.15 runtime with its
standard library, no installed third-party packages or startup extension files,
and the matching target notices. The builder rejects populated package locations,
linked package locations, installed package metadata, path extensions and virtual
environments before creating output. It does not filter particular model
providers or automatically remove software from the supplied runtime. A stock
standard-library component such as _dbm is not omitted: decide its admission
and required notices during independent target qualification.

Supply the independent qualification result as --runtime-evidence. The new
record has exactly these top-level fields:

- schemaVersion: 2
- target: the selected operating system and architecture
- runtimeProfile: cpython-stdlib-only
- runtime: exact relative-path inventory of the selected Python runtime
- notices: exact relative-path inventory of the selected CPython notice tree

Both inventories use the existing directory, link-string and file digest/mode
records. Relative paths for notices start below the distribution notices
directory. As with the prior builder, disposable cache entries are not packaged.
Record bytes are carried unchanged and bound by the bundle manifest. Compare
the runtime with its authenticated upstream source, verify the import/runtime
layout and applicable notices independently, and use a new record for the new
profile. A matching inventory alone does not authenticate its producer or
establish license completeness. The builder's layout checks are not a sandbox
against a malicious interpreter or concurrent writer.

The repository currently has target-specific CPython notice trees for Linux
x64 and Windows x64. For other targets, matching target notices and independently
qualified runtime bytes are required before the builder can assemble a bundle.
Ordinary source installs do not use these notice trees.

## Assembly and use

Invoke the local builder with --runtime, --runtime-evidence, --target, --release,
and --output. Prepare all inputs independently before assembly. The destination
must be new, and no operation changes the existing source or runtime inputs.

Launch the bundle with its generated shell or PowerShell entry. The launcher
checks bundle-relative identity and evidence consistency before passing arguments
to the existing installer. POSIX replaces the launcher process. Windows uses
an argument sequence without a shell, waits, and returns the child exit status.
Applying an installation requires explicit
--retain-to ABSOLUTE_DIRECTORY or --permanent-runtime; retain the selected
interpreter while installed hooks reference it.

### Optional Windows x64 publication matcher

An independently built and qualified Windows x64 matcher can be selected with
--publication-matcher FILE and --publication-matcher-sha256 SHA256, together
with --publication-matcher-notices FILE and --publication-matcher-notices-sha256
SHA256. The pack contains the executable at native/orche-publication-match.exe
and its qualified notice file at native/THIRD-PARTY-NOTICES.txt. The Rust
toolchain and source tree are not
packaged and no build runs during installation. This is an application
component rather than a Python module or an SDK.

The builder checks its image type and SHA-256 before and after copy. A bundle
with no selection remains manifest version 3. Version 4 binds both the matcher
and its notice file. The notice is verified before and after copy, independently
of CPython runtime evidence. Predecessor manifests remain readable without
opening the old matcher;
active launch and retention reject a declared member that is absent, linked,
or different. Retention passes the original identity to the same builder.

A passing package check is not build provenance, publisher authentication,
dependency license evidence, or actual activation. Release qualification must
establish the executable and its applicable notices independently. The
existing stock hook registration and Python runtime lifetime do not change.

### Exact Supplier source

For release production, pass `--source REPOSITORY --source-commit FULL_COMMIT_ID`
to the existing build command. Use the same independently admitted commit, runtime
evidence and optional native component pins on every host. The existing
unqualified directory input remains available for development builds.

The Supplier exports that exact commit with Git from the local object database,
not from the checkout. It retains committed export attributes while excluding
machine-local checkout, Git configuration, replacement refs and attributes.
Untracked and dirty files are not release inputs. A missing commit or invalid
archive stops the operation before bundle creation. A standalone exact source
archive can be created with `build.py archive-source REPOSITORY FULL_COMMIT_ID
NEW_TAR_PATH` on ordinary local storage with hard-link support. The output
path must not exist. Git resolves the supplied path to its containing repository.
Use a trusted, settled local object database, including any configured object
alternates; this operation does not audit hostile or concurrently writable
object storage. Export substitutions on included files are refused because
their expansion can vary without changing the commit. Builds targeting or running
on Windows or macOS reject pathname aliases before extraction; macOS comparison
also accounts for canonical Unicode spellings. Linux-only builds do not apply
these case-insensitive checks. Record the exact
commit and detached payload seal digest
together in the release record. Source admission does not admit a runtime or
native client trust.

## Detached full-payload seal

After building the completed release and before running its interpreter, emit
the exact payload inventory with `python -B scripts/distribution/build.py
seal-payload BUNDLE_DIRECTORY`. Capture stdout as bytes into a detached file,
outside the bundle directory. Bind its SHA-256 to the published release record;
reading a checksum from the same untrusted transport does not establish this
identity.

On the receiving host, use an independently admitted verifier checkout and run
`python -B scripts/distribution/build.py verify-payload LOCAL_DIRECTORY
DETACHED_SEAL EXPECTED_SHA256`. Verify both the received bundle and, separately,
any settled retained copy before activation. Verification does not load code
from the selected directory or change it. Use exclusive owner-controlled
storage: this is a readback of settled contents, not a lock or a live writer
guard, ACL or alternate-data-stream validation. Regular members and the detached
seal must be direct single-link files; supported internal POSIX symlinks are
bound by their link text rather than followed by the inventory. Start any
interpreter used during retention with `-B`; generated caches
would otherwise change the tree. A seal containing caches from prior runs is not
a seal of the freshly produced artifact. Do not hide these differences.

A passing seal is evidence of exact whole-tree equality to the independently
pinned inventory, not provider trust, approval to activate, interrupted-install
recovery, or proof that an installed client consumed the release.

## Shared Codex hook file

Use this only when multiple global Codex profiles already link to a synchronized
`hooks.json`. Keep the bundle local, in the same absolute directory on each host
of the same platform. Select an ordinary, permanent directory managed by the
local installation owner, not a synchronized folder or an arbitrary workspace.
On Windows the selected directory must satisfy the installer’s direct-command
path grammar. No interpreter is found through `PATH`.

Run the bundle launcher with `--retain-only ABSOLUTE_DIRECTORY` on every host
first. This stages the checked release without changing any provider profile.
For a registration-only update, preview from the existing retained bundle with
`--permanent-runtime --global --shared-hook-runtime --hooks-only --dry-run`.
For an upgrade from a different retained bundle, supply
--previous-retained-release ABSOLUTE_DIRECTORY with the already trusted bundle
that owns the current registrations. Use the same selection for preview and apply;
the previous bundle is inspected, never launched. Repeating the same update
cannot rewrite an already matched registration. An unchanged registration is
not evidence of Codex trust; complete any pending approval natively before
expecting a successful health check on a repeat run.
On the host owning publication of the common file, remove only `--dry-run` to
apply. This requires the current shared file and its neighboring installer
inventory to agree with the current retained release or with a receipt-verified
ordinary installation. The older interpreter may be missing, but its complete
owned registration and script paths must still be independently identifiable.
Each retained release supplies its own hook catalog. The installer can add,
update or retire its own entries without moving unrelated native handler slots.
Only those registrations and the generated portable inventory can change.
The installer preserves the Codex profile link, unrelated hooks, skills,
roles, documents, settings and trust. Legacy commands outside the qualified
inventory are not part of this operation.


Omit `--hooks-only` for the existing full Codex pack installation with shared
hook registration. It selects Codex without the provider menu. The shared
registrations point at the selected retained Python and script paths; the
portable inventory carries the expected commands across different local
sync and profile paths.

Do not run the apply step before all consumers have the same verified retained
release. Review changed definitions in Codex’s native `/hooks` interface on
each applicable host; the package does not transfer hook trust. To verify the
retained route explicitly, pass its `app/src.codex/skills/lead` directory as the
health checker’s `--installed-root`. Retain the release as long as any hook
references it. This mode initially migrates the installer’s ordinary installed
hooks; re-running the same release is supported. Changing to a different
retained root requires requalifying the predecessor, not editing the shared file.

Earlier distribution assets and qualification records are preserved in the
[original pre-SDK checkpoint](https://github.com/applicate2628/Orchestrarium/tree/082d46cd83324117abcb965842005d3c15ab99ed/scripts/distribution).
The last historical SDK wheel locks, notices and receipts are preserved at
`31a68a50c15e2d5066da9970c91369b69a125ea3:scripts/distribution`.
The retired assets and records in those snapshots are not current build inputs
and do not qualify new runtimes.
Do not relabel earlier records or rewrite historical releases.

### Shared upgrade contract

The installer owns the transition: the verified previous release identifies
which existing registrations may be changed; the desired release supplies the
replacement. Preview and apply evaluate the same selection. An already matched
registration needs no rewrite. Hook trust is separate and remains owned by
Codex; an unchanged registration does not establish that trust.

The regression probe runs the normal entry point for A-to-B upgrade, wrong
predecessor, and repeat. Check the shared files and unrelated profile state,
not just the exit code. Keep product-native health distinct from fixture
results; a repeat while Codex approval is pending is not proof of readiness.

For design background, see [Effective ML Revisited](https://blog.janestreet.com/effective-ml-revisited/#make-illegal-states-unrepresentable),
[Parse, Don't Validate](https://lexi-lambda.github.io/blog/2019/11/05/parse-don-t-validate/),
and [Applying Design by Contract](https://www.kth.se/social/files/59526bfb56be5b4f17000807/meyer-92-contracts.pdf).
[Hypothesis stateful testing](https://hypothesis.readthedocs.io/en/latest/stateful.html)
describes a way to explore longer operation sequences if focused probes cease
to cover the risk; it is not a dependency of this installer.

### Interrupted shared registration update

The current installer replaces the registration and its neighboring inventory
separately. Exception rollback by the existing installation transaction is not
a crash guarantee. A process stop after the registration write can leave new
registration bytes beside the old inventory. A normal retry then refuses the
mismatch; it cannot infer that it owns the new registration. Preserve both
files and the retained releases. Do not regenerate the sidecar from a
mismatched current registration or infer ownership from valid hook rows.

The minimum restart-recovery contract for this operation is exact rollback,
then fresh validation and apply through the same installer:

- Before either write, reserve a durable witness under the producing host's
  protected installation owner. Bind complete before-image bytes and intended
  digests for both files, exact physical storage and alias chain, target and
  predecessor releases, and the authorized selected scope. The synchronized
  folder or a matching filename/hash alone cannot provide this authority.
- After restart, accept only an exact qualified persist boundary from the
  bound operation. Check both complete files and the same storage and
  ownership witnesses again before mutation. Any unknown result, foreign row
  or object/alias drift holds only this operation and preserves its evidence.
- Keep the preimage protected through recovery and verify rollback of both
  files. Before reapplying, run the ordinary package, target and native trust
  checks afresh. No recovery record authorizes a broader update or trust.
- Qualify abrupt stop before either write, between the writes, and before
  transaction commit. Include an independently edited foreign handler, a
  byte-equal file or directory substitution, and linked-target retargeting.
  Neither before-image proof nor caller serialization hides a mixed image
  from native readers that do not participate in the transaction.

No durable recovery owner is implemented for this path. The isolated
[restart witness](../../tests/test_hot_ship_restart.py) covers real Windows file
replacement, process termination between the writes, refusal on a mixed state,
and preservation of a separately edited foreign registration. Its simulated
Codex check is not proof of native trust, cross-host synchronization or power
loss recovery.

A future one-pointer activation can avoid rewriting the two files only after
a separately installed and natively trusted stable registration/inventory
pair delegates to a versioned release selector. The pointer operation must
be native-atomic at the qualified local storage boundary and every dispatch
must resolve and validate one complete admitted release before executing it.
The current retained launcher and literal predecessor catalog do not supply
that selector or delegate native trust. A stable entry must never authorize
an arbitrary pointed-to runtime. Initial migration, per-host trust and
cross-host synchronization remain separate acceptance steps.

## Terms and abbreviations

- CPython: the reference implementation of the Python interpreter.

### HOT SHIP activation acceptance

**Invariant.** For a supported consumer with an admitted active generation,
each operation uses one complete verified generation. An update that is
refused or interrupted cannot make a partial candidate visible or invalidate
the prior admitted generation. Operations started before replacement may
finish against the prior generation. Missing or untrusted active data must
not execute. Measure this at the actual consumer, not only after installer
restart.

**First tranche.** Restrict scope to one host, existing retained bundles and
one hook surface with unchanged event, matcher, arguments and output schema.
Reuse the distribution launcher's retained assembly verification and the
shared-hook installer's target and ownership checks. Verify the staged
bundle's complete existing manifest and bind the selected generation to its
independently admitted identity; the mutable activation record is a selector,
never admission evidence. Publish the decision only on qualified host-local
storage under the existing installer owner. A consumer must bind the chosen
immutable generation once, before execution, and keep it available through
completion. Keep predecessor generations until no reader can hold them. Do
not switch shared hook registration or inventory as part of a hot activation.
Changes to the stable entry itself remain ordinary, explicitly approved
native transitions; initial migration is not covered by the guarantee.

**Native compatibility gate.** [Codex hook trust](https://learn.chatgpt.com/docs/hooks#review-and-trust-hooks)
requires review of exact non-managed definitions. Its documentation also
requires a new review when a bundled plugin script changes without a
definition change. The current installer can stage and validate retained
bundles but has no native trust admission contract for executable payloads
selected behind a stable user hook. An unchanged hook hash, CLI output, or
successful fixture invocation is not such evidence. Do not ship a new
executable dispatcher route until the target Codex surface has a supported
trust contract that covers this behavior, or the provider approves the exact
candidate through its ordinary review path. If that cannot coexist with old
continuity, keep ordinary updates for executable changes. A smaller eligible
first slice is strictly declarative, non-executable content that the admitted
hook explicitly treats as data and validates; do not include capability,
publication-policy or trust changes in that slice.

**Falsification.** Extend the isolated restart witness with a long-lived
consumer holding A, and separately start fresh consumers at four acknowledged
barriers: before candidate verification, after stage, immediately before
activation, and immediately after qualified pointer replacement. Terminate
only the test installer child at each barrier. An operation reports the full
manifest identity and observations across two distinct resources, not just
exit code; it must report all A or all B, never a mixed pair. After replacement
a fresh reader sees B while the held reader still sees A; after verified
rollback a fresh reader sees A. Rejected candidate, collision with an existing
generation, moved storage and stale competing installer leave A eligible.
Qualify persistence and OS replacement semantics separately from the
process-stop witness; do not claim cross-host synchronization.

For native acceptance, use a never-live isolated profile and inert A/B
sentinels through the exact supported Codex client, with hooks reviewed in
the native interface. Confirm an unreviewed or refused candidate never emits
B and cannot interrupt A, confirm a normally admitted B emits B, and compare
the native trust statuses and actual activation observations before and after
the transition. A simulated check or B running merely because the registration
was unchanged is insufficient. Do not attempt this profile test without the
needed approvals; the present tranche is a test design, not a trust result.
