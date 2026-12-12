# Orchestrarium

<img src="assets/branding/orche.png" alt="Little Orche, the small winged green mascot" width="160" height="152">

**A workflow pack for coordinated AI development.** The current project is
Orchestrarium; its mascot is Little Orche. The planned Orche rebrand follows
the SDK and Rust transitions and is not part of this release.

Orchestrarium helps a leading assistant divide work, assign suitable specialist roles,
keep authors and reviewers separate, and carry verified results through to
delivery. Shared rules provide a common workflow; each supported client keeps
its own runtime conventions. Rules and role selection do not grant permission
to launch models or spend quota.

## Start here

- **Install or update:** [installation guide](INSTALL.md). To update only [an existing Codex Lead](INSTALL.md#update-only-an-existing-codex-lead), preview the selected scope before applying it.
- **Understand the workflow:** [documentation index](docs/README.md).
- **Work on the project:** [maintainer starting point](docs/new-session-guide.md).
- **See tracked changes:** [release notes](RELEASE_NOTES.md).

## Current source and runtime qualification

This source includes the shared SDK (Software Development Kit) and installation
core developed in [PR #19](https://github.com/applicate2628/Orchestrarium/pull/19).
Source availability, installed versions and native execution evidence are distinct:

| Surface | Current scope |
| --- | --- |
| Clients and layout | Shared governance with Codex, Claude Code and Antigravity client adapters; see the source layout below. |
| Installation | Use [this installation guide](INSTALL.md) for the selected source version. A source update does not update existing installations automatically. |
| Delegation | Explicit SDK routes and scoped child-session coordination use existing Host permissions and lifecycle owners; no README enables a launch. |
| Native evidence | One user-operated AGY-to-Codex fresh read-only Consultant handoff passed on installed `c835cc37`. The [checkpoint and source-delta review](docs/sdk-execution.md#user-operated-originating-lead-checkpoint-2026-11-19) distinguish that execution from current-source verification and remaining provider/platform work. |

Offline checks do not establish general live acceptance, and the selected native
checkpoint is not a global rollout or permission to consume quota. A pre-SDK tag
preserves source, not machine configuration: see [hook recovery boundaries](INSTALL.md#machine-local-hook-registration)
before treating a source downgrade as an installation rollback.

### Roles, models and cost

The leading assistant chooses each Codex task's model and reasoning effort through the existing
role selector; a role name alone is not a fixed model assignment. Current user
settings, supported model options and permissions still apply. Authors and
reviewers remain separate. See [Codex platform rules](src.codex/AGENTS.codex.md)
for the maintained routing contract rather than a second model ranking here.

Parallel work and independent reviews can consume substantial tokens. Orchestrarium
prioritizes effective execution, not the lowest possible spend. Selecting a
route does not authorize a model launch, external review or paid operation.

### Maintainer notes

The repository source is authoritative; installed files are runtime outputs.
Start maintenance with [the source-first guide](docs/new-session-guide.md).
The root installer selects Codex, Claude, and the bounded
Antigravity native startup integration, with separate qualification scopes.
Removed Gemini and Qwen values remain migration identifiers, not install or
execution routes.

For repository transfer, `$manual-repo-transfer` uses a verified Git clone plus
only the required current local-state overlay; ignored `work-items/` is not
included in a clone. Cleanup is a separate explicitly requested operation.

Optional distribution assembly is documented in [the distribution guide](scripts/distribution/README.md).
It binds the supplied runtime to its notice inventory; it does not change
provider permissions. [Historical runtime evidence](https://github.com/applicate2628/Orchestrarium/blob/082d46cd83324117abcb965842005d3c15ab99ed/scripts/distribution/runtime-evidence.md)
records only the exact earlier inputs and checks.

The [Orche distribution project](docs/npm-distribution-project.md) plans release
acquisition through PowerShell, POSIX shells, and optional npm channels.

## SDK integration scope

The source has one shared governance, SDK and installation core;
client adapters integrate that core rather than creating separate products.
Kimi and Grok remain higher secondary integration priorities than Claude, without
automatically enabling a route, qualifying a platform or authorizing quota use.

For generic source development, official agent SDK installation is offered separately through `python install.py --sdk-setup <provider> --sdk-python <interpreter>`; this is not the audited retained-runtime delivery recipe. This form prints a proposal, including vendor runtime dependencies; `--sdk-venv <directory> --apply` instead performs the disclosed official installation and checks the selected environment. Orchestrarium does not redistribute those SDKs or CLIs. See [official setup and the audited retained-runtime recipe](INSTALL.md#official-agent-sdk-setup). Antigravity has a separate native startup projection through the common installer; it is not a programmatically invoked consumer-subscription worker. See [startup scope and commands](INSTALL.md#antigravity-native-startup).

The shared core also provides [explicit AGY native-child assignment and association](INSTALL.md#explicit-agy-native-child-association), without claiming native execution or automatic task completion.

Optional software development kit (SDK) helpers are part of the installer-managed host-pack payload, without dependency provisioning or automatic activation. The explicit `--sdk-review-binding` Codex review path keeps the existing Host (invoking orchestration session) and default routes; the historical installed Windows success/receiving-collision checks and bounded live Codex review passed, while subsequent shared-owner changes retain separate regression evidence and broader scenarios remain unqualified. See [the opt-in contract and qualification boundaries](docs/sdk-execution.md). Maintainers can provision hash-verified public SDK source fixtures without installing or launching providers; see [the offline compatibility checks](docs/sdk-execution.md#reviewed-codex-source-fixtures). The separate `--sdk-task-binding` selector supports read-only Codex Consultant advice with `--ledger-role consultant`, using the same binding and existing launch/receiving owners. Version 5 selects a received predecessor by evidence-run identity for continuation after restart or an explicit native conversation fork; the existing canonical artifact/ledger carries the receipt, and completed turns are not replayed. Older artifacts without a continuation receipt remain readable but do not establish a resumable session. The Claude wrapper also supports an explicit prompt-only Consultant SDK task with a concrete model and selected official API/cloud credentials: it consumes supplied prompt/handoff context, grants no filesystem tools, and records auth-context selection rather than claiming account identity. The mutually exclusive `--sdk-review-binding` selector also supports prompt-only Claude review with a canonical reviewer profession. Review and task schemas stay separate; even a PASS review remains external-nonauthorizing evidence and cannot close obligations. The Python Host executor and explicit Claude Worker task route support Write/Edit through per-tool Host permission and protected-state custody. Public Worker file operations are checked against the admitted workspace and protected control paths; this is application-level enforcement, not an operating-system sandbox. Claude Reviewer and Consultant routes remain prompt-only. Claude Consultant version-5 bindings can resume an exactly received native transcript through its verified private path and canonical one-successor claim; missing or changed transcript evidence is not replaced with a fresh session. This does not enable Reviewer/Worker continuation and is not an OS-exclusive transcript lock. Persistent Claude child decisions use the separate scoped Host coordination route. Binding version 4 also admits an explicitly selected Codex Worker profession with a whole-workspace write boundary; binding, prompt, ledger, credentials, runtime, terminal and capture storage stay outside that workspace. Existing `CODEX_PROMPTS_DIR` selects an external capture directory. This source path has offline regression evidence only, not installed or live qualification; default routes and spending permissions are unchanged.

Client-specific authentication restrictions are documented in [client integration notes](docs/client-integrations.md). They do not block the primary Codex route.

Scoped child Lead coordination is an explicit Python Host integration over existing admitted requests and lifecycle owners, not an automatically enabled CLI mode. Root can select separate fresh-handoff decisions through Codex, official Claude API or Copilot, or supported persistent Codex/Claude/Copilot native decision sessions with received-evidence recovery; no mode enables launches by itself. Claude persistent decisions reuse canonical native transcript custody and exact-path resume; received intent recovery does not require a new inference. A child may start from an explicit goal/context with no executable tasks yet. New child task proposals use durable handoff to existing Root admission; only Root-published admitted requests extend the executable catalog. Explicit Root task/route decisions can be registered and restored from existing admission evidence without reconstructing model defaults. See [child Lead integration and remaining boundaries](docs/sdk-execution.md#scoped-child-lead-host-integration). Offline coverage does not imply installed/native acceptance.


Antigravity startup supplies shared governance, a distinct `orchestrarium-lead` skill and a native `SessionStart` context hook. It preserves Codex skills and unrelated customizations. Its narrow PreToolUse bridge also warns about machine-local paths in supported write/replacement content through the shared AUDIT classifier. A separate native command advisory applies the existing stray-artifact audit using the tool's actual working directory, without executing the command. Neither advisory enforces tool permissions, receives native subagent results, or qualifies a live SDK route.

The AGY package exposes the [existing external Codex SDK entrypoint](INSTALL.md#agy-lead-to-external-codex-sdk-review) for Reviewer, read-only Consultant and scoped Worker tasks through its own managed runtime and canonical receiving owner. The observed fresh Consultant handoff above is distinct from installed-path synthetic tests for other roles. These are explicitly admitted external tasks, not AGY-native subagents or automatic launches; continuation, writes and other native routes retain their separate qualification boundaries.

## Claude Code: interactive use and automated workers

Installing the Claude Code pack does not start Claude or authorize paid use.
An interactive Claude Code session and an automated worker are different routes.
Use only an authorized commercial authentication mode for automated Claude work;
a Claude subscription alone is not permission. Prefer the documented API route
for programmatic workers. See the
[Claude execution contract](adapters/claude/agents/contracts/external-dispatch.md)
and [Anthropic's compliance guidance](https://code.claude.com/docs/en/legal-and-compliance).

## Repository layout

```text
shared/             Shared cross-provider governance and canonical reference cores
docs/               Common branch-level docs index and operator/runtime references
src.codex/          Codex provider-pack source
adapters/claude/         Claude Code provider-pack source
adapters/antigravity/    Native Antigravity startup instructions and hook source
references-codex/   Codex-specific addenda and compatibility pointers
adapters/claude/references/  Claude Code-specific addenda and compatibility pointers
RELEASE_NOTES.md    Canonical tracked release log
install.py          Python-owned entry-point installer (asks which pack to install)
install.sh          Thin POSIX launcher for `install.py`
scripts/            Pack-specific installers plus the repo-local publication gate
AGENTS.md           Dev overlay for Codex pack maintenance
CLAUDE.md           Dev overlay for Claude Code pack maintenance
```

## Host integrations

| Pack | Status in this monorepo | Source | Runtime entrypoint in source | Packaging in this branch | Validation |
| --- | --- | --- | --- | --- | --- |
| Codex | Primary | `src.codex/` | assembled installed `AGENTS.md` from `shared/AGENTS.shared.md` + `src.codex/AGENTS.codex.md` | root Python router plus `scripts/install-codex.py` and its POSIX launcher | `validate-skill-pack.py` and its POSIX launcher |
| Antigravity | Native startup integration only | `adapters/antigravity/` | shared governance plus native addendum through `SessionStart` | common selected-client installer and ownership-aware removal | isolated projection/hook checks; live native qualification separate |
| Claude Code | Secondary adapter | `adapters/claude/` | `adapters/claude/CLAUDE.md` | root Python router plus `scripts/install-claude.py` and its POSIX launcher | `validate-skill-pack.py` and its POSIX launcher |

Shared design references now live in `shared/references/`. Provider-local `references-codex/` and `adapters/claude/references/` keep provider-specific addenda plus compatibility pointers where older paths still need to resolve. The clearest example is `subagent-operating-model`: the canonical blueprint core now lives in `shared/references/subagent-operating-model.md`, while each production provider tree keeps only its runtime and repository concretization addendum. Shared governance is maintained across provider lines; the repository-level overlays in `AGENTS.md` and `CLAUDE.md` exist only for maintaining this monorepo.

Dynamic user-interface roles in both live packs consume one neutral installed leaf, `contracts/ui-transition-continuity.md`, sourced from the sole normative English source at `shared/references/ui-transition-continuity.md`. The mandatory Russian file at `shared/references/ru/ui-transition-continuity.md` is a non-authoritative maintainer/operator mirror and is not installed. The full `shared/references/` tree is not installed, and there is no provider-specific semantic copy. This is a pack-structure projection; the root README does not own the continuity semantics.

The maintainer-only [cross-pack reconciliation manifest](shared/references/cross-pack-reconciliation.md) maps shared semantic blocks between provider contracts. It is intentionally excluded from standalone provider branches and packages.

The compact installed Codex `AGENTS.md` and Claude `CLAUDE.md` entrypoints keep
detailed role contracts in their installed locations. The authored common skill
bodies live under [`src.codex/skills/`](src.codex/skills/), including Lead and
Architect. Claude's native agent wrappers load its own installed copies;
`agents/lead.md` uses `initialPrompt: /lead` for main-agent activation and
rejects stale subagent dispatch. See the
[runtime layout reference](docs/provider-runtime-layouts.md) for the owned
source and installed paths.

Claude main-agent selection is explicit; installation does not modify `settings.json.agent`.

Maintainer note: this repository is the installer/source monorepo, not automatically a repo-local Codex install target. When working inside `Orchestrarium/`, it is valid to rely on the global Codex skill/contract install under `$HOME/.agents/` together with Codex configuration and runtime metadata under `$HOME/.codex/`. A missing local `.agents/` tree in this monorepo does not by itself mean the Codex runtime is misconfigured; create `.agents/` here only by running the installers intentionally.

Each selected client receives an independent ordinary copy of the canonical
skills: Codex uses `.agents/skills`, and the secondary Claude adapter uses
`.claude/skills`. Install, update and uninstall do not mutate an unselected
client. Source reuse stays in the repository; installed shared links are legacy
migration inputs. See [installation and migration](INSTALL.md).

Each selected client keeps its own installer-owned Lead and non-Lead receipts. Clean receipted trees upgrade normally; unreceipted or modified trees need the exact reviewed selection described in [INSTALL.md](INSTALL.md), not inferred ownership or automatic retry.

Installed governance now requires a cited repository-orientation record before the first run, build, or mutation in an unfamiliar repository or subtree. The record names scope, live/archive status, canonical workflow, protected surfaces, and `file:line` evidence; names, file counts, recency, and layout never prove liveness. The production Claude Code and Codex installers also register a warn-only, fail-open process audit that detects a skipped or conflicting record without scanning repository prose or inferring canon from deprecation words.

Cross-provider execution is available through two routing adapters:

- `$external-worker` is the external execution adapter for eligible worker-side roles.
- `$external-reviewer` is the external execution adapter for eligible review and QA roles.
- `$consultant` remains advisory-only and is not reused for implementation or review gates.

## Work-item physical lifecycle

The Codex and Claude production packs use one physical lifecycle owner for
local task memory. Current work is in category roots such as
`work-items/backlog/` and `work-items/active/`; terminal identities exist only
under that category's `archive/YYYY-MM/` directory, selected from explicit
strict UTC terminal evidence. `status.md` is active recovery state and
`closure.md` is final work-item outcome. The generated `work-items/README.md`
and compatibility `index.md` do not authorize transitions. Historical records
without explicit terminal evidence remain unmoved for a human data decision;
the workflow does not infer timestamps, status, or archival targets. Before
closing a work-item, `bug-dispositions.json` must cover exactly all current
bugs whose parsed `context` equals its slug. The lifecycle owner applies each
`terminalize` or `preserve-current` row, archives the item, writes a bound
receipt, and refreshes the derived README as one rollback-safe operation.
An already-`fixed` current flat bug can instead be archived while its parent
stays active through the lifecycle owner's explicit-apply `archive-fixed-bug`
command, with incoming physical-link repair and a bound receipt; see
[the operator contract](docs/work-item-execution-tracking.md#archive-an-already-fixed-flat-bug-under-an-active-or-archived-parent).
Two owner-managed legacy transitions handle the old directory-shaped backlog:
`convert-legacy-candidate` creates one visible flat candidate while preserving
every accepted source text and digest as an appendix, and
`retire-legacy-backlog` records an explicit product rejection directly in the
monthly archive without inventing candidate, active, or closure history.

## Installation

For a linked Codex hook file shared across hosts, the retained bundle offers a
[registration-only update](scripts/distribution/README.md#shared-codex-hook-file)
that leaves the rest of each profile unchanged.

[Optional skill registry](addons/README.md): supplementary reviewed skills, separate from the core role catalog and default installation.

From the repository root, preview the selected client integrations first:

```bash
python install.py --clients codex claude --global --dry-run
```

The host catalog includes Codex, Claude Code, and Antigravity native startup.
Use `python install.py --list-clients` to inspect it, and see
[Quick install](INSTALL.md#quick-install) for project targets, the interactive
menu, and apply behavior. Empty input or `q` cancels; there is no default.
Host installation is separate from SDK provisioning.

Windows Kimi execution uses the canonical thin wrapper, not executable enrollment. For each run the wrapper resolves the fixed per-user executable; `ProcessRunnerV1` binds the executable it opens, accepts an absent optional caller binding, and supports a junction or file symlink whose final ordinary executable has a different name. Normal launch does not consult an enrollment receipt, version/hash allowlist, live manifest, high-water record, or offline admission state. The enrollment-named maintenance entrypoints are optional non-writing version/help diagnostics; a supplied offline-policy value is obsolete and fails explicitly. The wrapper alone owns the fixed `kimi-code/k3` file prompt, optional validated capability file, ordinary failure reporting, and resource cleanup. Without that file, tools, Model Context Protocol servers, and subagents remain empty and permission is `reject`; selected capabilities remain caller-scoped and independently verified. The configured model identifier is not independent server-side model attestation, and this contract does not promise compatibility with an arbitrary future breaking Kimi command-line interface change. No vendor binary is downloaded or replaced.

Important: operator preferences live in per-provider `agents-mode` files; both production provider lines may read the lower `~/.agents-mode.yaml` cross-pack global overlay below their pack-local globals.

- Codex reads `.agents/.agents-mode.yaml`.
- Claude Code reads `.claude/.agents-mode.yaml`.
- Legacy extensionless `.agents-mode` files remain compatibility input only. Decision-driving reads should resolve in this order: provider-local `.agents-mode.yaml`, local legacy `.agents-mode`, matching pack-local global `~/.<provider>/.agents-mode.yaml`, matching pack-local global legacy `.agents-mode`, then the shared cross-pack global `~/.agents-mode.yaml`, then built-in defaults. `scripts/resolve-agents-mode.py --provider <provider> --json` is the executable reference for this per-key read order. Resolution never writes files. On an explicit installer or supported configuration write, normalize the effective file to the canonical `.yaml` path in the same scope without recreating a legacy path or introducing an implicit project-local override.
- Reinstall is expected to do the same maintenance work for installed overlays: if the shipped schema or defaults changed, the installer must rewrite an existing `.agents-mode.yaml` to the current canonical form instead of preserving stale pack-owned structure verbatim.
- `consultantMode` controls `$consultant`.
- `delegationMode: manual` keeps explicit-permission behavior, `auto` leaves ordinary delegation enabled by routing judgment, and `force` makes delegation a standing instruction whenever a matching specialist and viable tool path exist. Because the host does not parse `.agents-mode.yaml` natively, the production Claude/Codex installers register an `agents-mode-reminder` `SessionStart` hook that surfaces the active `auto`/`force` posture into the main conversation at session start and after compaction (silent on `manual`), so an init-project run is not required for the posture to take effect.
- `parallelMode: manual` keeps parallel fan-out explicit-by-request, `auto` leaves safe parallelism enabled by routing judgment for any independent internal or external lanes, and `force` makes safe parallel launch a standing instruction whenever scopes are independent and the merge cost is justified.
- Codex production installs add a soft root-only `PreToolUse` reminder when both delegation and parallel modes are active. It rechecks ready independent lanes before each supported local tool call, keeps MCP discovery and indexed-tool freshness with the Lead, and remains silent for leaves or manual/unresolved modes. Every Orchestrarium-owned Codex command hook also carries a short English `statusMessage`; custom hooks and top-level metadata are preserved.
- `mcpMode: auto` lets the agent decide when MCP is appropriate; `force` means the config itself is an explicit instruction to use relevant available MCP tools instead of treating MCP usage as optional.
- `preferExternalWorker` and `preferExternalReviewer` let routing prefer `$external-worker` on `implement` and `$external-reviewer` on `review` and `QA`.
- `externalProvider` accepts `auto | codex | claude | kimi | grok`. `auto` remains lane-driven, not host-pack-driven, and shipped production profiles stay on the Codex/Claude pair with `reserve` only as a supplemental advisory/review candidate. Kimi is explicit-only through the canonical fixed `kimi-code/k3` wrapper for policy-admitted read-only exploration/research/planning/review or mapped `external-worker` engineering. Its optional validated capability file may select admitted read tools/Model Context Protocol servers or scoped worker tools; omission preserves empty tools/servers/subagents and permission `reject`. Every result is independently verified and nonauthorizing. Kimi never enters `auto`; Grok remains unavailable in 1.x. Legacy Gemini/Qwen scalar values fail closed with `E_EXTERNAL_PROVIDER_REMOVED` and are not rewritten silently.
- `externalPriorityProfile` selects the active named provider-order profile, `reserveResolver` binds the symbolic `reserve` slot to a concrete read-only resolver, `externalPriorityProfiles` stores the switchable per-lane provider orders, and `externalOpinionCounts` raises specific lanes above the default single-opinion behavior when one external opinion is not enough. Those counts are lane-local distinct-opinion requirements, not a cap on how many parallel external helper instances may run overall; `parallelMode` remains the general fan-out rule for any helper lane, while bounded same-provider external helper fan-out lives under the dedicated brigade surfaces.
- `externalModelMode: runtime-default | pinned-top-pro` remains the shared production model policy for the Codex/Claude pair. For `runtime-default`, the caller obtains the installed runtime's observed supported model and effort and passes them explicitly at launch; if not observed, the route is unavailable; `pinned-top-pro` starts on the strongest documented provider-native model/profile and does not authorize a retired-model fallback on limit-style failures.
- `externalCodexProfile: default | gpt-6.2-sol-high | gpt-6.2-sol-xhigh | gpt-6.2-sol-max` is the Codex-specific external profile override. The shipped omitted-key/first-write value uses `gpt-6.2-sol-xhigh`, symmetric to Claude's `opus-xhigh`; `max-speed` uses `gpt-6.2-sol-high`.
  The current external Codex profiles are `default`, `gpt-6.2-sol-high`, `gpt-6.2-sol-xhigh` and `gpt-6.2-sol-max`. The shipped default is `gpt-6.2-sol-xhigh`; `default` uses `externalModelMode` with an explicitly observed, currently admitted runtime model/effort. Named Sol profiles request GPT-6.2 Sol at their stated effort. Max remains approval-gated. Retired profiles are not launchable and are not silently rewritten or used as quota fallbacks.
- Explicit self-provider selection is allowed only as an override for isolation, transport, profile, or an intentionally independent rerun.
- `reserve` is a symbolic advisory/review-only profile candidate. It is not a scalar provider, not a worker path, and not a silent fallback from primary `claude` or `codex`; `reserveResolver: claude-sonnet | claude-wrapper | wrapper:<command> | disabled` selects the concrete read-only resolver, where `wrapper:<command>` is a PATH-resolved command or repo-relative wrapper path.
- External provider CLI launches use file-based prompts by default: write substantive task prompts to temporary prompt files and feed them through stdin or a provider-supported file-input mechanism instead of putting the full prompt in argv.
- The external-prompt governance capsule is authored once at `shared/external-prompt-governance.md` and projected for installed wrappers as `scripts/external-prompt-governance.md`; wrappers prefix it in memory rather than treating a raw provider prompt as sufficient governance.
- Codex may additionally use `externalClaudeProfile` to select or override the Claude CLI execution profile: `sonnet-high`, `opus-xhigh` (shipped default), `opus-max` (max-depth escalation for especially hard tasks at caller discretion), or `fable-xhigh` (current Claude flagship-family best-effort tier; the `fable` flagship alias as of 2026-07). New Codex installs seed `opus-xhigh` by default unless a preset or explicit override chooses otherwise.
- Codex installs the 18 manifest roles as create-only TOMLs under `.codex/agents/` and registers them under `[agents.<name>]` in `.codex/config.toml` with the exact `agents/<relativePath>` file. New or missing mappings receive the source description; compatible existing descriptions are preserved. Recognized stock migrations require positive provenance. Compatible user runtime settings, descriptions and formatting are preserved; incompatible profession instructions, identities or mappings fail without mutation. Missing mappings are appended deterministically while unrelated config bytes, comments, keys, and `agents.max_concurrent_threads_per_session` remain unchanged; an exact mapping is a no-op, a compatible same-target custom description is preserved, and incompatible mappings fail without mutation. An absent config receives `multi_agent_v2 = true` plus all mappings. The sole other 1.x migration exception removes the frozen exact `agents.luna_mechanical` block and its exact hash-pinned `agents/luna-mechanical.toml`; missing legacy files are accepted, while differing legacy mapping/file state is preserved and fails closed. The source manifest remains validation rather than an installed ownership receipt, and all other adoption/update/reclaim work remains reserved for 2.0.
- Provider-specific workdir keys stay separate and default to `neutral`: `externalCodexWorkdirMode`, `externalClaudeWorkdirMode`.
- For first-time Codex project setup, run `$init-project` to write `## Project policies` in the root `AGENTS.md` and set project preferences explicitly when needed at `.agents/.agents-mode.yaml`. If local Codex overlay files are missing but `~/.codex/.agents-mode.yaml` exists, ordinary reads should use that global overlay honestly until you choose to create a project-local override.
- When the current working directory is this installer monorepo itself, a missing local `.agents/.agents-mode.yaml` should fall back to the global Codex install by default. Create a repo-local install only when you explicitly want project-local runtime state; the installer source tree and the installed runtime are different surfaces.
- For first-time Claude Code project setup, run `/agents-init-project` to write `## Project policies` in `.claude/CLAUDE.md` and set project preferences explicitly when needed at `.claude/.agents-mode.yaml`. If local Claude overlay files are missing but `~/.claude/.agents-mode.yaml` exists, ordinary reads should use that global overlay honestly until you choose to create a project-local override.
- Explicit user role requests still override the toggle state in either direction.
- Full value-by-value operator semantics live in [`docs/agents-mode-reference.md`](docs/agents-mode-reference.md), including task continuity, continue-by-default execution expectations for initialized projects, and the current init-time preset family: `default`, `absolute-balance`, `external-aggressive`, `correctness-first`, `power-mode`, and `max-speed`. Init helpers can either write the chosen preset as-is or open an optional fine-tune pass before saving `.agents-mode.yaml`.
- Machine-readable `agents-mode` contract sources live in [`shared/agents-mode.schema.json`](shared/agents-mode.schema.json) and [`shared/agents-mode.presets.json`](shared/agents-mode.presets.json). [`scripts/validate-agents-mode-contract.py`](scripts/validate-agents-mode-contract.py) checks those sources against the shared YAML exemplar, the operator reference, and provider init surfaces.

Shipped production provider-order profiles:

These are the persisted production `externalPriorityProfile` choices shipped from the root surfaces, not the init-time preset shortcuts. Example integrations may define their own provider-local examples, but root production profiles stay on Codex plus Claude provider families only. `reserve` may appear only as a supplemental read-only candidate after primary Claude and Codex on advisory/review lanes.

| Lane | Balanced priority | Quality-first priority |
|---|---|---|
| `advisory.repo-understanding` | `claude > codex > reserve` | `codex > claude > reserve` |
| `advisory.design-adr` | `claude > codex > reserve` | `codex > claude > reserve` |
| `design.ui-ux-structure` | `codex > claude` | `codex > claude` |
| `worker.reasoning-constraints` | `claude > codex` | `claude > codex` |
| `worker.default-implementation` | `codex > claude` | `codex > claude` |
| `worker.systems-performance-implementation` | `claude > codex` | `codex > claude` |
| `worker.ui-implementation` | `claude > codex` | `claude > codex` |
| `worker.visual-graphics-visualization` | `claude > codex` | `claude > codex` |
| `review.pre-pr` | `claude > codex > reserve` | `codex > claude > reserve` |
| `review.security` | `claude > codex > reserve` | `codex > claude > reserve` |
| `review.performance-architecture` | `codex > claude > reserve` | `codex > claude > reserve` |
| `review.ui-visual-correctness` | `codex > claude > reserve` | `codex > claude > reserve` |

If a repo-local lane policy explicitly asks for consultant input at closeout, it should follow the configured `consultantMode`; `consultantMode: disabled` waives consultant closeout instead of blocking the batch. `parallelMode` is the general rule for whether any helper lanes are parallelized by judgment or only by explicit request, while `externalOpinionCounts` may still raise advisory or review lanes above `1` when the active policy wants multiple independent external opinions before advancing.

See [INSTALL.md](INSTALL.md) for quick install, pack-specific install details, dual-platform setup, and post-install customization.

Publication scan-derived push credit requires the actual native Git callback to receive one fresh bounded, reaped, non-empty Version 3 union of actual update commit/tree/blob graphs relative to content already disclosed to the same qualified receiver and a separate Version 4 result covering newly disclosed actual update roots, including noncommit objects. Version 2 and manual/default/path scan output remain diagnostic only and cannot authorize a push.

## Orchestration utilities

Two independence techniques ship on the Claude and Codex production lines:

| Technique | Stage | Claude | Codex |
| --- | --- | --- | --- |
| Review-loop | Independence at **verification** of one already-written artifact, across autonomous rounds | `/agents-review-loop` (`.claude/agents/contracts/review-loop.md`) | `$review-loop` (`skills/review-loop/`) |
| Design-panel | Independence at **generation**: N independently-framed candidate designs on one pinned problem, converged through one mandatory synthesis, before a single design exists | `/agents-design-panel` (`.claude/agents/contracts/design-panel.md`) | `$design-panel` (`skills/design-panel/`) |

Both are conditional, deliberate-cost techniques with narrow explicit triggers — neither auto-invokes on plain "design" or "review". Composition is sequential: design-panel generates and synthesizes once, then optionally hands its output to review-loop for verification. See `shared/references/design-panel-methodology.md` and `shared/references/review-loop-methodology.md` for the provider-neutral design.

## Common skills

In addition to roles, the pack ships **common skills** — workflow-focused capabilities that any role or the main conversation can invoke when the skill's description matches the current task. They package reusable methodology, gates, and evidence requirements without owning delivery.

Two archetypes:
- **Knowledge-style** — loaded into the caller's current context to inform how the caller performs the work.
- **Delegate-style** — additionally spawnable as a fresh-context subagent that executes the workflow and returns one self-contained artifact.

The governance index and runtime layout are defined in [`shared/AGENTS.shared.md`](shared/AGENTS.shared.md) under `## Common skills`. Each provider source tree carries its native form under `src.<provider>/skills/<name>/`, and Claude delegate-style skills additionally register a thin Agent-tool wrapper at `adapters/claude/agents/<name>.md`.

Currently shipped:
- `$windows-gui-manual-testing` — delegate-style; Windows desktop GUI manual visual verification with screen capture, hard crop validation, and theme/state evidence across toolkit/runtime variants.
- `$analyzing-video-bugs` — knowledge-style; frame extraction, scene-change detection, and dense sampling for any UI/animation/layout bug video.
- `$bug-hunting` — knowledge-style; systematic runtime-bug investigation via diagnostic logging.
- `$post-spawn-cleanup` — knowledge-style; settle selected spawn-owned resources through their existing creator and supported lifecycle controls, with stable identity and physical-teardown evidence.
- `$mathtype-book-page` — knowledge-style; bring translated technical-book DOCX pages to accepted MathType format.
- `$repo-cleanup` — knowledge-style coordinator; classify repository residue, route separately authorized owner work, recheck fresh evidence, and prepare transfer without becoming a mutation engine.
- `$manual-repo-transfer` — knowledge-style; inventory local state, create and validate a selected transfer bundle, and emit preview-only cleanup evidence.
- `$github-pr-review-bot` — knowledge-style; drive a GitHub pull-request review loop with the Codex review bot to a terminal result on the current remote head.
- `$explain-simply` — knowledge-style; reader-tailored plain-language explanations for concepts, code paths, results, decisions, and learner notes.
- `$generalize-from-instance` — knowledge-style; derive an owner-level general contract from a private case while retaining that case only as regression evidence.
- `$implementation-to-theory` — knowledge-style; reconstruct the theory, numerical algorithms, and derivation behind existing scientific code with equation-to-implementation traceability and verified technical illustrations.
- `$vak-dissertation-review` — knowledge-style; review of a Russian dissertation (диссертация) and autoreferat for a кандидат/доктор наук defense — нормоконтроль, novelty, ВАК compliance, borrowings, references, ВАК-list publications.
- `$vcpkg-ports-updater` — knowledge-style leaf specialist; admitted vcpkg overlay source/version synchronization and read-only named-root sweeps against each port's official upstream.
- `$vcpkg-builder` — knowledge-style leaf executor; one admitted vcpkg port/triplet or aggregate runtime gate with current-run receiving-side evidence.

## References and maintenance

- `shared/references/` contains the shared cross-provider design core that current and future provider packs can reuse.
- `shared/agents-mode.defaults.yaml` is the single editable YAML exemplar for provider default overlays in the monorepo. Keep it aligned with the machine-readable contract files, `shared/agents-mode.schema.json` and `shared/agents-mode.presets.json`; the pack validators call the shared contract check so docs, init helpers, defaults, and provider-order policy do not drift silently, and the normalizer reads the schema for provider/lane policy instead of carrying a second hardcoded provider universe. The resolver uses this exemplar for built-in defaults; installation does not materialize those defaults in user preference files. Standalone pack repositories keep one shipped pack-root default for self-contained install seeding.
- `docs/README.md` is the common branch-level docs entrypoint for operator semantics and runtime-layout references.
- [`docs/provider-runtime-layouts.md`](docs/provider-runtime-layouts.md) records the installed production runtime layout for Codex and Claude Code, with `global` and `local` scopes split explicitly so install/runtime paths are not confused with repo source trees.
- `references-codex/` contains Codex-specific addenda plus compatibility pointers for older reference paths.
- `adapters/claude/references/` contains Claude-specific addenda plus compatibility pointers for older reference paths.
- `subagent-operating-model` is no longer duplicated per provider pack: use the shared core for the canonical blueprint and the provider-local file only for runtime and repository concretization.
- `AGENTS.md` is the root development overlay for Codex provider-pack maintenance.
- `CLAUDE.md` is the root development overlay for Claude Code provider-pack maintenance.

Before publishing maintenance changes, validate the active provider surfaces:

```bash
bash src.codex/skills/lead/scripts/validate-skill-pack.sh
bash adapters/claude/agents/scripts/validate-skill-pack.sh
python scripts/sync-agents-mode-docs.py --root . --check
python scripts/validate-agents-mode-installers.py --root .
```

```powershell
python .\src.codex\skills\lead\scripts\validate-skill-pack.py
python .\adapters/claude\agents\scripts\validate-skill-pack.py
python .\scripts\sync-agents-mode-docs.py --root . --check
python .\scripts\validate-agents-mode-installers.py --root .
```

The docs sync command checks generated `agents-mode` tables, raised-count lists, and canonical YAML snippets against the JSON contract; use `--write` to refresh those generated blocks after intentional schema or preset edits.

The installer regression command creates disposable targets under `/.scratch/`, runs the Python production installers and the retained example-provider launchers, and verifies that stale `agents-mode` overlays are normalized to the current schema-backed contract. It also verifies manifest-owned Codex native-role installation and that upgrades preserve customized user roles.

Work-item execution tracking uses `agent-runs.jsonl` beside `status.md` for machine-readable agent state. Use `scripts/agent-run-ledger.* --work-item <path> init` for one-time migration of missing status sections and ledger files, `scripts/agent-run-ledger.* --work-item <path> append ...` to append one validated event with rollback on failure, `scripts/validate-work-item-state.* --work-item <path>` before single-item closeout, and `scripts/check-work-items-state.* --root . --stale-hours 24` before broad closeout or interruption recovery. The helpers catch stale agents, duplicate run IDs, missing evidence, inconsistent gates, or accepted artifacts that were never verified. `scripts/agent-run-ledger.* rollup --root .` (or `--work-item <path>` for one item) aggregates ledger events — runs by role, execution-role, gate, and status, evidence coverage, and a malformed-line count. `scripts/check-work-items-state.* --root . --max-age-days <N>` additionally reports (informational, never a failure) active items older than N days plus any open `Depends-on` blockers or dangling dependency targets.

The source installer now has a [fresh-file receipt bootstrap](docs/provider-receipt-planning.md#fresh-payload-receipt-bootstrap): an absent `.orche-install.v1.json` in the selected `.codex/` or `.claude/` root can record positively received new payload files through the existing transaction owner. On the default route, existing receipts and user document blocks remain untouched. This does not enable automatic receipt-driven update/uninstall, assert a copy layout, or establish historical storage authority. Physical creation and recovery remain unqualified; current evidence is pure/static source coverage.

For existing Claude instructions, the optional `--replace-claude-instruction PATH=SHA256` selects reviewed current `agents/NAME.md` or `commands/...md` bytes for a source-listed replacement. The existing transaction updates selected content and its receipt together; unselected instructions remain preserved. This is per-invocation selected acquisition, not automatic ownership inferred from a Version 1 (V1) digest. See the [selection contract](docs/provider-receipt-planning.md#explicit-selected-current-claude-replacement); physical replacement/recovery qualification remains open.

For a historical Claude instruction set, --replace-claude-receipted-instructions RECEIPT_SHA256 explicitly selects the current source-listed files in one exact existing receipt. Every selected file must still match its recorded bytes; a changed, missing or nonordinary selected file refuses the batch before content writes. This opt-in current migration reuses the same writer and receipt finalizer without claiming historical root continuity or changing the default route. See the [receipt selection contract](docs/provider-receipt-planning.md#receipt-selected-current-claude-migration).

Codex can separately replace a reviewed current document interval with --replace-codex-document SHA256:START:END, using exact full-document bytes and Python character offsets. The strict selected renderer preserves surrounding text and ignores literal END examples inside closed code, while the ordinary no-selection renderer stays unchanged. The shared transaction receives selected content and its receipt together; this is selected acquisition, not historical ownership. See the [Codex selection contract](docs/provider-receipt-planning.md#explicit-selected-current-codex-document-replacement). Physical replacement/recovery qualification remains open.

The optional `invoke-copilot-prompt.py` entrypoint supports explicitly bound, fresh prompt-only SDK Consultant and Reviewer tasks through the existing Windows launch and canonical receiving owners. It requires a preprovisioned runtime and explicit private authentication; it never falls back to a native CLI, downloads a runtime, or claims account identity or OS sandboxing. An explicit scoped Worker binding additionally uses Host-owned Read/Write/Edit tools with the existing per-effect permission and protected-path checks; it does not grant native shell or unrestricted filesystem access. Version-5 Consultant task bindings can continue an exactly received predecessor by evidence-run identity, using the actual completed session tip and existing single-successor claim; fork, Reviewer continuation and Worker continuation are not enabled. The existing Python Host child-Lead composition also supports explicitly selected Copilot decision sessions with canonical recovery; this is not a new CLI Lead mode or native-subagent control. These paths have offline evidence only, not installed/native acceptance. See [SDK execution](docs/sdk-execution.md).

The runtime helper surface is installed with production Codex and Claude packs as well: Codex gets the scripts under `$HOME/.agents/skills/lead/scripts/` or `<repo>/.agents/skills/lead/scripts/`, while Claude Code gets them under `~/.claude/agents/scripts/` or `<repo>/.claude/agents/scripts/`. That payload includes the pure Version 3 (V3) solution-attempt reducer at `solution_attempt/reducer.py` and the bounded process owner at `process_supervision/process_runner.py`. Process Runner Version 1 (`ProcessRunnerV1`) remains Windows-only: it owns provider-prompt operations and detached Slice A validation, while skill-pack validator child checks use it on Windows. On POSIX, the validator runtime, publication scanner, and installer hook-health runner own their private process groups through `process_supervision/posix_process_group.py`; generic `ProcessRunnerV1` remains unavailable there. Each external provider-prompt launch requires an absolute caller-owned `--terminal-receipt` path, reserved before provider/capture/ledger side effects. On POSIX, every path ancestor must be owned by root or the current user, and the final parent must be current-user-owned without group/other write access. A group/other-writable ancestor is accepted only for a root-owned sticky shared directory such as `/tmp` whose next held component is a current-user-owned nonwritable boundary. The wrapper holds every opened component identity, revalidates owner, mode, path, and leaf before and after durable commit/readback, and removes only the exact descriptor-identified leaf if reservation setup fails. A raced replacement or unverifiable descriptor identity is preserved and fails with `E_EXTERNAL_TERMINAL_RECEIPT_CLEANUP_UNVERIFIED`. After settlement and secure cleanup, the wrapper safety-scans one serialized V2 envelope, durably commits and reads it back, writes and flushes the identical line to stdout, then appends the optional ledger event; the caller owns receipt retention and deletion. On Windows, the migrated Python and Git child paths retain bounded output capture and descendant-process-tree settlement through runner-owned, executable-specific probes performed for the same run; adapters cannot self-attest. For direct single-executable Windows launches, the process owner qualifies the executable and argument-parser contract before reading the prompt. The Codex wrapper supplies its built-in parser contract; the ordinary Claude wrapper supplies none and refuses this route with `PSV1-ARGV-CODEC-UNSUPPORTED`. This contract is not proof of a live provider launch. Generic `ProcessRunnerV1` requests on POSIX fail at request validation with `PSV1-POSIX-ORACLE-UNAVAILABLE` before executable acquisition or subprocess creation. The returned result is non-success, does not claim an empty descendant tree, closes runner-owned resources, and starts no child. Kimi is explicit-only through fixed `kimi-code/k3` for policy-admitted read-only exploration/research/planning/review or mapped `external-worker` engineering. Its optional validated capability file may select admitted read tools/Model Context Protocol servers or scoped worker tools; omission preserves empty tools/servers/subagents and permission `reject`. Every result is independently verified, nonauthorizing, and outside `auto`. Grok remains unavailable in 1.x. The generic Windows command-line interface remains fail-closed unavailable, and a Rust implementation remains deferred to 2.0. The source-only durable operation store at `scripts/agent_run_persistence/operation_store.py` and route activation registry at `scripts/process_supervision/route_activation_registry.py` are not installed. See [docs/work-item-execution-tracking.md](docs/work-item-execution-tracking.md) for the sole operator runbook, including invalid-closure recovery. To group several work-items under one goal or milestone, see [docs/epics.md](docs/epics.md) (the epic -> work-item -> phase hierarchy). For durable cross-item architecture decisions see [docs/decisions.md](docs/decisions.md) (the ADR registry), and for standing cross-work-item dependencies see [docs/dependencies.md](docs/dependencies.md) (`Depends-on` edges + blocked/ready derivation). For the in-repo delivery-lessons registry see [docs/lessons.md](docs/lessons.md) (capture lessons learned so they survive a work-item's archival), and for the DoR/DoD vocabulary map onto existing admission and close gates see [docs/definition-of-ready-done.md](docs/definition-of-ready-done.md).

For release-relevant tracked changes, update `RELEASE_NOTES.md` in the same change before publication and explain the practical effect of the change, not just its title. Keep release notes in reverse-chronological `## YYYY-MM-DD` sections instead of one long-lived `## Unreleased` bucket, and run the repo-local gate before publication:

```bash
bash scripts/check-publication-gate.sh
```

```powershell
python .\scripts\check-publication-gate.py
```

## External launch permissions

Managed adapters supply actual assigned-role provenance and consume `--user-approved-launch` locally before `--`; that flag is only the caller projection of genuine exact-launch approval. Optional `--astra-task-authorization-json` instead carries a matching genuine Astra High/Extra high task authorization; caller-checked scope, revocation and limits still bind before covered repeats, and Max never uses it. `provider_prompt.launch` and the native selector share the pure `model_routing/launch_policy.py` rule. A complete selected logical package includes that nested module, including relocated transports; a FILE link on R/P does not move its companion namespace to the referent directory. Missing/broken mandatory support fails truthfully before effects. Prefer completing the qualified package; declared same-owner Assistance with all canonical rule, scope, genuine permission where needed, resources and readback guarantees may be selected by Root without a new ordinary permission loop. There is no catch-and-allow, raw-flag authority or automatic retry. Roleless direct-user compatibility does not permit managed callers to omit their assigned profession.

## License

This repository is licensed under the Mozilla Public License 2.0. See [LICENSE](LICENSE).

Optional Codex coordination Model: [implemented boundary, observed qualification and remaining work](docs/codex-coordination-model.md). One bounded Windows cycle is qualified; arbitrary orchestration is not. It is not automatically activated and does not provision dependencies.

Managed adapters supply actual assigned-role provenance and consume `--user-approved-launch` locally before `--`; that flag is only the caller projection of genuine exact-launch approval. Optional `--astra-task-authorization-json` instead carries a matching genuine Astra High/Extra high task authorization; caller-checked scope, revocation and limits still bind before covered repeats, and Max never uses it. `provider_prompt.launch` and the native selector share the pure `model_routing/launch_policy.py` rule. A complete selected logical package includes that nested module, including relocated transports; a FILE link on R/P does not move its companion namespace to the referent directory. Missing/broken mandatory support fails truthfully before effects. Prefer completing the qualified package; declared same-owner Assistance with all canonical rule, scope, genuine permission where needed, resources and readback guarantees may be selected by Root without a new ordinary permission loop. There is no catch-and-allow, raw-flag authority or automatic retry. Roleless direct-user compatibility does not permit managed callers to omit their assigned profession.

## Codex instruction layout

Project installs reuse an exact matching native global Orche policy while keeping
project-specific additions. Missing or different global rules retain the complete
local policy. Use `--standalone-instructions` for a portable project independent
of that global installation. See [instruction lifecycle](INSTALL.md#codex-global-backed-project-instructions)
for override precedence, preview, reapply and global uninstall implications.

## Codex native instruction ownership

The always-composed Codex `AGENTS.md` keeps the universal native-dispatch kernel. Detailed ordinary and named-mechanical procedures live in the already installed Lead `operating-model.md`; callers read its applicable named sections at the kernel's selection, submission, receiving and native configuration/install diagnostic triggers. This does not activate Lead or eagerly import the full operating-model. Resolve Source/project/global paths only within the already selected layout; a missing selected project procedure is not permission to use global content with project controls. Restore missing applicable content after handoff/compaction, reusing unchanged instructions actually present.

The existing Lead package/receipt update carries these sections for Codex and the common skill tree; they remain Codex-specific and do not alter Claude Agent or external dispatch. No installer mechanism, user-owned document handling, ordering or client limit changes. This reduces the eager payload but does not establish complete effective-budget coverage, runtime loading or post-compaction compliance; the standalone instruction-budget issue remains open.

## Terms and Abbreviations

- `SDK`: Software Development Kit; optional provider integration helpers, not launch authority.
- `Host`: existing invoking orchestration session that retains authorization.

- `AGENTS.md`: agent governance entrypoint assembled or read by Codex-compatible runtimes.
- `agent-run-ledger.*`: helper script family that initializes legacy work-item ledger files and appends validated `agent-runs.jsonl` events.
- `agents-mode`: Orchestrarium operator configuration overlay for delegation, provider routing, MCP use, and parallelism.
- `agent-runs.jsonl`: JSONL execution ledger stored beside `status.md` for machine-readable work-item state.
- `check-work-items-state.*`: helper script family that checks every active work item under a repository root.
- `reserve`: symbolic supplemental read-only candidate for advisory/review lanes; it runs after primary `claude` and `codex` and is not a worker or editing path.
- `reserveResolver`: scalar `agents-mode` key that binds `reserve` to `claude-sonnet`, `claude-wrapper`, a `wrapper:<command>` resolver, or `disabled`.
- `CLI`: Command-Line Interface, a terminal command surface such as `codex`, `claude`, or `kimi`.
- `Codex`: the OpenAI Codex runtime and production provider line in this repository.
- `Claude Code`: Anthropic's Claude Code runtime and production provider line in this repository.
- `externalProvider: auto`: Orchestrarium routing mode that uses only production-recommended providers, currently Codex and Claude.
- `externalPriorityProfile`: the active named provider-order profile used when `externalProvider: auto`.
- `externalPriorityProfiles`: the map of named routing profiles to lane-specific provider priority lists.
- `evidence`: concrete verification data such as a command result, artifact path, review result, log summary, or observed output supporting a gate.
- `Gemini`: a removed provider identifier retained only for fail-closed migration diagnostics.
- `JSON`: JavaScript Object Notation; structured data format used here for machine-readable contract files.
- `JSONL`: JSON Lines; one JSON object per line, used here for append-only execution events.
- `ledger`: append-only record of agent runs, gates, artifacts, and evidence for a work item.
- `MCP`: Model Context Protocol; a protocol for exposing tools and resources to agent runtimes.
- `power-mode`: init-time preset for hardest tasks where maximum useful result matters more than latency; starts from the `quality-first` provider-order profile.
- `quality-first`: production provider-order profile that biases near-tie advisory, source-bound, and review lanes toward Codex while preserving Claude-first lanes where the benchmark evidence gives Claude a clearer compact or visual-worker edge.
- `Qwen`: a removed provider identifier retained only for fail-closed migration diagnostics.
- `runtime`: installed provider-facing files and directories used by an agent tool outside the source tree.
- `schema`: structured contract describing allowed keys, values, defaults, provider sets, and routing shapes.
- `status.md`: human-readable recovery summary for the active work item.
