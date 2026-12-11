# Helper interface v1.1 (backward-compatible plan)

The plan below is an **internal working format**, not the original case's output_contract. The final `result.json` must follow the original case, including all original nested fields. The model reads source materials and creates the plan; the scripts do not infer scientific claims or generate them from filenames.

## Commands

Python 3.9+ and lxml are sufficient for inspect/build/audit. Optional PyMuPDF gives PDF text/crop support; Poppler is the fallback. Rendering uses actual LibreOffice and Poppler. Paths may contain spaces; quote them in shell commands. Scripts accept UTF-8 JSON (including BOM). No web/model service is used.

```bash
S=/skills/weekly-skill
python "$S/scripts/pdf_tools.py" /input/source.pdf --out /app/work/source-pages.json
python "$S/scripts/pdf_tools.py" /input/source.pdf --page 4 --crop 40 100 560 470 --dpi 180 --out /app/work/figure.png
python "$S/scripts/deck.py" inspect /input/template.pptx --out /app/work/template.json
python "$S/scripts/deck.py" build --base /input/template.pptx --plan /app/work/plan.json --out /app/output/talk.pptx
python "$S/scripts/deck.py" render /app/output/talk.pptx --out /app/output/previews --timeout 120
python "$S/scripts/audit.py" --plan /app/work/plan.json --deck /app/output/talk.pptx --base /input/template.pptx --render /app/output/previews/render.json --case /input/case.json --result /app/output/result.json --out /app/output/audit.json
```

The PDF crop uses physical page numbers starting at 1, coordinates in PDF points from top left. Inspect axes, labels, legend and context after cropping. Source-page cropping is extraction, not generation of scientific data. Text-only PDFs may still contain a graphic; do not rely solely on embedded-image extraction.

`inspect` lists actual slide order, top-level shape IDs/names/text/positions, layout/master shapes, relationships, fonts and hashes of protected template parts. Ordinary placeholder geometry follows slide-to-layout `idx` and layout-to-master type inheritance; table frames use their native `p:xfrm`. Each shape records the geometry source and whether axis-aligned box checks apply. Ambiguous inheritance, groups and rotations still need native inspection; never guess selectors. Theme fonts beginning with `+` are aliases; resolve the actual theme font and fontconfig fallback.

## Internal plan fields

Required top-level fields for full use:

- `case_id`: actual input identifier.
- `audience`, `goal`, `takeaway`: audience prior knowledge and concern, observable report purpose and supported central message.
- `constraints`: `talk_seconds`, `total_slides` (if fixed), optional `main_slides`, `qa_seconds`, plus original count/time interpretation and template requirements.
- `sources`: entries with `id`, real `path`, actual `sha256`. Relative paths are relative to the plan file. Hash after reading, not from an assumed version.
- `evidence`: unique `id`, `source` (source ID), exact human-readable `locator`, short actual `excerpt` and/or structured `data`. Supplement with physical PDF page, printed label, figure/panel, units, sample size, comparator and uncertainty where relevant.
- `selection`: candidates and main/notes/qa/omit decisions, audience/time rationale and evidence.
- `assumptions`, `uncertainty`, `qa`: explicit lists as needed.
- `slides`: ordered slide records, described below.

Slide record:

```json
{
  "id": "S2",
  "title": "A bounded result actually supported by the source",
  "role": "main",
  "seconds": 55,
  "pause_seconds": 5,
  "selection_reason": "The audience needs this comparison to judge the claim",
  "layout": "ppt/slideLayouts/slideLayout2.xml",
  "replace": [{"id": 2, "text": "A bounded result actually supported by the source"}],
  "remove_ids": [],
  "texts": [{"text": "Exact source credit", "box": [0.5, 6.7, 10.8, 0.25], "font_size": 11, "font": "Liberation Sans", "color": "334155"}],
  "images": [{"path": "figure.png", "box": [1, 1.7, 9, 4.5], "alt": "Describe the source figure and its comparison"}],
  "tables": [],
  "claims": [{"text": "A bounded result actually supported by the source", "strength": "direct", "evidence_ids": ["E2"]}],
  "evidence_ids": ["E2"],
  "notes": "Orient listeners to the axes and comparison, explain the limited conclusion, then bridge to the next slide."
}
```

This is a schema illustration, not source content or a finished slide. Coordinates and IDs are examples; use the measured template. The font/color are **not** defaults that override the supplied template.

Choose exactly one `source_slide` (1-based index of an actual existing slide) or `layout` (actual package path from inspect). `source_slide` preserves the whole slide, its objects and relationships except explicitly requested edits. `layout` creates a slide using that layout's placeholders and keeps the inherited master/layout graphics. Replace the prompts/unused instructional text and do not accidentally retain sample claims. All fields other than rendering operations are retained as evidence/planning information; they do not automatically appear on slides. In particular, `title` must also be written into a visible shape via `replace`/`texts`.

