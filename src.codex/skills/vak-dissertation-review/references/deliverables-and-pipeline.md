# Deliverables and build pipeline

## The deliverable set

Cluster findings into advisory documents, one per dimension-cluster, each with severity labels and a
proof under every note. A proven clustering is **6 documents** for a full VAK package. Adapt it to
the input profile in `../SKILL.md`: produce only requested, applicable outputs for actual review
targets. An absent autoreferat does not create an autoreferat report; coursework or diploma work
does not acquire a VAK-audit requirement from this table.

**Contents:** [Deliverables](#the-deliverable-set) · [Toolchain](#reference-toolchain-one-proven-way--adapt-freely) ·
[Register and correction loop](#one-evidence-register-and-correction-loop) ·
[Build and verify](#build--verify) · [Environment](#environment-notes) · [Terms](#terms-and-abbreviations).

| Document | Dimensions (see `review-dimensions.md`) | Formulas? |
|---|---|---|
| Замечания к диссертации | J formulas, K numbers, O figures, A structure, L references, P numbering, Q PDF/metadata | yes |
| Замечания к автореферату | same applicable dimensions for the actual автореферат + related-target identity when in scope | yes |
| Новизна / ВАК-аудит | B/C новизна, D степень разработанности, E паспорт, F ВАК, M публикации, N патенты | no |
| Русский язык и плагиат | H язык, G заимствования, I внутренние повторы | no |
| Сводная рецензия | executive summary + достоверность table + priority recommendations | no |
| Предложения по усилению работы | constructive forward-looking "how to strengthen" | no |

Severity labels: `[КРИТ]` / `[ВАЖНО]` / `[КОСМ]` (red / amber / green). Tone: рекомендательный.

If the chosen workflow generates DOCX, edit its canonical inputs and rebuild rather than
editing derived output. Do not introduce a generator for a one-off editable document. Keep any
extracted text as working evidence, not as the source of truth for page or formula findings.

## One evidence register and correction loop

Use the existing correspondence matrix (`verification-discipline.md` §11) as one finding/evidence
register, not an additional mandatory file. Keep a stable record identifier (ID), the finding or
question, exact source/version/location, decisive evidence, current status, what is still needed
and affected outputs. Summary, detail, tables and other requested views refer to that same record.
When a base, condition, source or status changes, update its affected views and links, retaining
revision chronology and the evidence for superseded conclusions. Repairing the review package
is distinct from resolving an open scientific question that needs the author's evidence.

Before final delivery, repeat audit → correction → affected recheck within the declared current
scope until the recheck finds no new confirmed report defect and confirmed report defects are
resolved. Reuse accepted checks over unchanged inputs and dependencies; recheck changed evidence
and propagated effects. Keep supported findings about the underlying work and unresolved author
questions explicit. Do not substitute a fixed number of rounds for this evidence, expand the scope
silently or launch perpetual/model automation; independent checking follows the existing §6 authority.

## Reference toolchain (one proven way — adapt freely)

The skill was developed with this toolchain; it is a recommendation, not a requirement. Any stack that
produces editable docx with real formulas and proof anchors works.

- **Layout:** a docx library (e.g. docx-js / python-docx). Define small helpers once — a run, a
  justified body paragraph, headings, a table, bullets/numbered — and a sub/superscript parser so
  `M_i`, `P_вх`, `Re ε` render correctly in body text. Tables: horizontal rules only (top/bottom + a
  rule under the header), no header fill, no verticals/grid. One unified font and size palette
  (body ≈ 11 pt; headings/title larger; footer smaller).
- **Formulas:** when requested, emit **editable** equations (e.g. MathType `Equation.DSMT4` OLE, native Office Math / OMML, or the selected editor's equation format),
  not images, so the author can edit them. A clean pattern: the generator writes text placeholders
  plus a `key → LaTeX` map; a converter swaps each placeholder for an OLE object. Scale the OLE to the
  body size (scale ≈ body_pt / native_pt) and width-cap display formulas.
- **Borders:** a post-pass that applies the horizontal-rule grid to every table.

### Transferable gotchas (if you use a docx-js + MathType OLE pipeline)

Each cost a debugging cycle and generalizes:

- If a generator **regenerates its formula map from inline source on every run**, edit the formula
  source in the generator, never the generated map JSON (it is clobbered on regen). If a generator
  does NOT regenerate its map, edit that JSON directly. Know which is which.
- **Placeholder keys that sit inside body text must avoid characters the sub/superscript parser eats**
  (e.g. `_`), or the placeholder breaks. Keys built outside the parser (display equations) are immune.
- A Word-COM converter needs **native absolute paths**; relative/forward-slash paths fail. Build those
  absolute paths by resolving a repo-relative scratch path to absolute **at call time** — do not hardcode
  a workstation path, and do not let the resolved absolute path (it carries a username / drive letter)
  land in a generated review doc, a committed generator, or a session log. Keep it scratch-local.
- Regenerating a base docx **wipes its OLE** — re-run the formula converter after any map/base change;
  OLE lives only in the final.

## Build & verify

For the reference generator route, produce the base DOCX, convert any placeholders to the requested
editable equations, and apply its table-border pass. A different selected toolchain can implement
these steps directly. Keep candidates in the working area until the final-artifact checks below
are complete; deliver the requested final DOCX/PDF set, not an intermediate build.

**Verify the build — do not skip:**

- Check built finding identities and anchors using `verification-discipline.md` §8; a count only
  helps check artifact completeness.
- When applicable, confirm no unresolved template/formula placeholders. Check native equation
  content/editability and its rendered preview independently in the selected toolchain. For a
  prose-only revision of an existing editable document, preserve unchanged native equation objects
  and their relationships. A matching preview or object count alone proves neither native content
  nor editability; an OLE-object count is only a completeness check for an OLE route.
- **Bind acceptance to the exact final artifacts.** Record their identities/content hashes, the
  rendered PDF or page-image set and page count. A check of a source document, earlier export or
  metadata is not visual acceptance of the current final files.
- **Inspect every page of each newly generated report.** Check text and table continuity, clipping,
  overlaps, pagination, captions, formulas and cross-references. Inspect images at their intended
  final size: axes, labels, legends, units and line distinctions must remain readable. DPI or
  pixel dimensions are diagnostic data, not a pass criterion by themselves.
- **Reuse accepted unchanged pages for a local revision.** Retain the prior exact artifact/page
  identities and inspection receipt; verify that the reused pages and relevant content/layout
  dependencies are unchanged. Inspect all changed pages and propagated effects (for example,
  reflow onto a following page), and reconcile the complete current page set. A count match or an
  old receipt alone is insufficient. If unchanged-page equivalence cannot be established, inspect
  those pages again rather than carrying acceptance forward.
- **If a workbook is requested:** retain stable record IDs and links to the relevant literature/source
  rows, exact source locations and remaining evidence needs. Where status sheets separate records,
  a status change moves the owning view without changing the ID; preserve reciprocal links between
  the record, its current status sheet and its literature/source row. Verify actual native hyperlink
  destinations, not only display labels, truncated addresses or diagnostic text. Check full wrapped-row
  visibility and appropriate print ranges; reconcile totals against typed rows and declared counting
  units. This does not require an XLSX workbook for a review that did not request one.
- **If a combined PDF is requested:** derive bookmarks and internal links from actual semantic
  headings and their final positions. Verify destinations in the exact final combined artifact;
  treating the first extracted line as a heading is not evidence of correct navigation.
- Report incomplete visual inspection as pending acceptance of the affected deliverable, with exact
  coverage. It does not invalidate unrelated scientific checks already supported by their evidence.
  Apply PDF/A or a specific equation-editing requirement only when the selected delivery profile
  requires it.

## Environment notes

Use the libraries the chosen toolchain needs (e.g. Node + a docx lib; Python + a Word-COM bridge +
MathType on Windows for OLE). Render-check formulas with a PDF rasterizer (`pdftoppm`); extract text
with a PDF/zip extractor. Keep the pipeline on a persistent disk (not a volatile RAM/temp drive).
For Unicode extraction and source-anchor checks, use `verification-discipline.md` §8.

Keep all intermediate artifacts — extracted plain-text chapters, the список-литературы dump, `pdftoppm`
render crops, generated base docx, and any Word-COM export PDF — under a repo-local `.scratch/` working
area, never beside the source PDF or in the delivery folder. Any Word-COM `ExportAsFixedFormat` / render
call must pass an explicit absolute `OutputFileName` under that scratch area (the default path saves next
to the source and contaminates the delivery boundary). Copy only the requested, verified final review
artifacts to the delivery folder.

## Terms and Abbreviations

| Term | Meaning |
|---|---|
| ВАК | Высшая аттестационная комиссия (Higher Attestation Commission). |
| DOCX | Office Open XML word-processing document format. |
| XLSX | Office Open XML workbook format; a workbook is delivered only when requested. |
| ID | Identifier retained for the same record across status and output-view changes. |
| PDF / PDF/A | Portable Document Format / its archival-conformance profiles. |
| OLE | Object Linking and Embedding, the embedded-object mechanism used by the example MathType route. |
| OMML | Office Math Markup Language, the native Office equation representation. |
| COM | Component Object Model, the Windows automation interface used by the example Word export route. |
| JSON | JavaScript Object Notation, a structured text format used by the example formula map. |
| DPI | Dots per inch, image-density metadata; readability is checked in the final rendering. |
