# Shared governance glossary

Terms, abbreviations, role names, status labels, and provider names used across the shared governance spine (`shared/AGENTS.shared.md` → installed `AGENTS.md`) and its references. A glossary is reference material by definition — it is read on demand, not loaded into every session — so it lives here rather than in the always-loaded spine.

- `ADR`: Architecture Decision Record; a durable document recording an architecture decision and its context.
- `quick-fix`: the execution-first route used only when the shared admission predicate is fully satisfied; any failed predicate requires re-classification.
- `AGENTS.md`: repository or install-level governance file read by agent runtimes that support this convention; in this repo it is the installed copy of the shared spine.
- `API`: Application Programming Interface; an externally observable interface exposed by code or services.
- `artifact`: a concrete output such as a brief, research memo, design, plan, patch, review, report, or closure note.
- `ASSUMPTION (UNVERIFIED)`: the required label for any decision-driving claim that has not been verified by one of the four evidence categories.
- `BLOCKED`: workflow state reserved for a real external blocker, unavailable prerequisite, or missing required decision.
- `build-vs-buy gate`: the decision point where an implementation chooses between existing mechanisms and a new custom implementation.
- `CAD`: Computer-Aided Design; software and file formats used for technical drawings, geometry, or engineered layouts.
- `CI`: Continuous Integration; automated checks run by a build or repository service.
- `CLI`: Command-Line Interface; a tool invoked from a shell or terminal.
- `correlation ID`: an identifier used to connect logs, events, requests, and state changes that belong to one user action or workflow.
- `data point`: one concrete observed value, log line, field, return code, screenshot fact, or command result used as evidence.
- `gate`: an acceptance point that must verify an artifact before work advances.
- `general case`: the full class of behavior governed by the same requirement, cause, owner, or invariant.
- `concept/abstraction level`: the level of behavior being changed, from one visible symptom up through the owner-level invariant that explains all sibling cases.
- `hash`: a deterministic digest of file bytes or content; useful for identity checks but not visual verification.
- `hand-roll`: implement custom logic from scratch instead of using an existing repo mechanism, framework feature, installed dependency, or mature optimized library/tool.
- `invariant`: a rule that must remain true across all relevant states.
- `kostyl`: a workaround or crutch that hides a symptom without correcting the root-cause logic; allowed only as an explicitly-labeled `WORKAROUND`.
- `local special case`: an implementation that handles one visible example while leaving the owner-level class undefined or inconsistent.
- `Markdown`: a lightweight markup format used for repository documentation.
- `mature optimized library/tool`: a maintained external solution with enough adoption, documentation, versioning, compatibility evidence, and fit for the task's correctness/performance constraints.
- `MCP`: Model Context Protocol; a tool/server protocol used by some agent runtimes.
- `metadata`: descriptive file or runtime information such as dimensions, timestamps, MIME type, or generator fields.
- `MIME`: Multipurpose Internet Mail Extensions; a standard content-type label family used to describe file or payload formats.
- `PASS`: workflow state meaning a scoped artifact has passed the relevant gate.
- `provenance triad`: for a computed-results table, the (1) formula/model/procedure, (2) code/script path, and (3) input artifacts that together let the values be reproduced and audited.
- `provider`: an execution backend or model family such as Codex, Claude, or Kimi.
- `pub/sub`: publish/subscribe messaging; a pattern where publishers emit events and subscribers receive them through a shared channel.
- `QA`: Quality Assurance; verification work that checks behavior, regressions, and acceptance criteria.
- `REVISE`: workflow state meaning an artifact must return to the same role for bounded correction.
- `SLA`: Service-Level Agreement; an external reliability or performance commitment.
- `SLO`: Service-Level Objective; an internal reliability or performance target.
- `spine`: the always-loaded `AGENTS.shared.md` content; carries the binding operational form of every rule, with elaboration in `shared/references/`.
- `SSE`: Server-Sent Events; an HTTP-based stream used by servers to push events to clients.
- `TeX`: a typesetting system and math-notation language used by many Markdown math renderers.
- `UI`: User Interface; the user-facing interaction surface.
- `UX`: User Experience; usability, flow, comprehension, and interaction quality.
- `visual artifact`: an image, diagram, drawing, render, chart, plot, screenshot, CAD/exported drawing, or similar visible output.
- `WORKAROUND`: the required commit label for a kostyl, disclosing the named-but-unfixed root cause, scope, and lifetime.

## Design and review principles

Use these questions to apply the existing architecture, ownership, and usability rules. They do not create new gates, required layers, or exceptions to a contract.

| Principle | Review question |
| --- | --- |
| **S** ? Single Responsibility Principle | What is this boundary's responsibility, and which distinct reasons to change belong to another owner? |
| **O** ? Open/Closed Principle | Can a supported variation use a justified extension point without changing stable behavior? Do not add a speculative seam. |
| **L** ? Liskov Substitution Principle | Does a drop-in replacement preserve observable results, preconditions, errors, and other promised guarantees? |
| **I** ? Interface Segregation Principle | Does each client depend only on the operations it needs? Split an interface only where the client contracts differ. |
| **D** ? Dependency Inversion Principle | Does policy depend on the contract it needs rather than a concrete I/O, vendor, or framework detail? Add an abstraction only when it earns that responsibility. |
| **KISS** ? Keep It Simple, Stupid | What is the simplest option that meets the full contract, including failure cases? A short patch that hides complexity is not a simpler solution. |
| **DRY** ? Don't Repeat Yourself | Does a rule or fact have one authoritative owner? Similar-looking code with independent reasons to change need not share an implementation. |
| **YAGNI** ? You Aren't Gonna Need It | What accepted requirement or evidence justifies this feature, layer, or extension point now? |
| **POLA** ? Principle of Least Astonishment | Does the action match its label, scope, and visible effects? A check must not silently become a repair. |
| **CQS** ? Command?Query Separation | Does the query leave domain state unchanged and the command make its effects explicit? A command may return a receipt or outcome. |
| **GRASP** ? General Responsibility Assignment Software Patterns | Which owner has the information, authority, and lifecycle needed to preserve the guarantee with low coupling? |
| **SSOT** ? Single Source of Truth | Which source decides the fact, and how do readers distinguish current projections from stale copies? |

SOLID groups the first five principles. Use the existing [architecture layering guidance](../architecture-layering-hygiene.md) for concrete design checks and the [general-case rule](general-case-over-local-symptoms.md) for verification at the owning boundary.

## Engineering-hygiene working definitions

- `owning boundary`: the module, interface, or approved extension seam responsible for a behavior or invariant.
- `owner`: the module, state machine, contract, lifecycle, or pipeline boundary responsible for maintaining an invariant.
- `external contract`: any promise observable outside that boundary, including APIs, configs, schemas, file formats, persisted-state expectations, events, or CLI surfaces.
- `repo-standard checks`: validation commands, tests, lint, typecheck, build, publication scan, or review checklist the repository defines.
- `repo-standard mechanism`: an existing repository-owned helper, subsystem, framework convention, dependency, or script that already owns the relevant capability.
- `runtime speed`: application execution speed, latency, throughput, or responsiveness; a performance constraint, not development speed.
- `stack choice`: the selection of repository mechanism, framework feature, dependency, library/tool, service, or custom implementation used to deliver a capability.
- `smallest safe reversible subset`: the narrowest change that moves work forward without locking in unresolved policy, architecture, or behavior.
- `ambient input`: hidden runtime influence such as wall clock, locale, timezone, filesystem ordering, process-global state, ambient env vars, or uncontrolled randomness.
