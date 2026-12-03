# General-case over local symptoms

## Fundamental rule

Do not implement a local special case when the requested behavior, observed problem, or verified cause belongs to a broader state, contract, invariant, lifecycle, pipeline, or ownership boundary.

Default to implementing the general case owned by the underlying boundary. A narrow, surface-specific implementation is allowed only when the user or accepted task explicitly defines that exact limited boundary, and the implementation records why the broader case is intentionally out of scope.

This is a correctness rule, not a request to make everything abstract. The right implementation targets the correct concept/abstraction level: the smallest owner-level class that explains the verified requirement or cause. It must work for unfamiliar scenarios valid under the accepted contract, not only observed or enumerated examples, while remaining no broader than that contract or a simpler owner requires.

Correctness beats development speed unless the user explicitly scopes the work as prototype, fastest-path, throwaway, or otherwise time-boxed. Here, speed means delivery speed, not application/runtime speed. Runtime speed, latency, throughput, memory, and other performance constraints remain correctness inputs for performance-sensitive work and optimization work.

This applies to all implementation work: new features, behavior changes, UI changes, refactors, workflow changes, tests, documentation that defines behavior, and bug fixes.

## Operational test

Before editing or committing an implementation, answer these checks:

1. State the verifiable guarantee, not the mechanism. Name what must remain true across supported cases, including failure, refusal, interruption and mechanism replacement where applicable.
2. Identify the concept and the boundary that owns this guarantee: state, contract, lifecycle, pipeline, or component.
3. Check the reported case and sibling modes, surfaces, input shapes, or timing windows. If those checks also expose a different defect, retain it with evidence and a next action in the existing record. For example, a shared deadline can explain several interrupted operations, while an independently confirmed rollback defect belongs to the rollback owner. Do not hide that defect or conflate the two fixes. Where the guarantee is shared, vary inputs or configuration rather than the mechanism. A separate path needs a distinct guarantee; cite the evidence for it.
4. In the existing acceptance record, show evidence for the reported case, a distinct supported sibling and relevant failure behavior at the responsible boundary. A single passing example does not cover the shared guarantee. Use the actual consumer boundary: later recovery is a separate result, not proof that the guarantee held during failure. If a relevant case is unverified, report the remaining gap; if it does not apply, record why. Keep any intentionally narrower acceptance scoped to its approved boundary.
5. If the design trades correctness for development speed, cite the explicit user scope.

## Operational ladder

Use this ladder when a request names one concrete example:

1. Visible symptom or requested example.
2. Common concept behind it.
3. Owner/invariant that governs the concept.
4. Sibling cases the same owner must keep consistent.
5. Smallest correct implementation at that owner.
6. Explicit special-case boundary only if the broader class is user-rejected, out of scope, or disproved by evidence.

## Commit discipline

The commit body for an implementation must state the preserved or generalized invariant when the user request or visible symptom names only one example of a broader class.

If the patch intentionally implements only one special case, the commit body must include:

- the explicit user-approved boundary;
- the broader cases left untouched;
- the verification that those broader cases are either unaffected or intentionally out of scope.

## Banned justifications

These are not valid reasons for a narrow fix:

- "The user mentioned only this mode."
- "The example was visible only here."
- "This is the fastest patch."
- "Other modes probably do not hit it."
- "We can generalize it later."
- "The correct abstraction would take longer."

## Terms and Abbreviations

- **General case**: the full class of behavior governed by the same requirement, cause, owner, or invariant.
- **Concept/abstraction level**: the level of behavior being changed, from one visible symptom up through the owner-level invariant that explains all sibling cases.
- **Invariant**: a rule that must remain true across all relevant states.
- **Owner**: the module, state machine, contract, lifecycle, or pipeline boundary responsible for maintaining an invariant.
- **Local special case**: an implementation that handles one visible example while leaving the owner-level class undefined or inconsistent.
