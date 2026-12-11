# Delivery and failure handling

## Template and edit scope

Read the original file, not a screenshot. Inventory slide size, slide masters, named layouts, placeholder IDs, theme fonts/colors, footer and page-number fields, logos and any required unchanged elements. Render the template/starting deck before major edits when its geometry is unclear. If the source deck and supplied template differ, determine whether the task asks for adaptation to the new template or preservation of the original; do not silently choose the easier option.

Keep original files immutable. Avoid deleting and rebuilding the entire deck when only selected pages need adaptation. Reuse native shapes and placeholders and preserve scientific graphics. An inserted title over an unchanged old title is not a valid replacement. Page order in `ppt/presentation.xml` is authoritative, not the numeric filename order. Actual template identity requires master/layout/theme relationships, not merely similar colors.

Native content expected: editable titles/body/captions/tables, real speaker notes and any charts/diagrams the case explicitly requires editable. A whole-slide image in a PPTX is not an editable presentation. Original evidence figures can remain images when no editable data exist, with that boundary recorded. Do not fabricate an editable data chart from a screenshot. Preserve source equations and symbols; if rendered to images as a compatibility fallback, disclose the limitation when editability is required.

## Inspect the real export

Use the platform's listed Office renderer. The helper uses a fresh LibreOffice profile to avoid lock contention and exports the actual PPTX to PDF, then PNG. Other actual renderers are acceptable; record command, version, file identity and failures. Do not make independently drawn PNGs/PDFs and present them as previews of the editable artifact.

Open each rendered page. Check the visible claim against the exact original source, chart/table labels and values, panel letters, uncertainty, equations, and the speaker notes. Inspect small footers, clipped plot legends, title wrapping, contrast, overlays, unexpected blank pages and font fallback. Actual diagram arrows must match the source. Verify the edited artifact can be opened; do not report PowerPoint playback unless that was tested.

Fonts: inspect actual theme and runs; use font discovery. A missing required font is a constraint issue, not permission to silently alter the design. Use an available acceptable substitute only when permitted, document it, and inspect all affected pages. If substitution violates the fixed template requirement, return a partial result with that explicit limit. Do not download fonts with unknown redistribution rights.

## Artifact set and final contract

Unless the original case specifies other names, use:

| Artifact | What it establishes |
|---|---|
| `talk.pptx` | Actual template-based editable presentation, native notes |
| `previews/*.pdf`, `previews/slide-*.png` | Actual render of this exact final editable artifact |
| `evidence_map.json` | Source versions, atomic claims, per-page bindings and limits |
| `speaker_notes.md`, `qa.md` | Speaking path, transitions and defensible answers |
| `build_record.json`, `render.json`, `audit.json` | Changes, tool outcomes, hashes and mechanical checks |
| `review.json` or `.md` | Actually performed source/visual review, remaining issues and fixes |
| `result.json` | Original case's output contract, case ID, actual status and artifact pointers |

A plain list of paths does not replace required content fields in the original contract. Read and enumerate every original top-level and nested requirement. Map each to a populated field with the correct type and meaning. For fields that request inline content, provide the content; for fields that request file paths, point to existing files. Retain original input IDs and field names. Validate JSON Schema if supplied; for prose contracts make a checklist. Keep supplementary metadata in sidecars if additional properties are forbidden. The helper's internal JSON is not a universal output contract.

Before declaring completion: every required field present; actual file paths exist; final PPTX opens; fixed count and time honored; required topics included; all factual claims checked; figures present and correctly bound; native notes match; Q&A prepared; real render inspected; no critical unresolved template/export/content problem. A technical pass alone is insufficient.

## Failure routes

| Failure | Action and honest status |
|---|---|
| A source or image is absent | Search actual input inventory/declared resources once; do not guess. Deliver supported sections with a missing-material list and affected slides. |
| PDF text/OCR is garbled | Render the relevant page and inspect it; OCR only as needed. Do not promote unverified symbols/numbers into direct claims. |
| Low-resolution figure | Prefer vector/page render or larger source crop with full labels. If still unreadable, simplify to a supported editable table/text where possible and disclose the missing visual. Upsampling does not restore information. |
| Source and requested conclusion conflict | Preserve the source's weaker conclusion and disclose conflict. Treat inference/hypothesis as such. |
| Fixed page/time constraint conflicts with content | Preserve required evidence and caveats; remove redundancy, use notes/Q&A, adjust transitions. Explain unsatisfiable constraints instead of inventing compliance. |
| A helper operation is unsupported | Use installed native Office/library tools within remaining budget; preserve the same provenance and audit requirements. Do not silently skip the task. |
| Rendering fails or required font is absent | Save the editable draft and error logs. Try one targeted correction/fallback renderer if available; record what remains unverified. |
| Budget nearly exhausted | Save supported editable content and all completed sidecars; update `result.json` as partial with exact omissions. Do not spend the remaining budget on a new toolchain. |

Separate “material missing”, “cannot determine from available evidence” and “execution failed”. Use the case's status enum where provided and add reason/limits in its designated fields. Retrying must address an observed issue, not loop indefinitely.