- `replace`: whole-text replacement by a top-level text shape's ID. Keeps its geometry, body properties and first paragraph/run style; newline or a string array creates paragraphs. **Not a mixed-rich-text/formula editor**: superscripts, per-run emphasis, hyperlinks and equations require native editing or explicit XML handling, followed by visual verification. Unreplaced shapes remain untouched.
- `remove_ids`: explicit optional shape removals. Do not remove required source figures or brand/structural elements.
- `texts`: native editable text boxes. `box` is `[x,y,width,height]` in inches. Optional `font`, `font_size`, `color` (hex), `bold`, `align` (`l`,`ctr`,`r`) and `lang`. Use inherited placeholders whenever possible; additions require measured geometry matching the template.
- `images`: source PNG/JPEG placed with aspect ratio preserved inside the box, never stretched. Contains `path`, `box`, `alt`; optional `name`. Paths relative to the plan are accepted. Build record logs pixel size, source hash and effective DPI. It does not certify scientific suitability or legibility.
- If `image.png.source.json` exists, its output hash must match the image; the build record retains its PDF crop/source metadata. The PDF crop tool reports sampling for embedded raster regions when PyMuPDF supports inspection. `minimum_raster_effective_dpi_advisory` estimates the weakest such region after display scaling; it is not a global quality score or a limit on vector detail. Poppler fallback reports sampling as unavailable.
- `tables`: native editable table, with `rows` as a rectangular array including header, `box`, optional `column_widths` summing to box width, font settings. Preserve precision, units, uncertainty and references. Do not transcribe missing data.
- `notes`: native presenter notes. Source IDs and locators are appended automatically. Keep source references out of spoken timing text where appropriate.
- `hidden`: defaults false; set only for explicitly permitted backup pages. All pages are rendered for inspection. `role: backup` excludes the page from main talk seconds, not automatically from fixed total count.
- `claims`: each factual title/bullet/annotation or spoken scientific point gets text, `strength` and `evidence_ids`. Nonfactual agenda/title pages can use `kind: framing`. A limitation such as “not tested externally” is factual and requires source support/verified absence.
- `numeric_checks` (optional): `{ "evidence_id":"E2", "key":"candidate", "value":8, "display":"8/12" }` compares to `evidence[].data[key]` and ensures the specified display appears in the saved slide. This is a consistency check, not source extraction or entailment proof.
- `visual_reading` (optional): compact `prior_concept`, `asset`, `read_order`, `visible_condition`, `takeaway_and_boundary`, `transition`; these guide actual layout and notes, not the final result contract. See `visual-sequence.md`.
- `layout_review` (optional): after viewing a flagged overlap, an intentional case can be recorded as `{ "shape_ids":[4,7], "disposition":"intentional", "reason":"The label sits in a verified blank source margin; no axis, legend or data is covered." }`. Use actual current shape IDs. The audit retains the intersection and declaration. Do not use this to dismiss an accidental overlap or to claim an image was viewed when it was not.

Q&A entries: `question`, `answer`, `slides` (plan IDs), `evidence_ids`, `uncertainty`, and optional `cannot_answer_from_source: true`. Use the original contract vocabulary in final output; these names are only the helper's schema.

## Outputs and exit behavior

`build` writes the requested PPTX and adjacent `evidence_map.json`, `build_record.json`, `speaker_notes.md`, `qa.json`, `qa.md`. It does not render, scientifically validate, or create a final case result. It never overwrites the input base. Build again from the original base plus an updated plan, preserving the prior run in a different output folder when needed.

`render` writes PDF, every page PNG, `rendered_text.txt` if pdftotext is available and `render.json` with actual command results and hashes. Existing preview filenames outside its new manifest may be stale; only listed files belong to that render. Review the rendered files. A return code of 0 means conversion completed, not that somebody viewed it. Missing renderer/failure returns 2 and a truthful error record.

`audit` returns 0 when mechanical checks have no errors, 2 otherwise; warnings and limits remain in its JSON. It checks source identity, text-source excerpt matches, evidence links, timings, counts, native notes, numeric consistency, internal package relationships, protected parts, unrequested shape preservation and render identity. If original `output_contract` is JSON Schema and jsonschema is installed, it validates it. For a prose/non-schema contract the Agent must perform field-by-field validation, including nested structures. No generic parser can guarantee that this contract has been understood correctly.

Helper boundaries: no legacy `.ppt`, macros, complex chart/SmartArt editing, animation authoring, or automatic re-templating across unrelated packages. Custom shows/sections fail explicitly because they reference slide IDs/order. Existing unchanged charts and formulas are preserved, but render them to check compatibility. Choose available native Office tooling when these functions are required. Required tasks must not be silently dropped merely to fit this helper.

`python scripts/layout_check.py talk.pptx --out layout-review.json` can inspect an existing deck alone. Audit includes the same content-box candidates. Boxes can overlap intentionally, and the check does not inspect glyph contours, alpha masks, text overflow, or all inherited background graphics. PDF text extraction can succeed even when an image covers the extracted text; inspect the actual PNG to resolve warnings.
