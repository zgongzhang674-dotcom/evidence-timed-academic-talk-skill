---
name: evidence-timed-talk
description: Organize existing research materials into an audience- and time-specific academic presentation, with claim-to-source evidence, editable template-based slides, speaker notes, questions and real render checks. Use for lab meetings, defenses, reviews, or adapting an existing academic deck.
---

# Evidence-timed academic talks

Deliver a talk someone can present and another person can audit. The case's actual materials and instructions are authoritative, including fixed audience, duration, total slide count, supplied template and starting deck. Do not merely summarize a paper in section order. This skill organizes existing scientific content; it does not invent experiments, produce new scientific figures, or replace a full literature review.

## Start with the real contract

1. Read `/input/case.json`, the actual `task.md`, and the available `environment/resources.yaml`. Locate files from their actual paths; inspect `/input` if a relative path needs resolving. Read the full `output_contract`, including nested fields and named output paths. Keep `case_id` exactly as given. Case facts take priority over this skill's examples and internal schema.
2. Create `/app/work` and `/app/output`. Save an early, honest partial `result.json` with the case's required fields, available input identifiers and explicit unfinished work. An artifact path is populated only after the file exists. Do not substitute our internal plan schema for the original result contract.
3. Inventory the research materials, template and starting slides. Distinguish creation, audience adaptation and a scoped edit. For a scoped edit, record exactly which slides/objects/notes may change; keep the others intact. Read full designated sources, including methods, results, captions and limitations. Use PDF text extraction and inspect figure/table pages visually. OCR only where needed; verify symbols and numeric cells against page images. Read actual source content even if its domain conflicts with a filename or label. Record unresolved conflicts instead of filling gaps from memory.
4. Identify: report goal, listeners' prior knowledge, expected decision, language, talk seconds, Q&A scope, required total/main/backup pages, required topics/figures, template constraints and edit scope. Explicit numbers win over default heuristics. If a noncritical preference is absent, state a reasonable assumption; if a necessary source is absent, continue with supported partial work and identify the missing material.

Discover this skill's directory (normally `/skills/weekly-skill`); run its scripts by absolute path. The tools use local files and no API keys. Do not install a new model, call a second LLM service, or launch a web application. Budget is 900 seconds and 64 model requests: aim for source/contract inspection in the first 20%, planning in 15%, a saved editable first draft by 60%, and reserve the rest for render/review/repair. Save useful partial files early. Prefer a few batched operations over one tool call per slide.

## Organize before drawing

Read [references/method.md](references/method.md). Write `/app/work/plan.json` using [references/interface.md](references/interface.md).

- State an observable audience goal and one central takeaway, with the scope/uncertainty the evidence supports.
- Build an evidence ledger from the actual sources. Give each factual claim a source path, SHA256, exact locator and short supporting excerpt/data. Separate **directly reported**, **inference**, **hypothesis**, **missing**. Bind every factual title, number, figure, caption and substantive spoken claim, not just a bibliography at the end. Material on a source page is not automatically evidence for the title.
- Record content decisions: main slide, notes, Q&A/backup or omitted, with audience/time rationale. Keep caveats that change the interpretation on the relevant page; do not hide the only limitation in unused backup material.
- Design an intelligible dependency order: problem/stakes → necessary concept/method → result/comparison → boundary → takeaway/next decision. Reviewers may need the bounded result earlier; group meetings may need method and failure detail. Explain transitions. Reading the titles alone should reveal the argument.
- Give each slide one central message, a specified figure/table/panel or other appropriate evidence, a chosen real layout, allocated seconds, original speaker notes and evidence IDs. Notes explain how to read the evidence and bridge to the next page; they are not a copy of all visible text. The deck must contain native speaker notes, with a separate notes file for easy review.
- For a figure-heavy talk, use [references/visual-sequence.md](references/visual-sequence.md) to make the reading path explicit. State the necessary prior concept, the actual panel/axis/comparison to point at, the bounded takeaway and the next-page dependency. Keep the condition that changes a result's meaning visible beside that result. End by returning to supported evidence as well as its limit.
- Reconcile sum of main-slide seconds with the specified talk budget and separately handle Q&A. Fixed page count includes cover/references/backups if the case says so. Never silently add a cover, appendix or bibliography beyond the count. When extra slides are disallowed, keep additional Q&A in `qa.md`.
- Prepare questions about mechanism, data, controls/comparability and limits. Each answer gives the relevant slide and exact evidence, an appropriate level of certainty, and what the source cannot answer. Do not improvise absent effect sizes, significance, external validity or mechanism.

## Build from the supplied editable template

Read [references/delivery.md](references/delivery.md) and only the needed parts of [references/interface.md](references/interface.md).

The portable helper works with real PPTX/POTX package parts, original masters, layouts, themes and notes:

```bash
python /skills/weekly-skill/scripts/deck.py inspect /input/template.pptx --out /app/work/template.json
python /skills/weekly-skill/scripts/deck.py inspect /input/starting.pptx --out /app/work/starting.json
python /skills/weekly-skill/scripts/deck.py build --base /input/starting.pptx --plan /app/work/plan.json --out /app/output/talk.pptx
```

Use only paths that actually exist. For new work use the actual template as `--base`. For adaptation use the actual starting deck, respecting the case's template requirement. If it is based on a different master, use an installed Office editor to transfer the specified layout correctly; copying its colors is insufficient. Preserve unrequested content and source files. If the helper cannot represent a required operation (such as editable chart creation, complex SmartArt changes or re-templating across unrelated packages), use the installed Office tools/library and still run our audit. It is an aid, not a restriction to text-only slides.

Use real placeholders and the measured content area. Retain template fonts/colors, logos, slide dimensions, required page-number fields and protected shapes. The helper can create slides from layouts or clone selected existing slides, replace selected text, add editable text/tables and place actual source PNG/JPEG figures. Supply `source_slide`/`layout` explicitly; never assume layout number 1 is the needed layout. Tables and newly authored text remain native. Preserve the exact original plot when raw data are absent; extracted plots may be images inside an otherwise editable deck. If editable charts are explicitly required, use native charts with verified backing data and disclose unavailable values.

For a small correction inside existing styled text, prefer `replace` with `old_text`/`new_text` over rebuilding the whole text box. It retains unmodified runs, subscripts and paragraph styling; it does not edit equation objects or fields. Use `notes_mode: preserve` on unchanged source-slide notes, and replace notes deliberately when the audience or scientific explanation changes. Read the narrow-edit interface before using it.

The inspector reports ordinary inherited placeholder positions, table frames and master shapes. Geometry marked unresolved, rotated or grouped still needs native/visual inspection. Prefer provided editable/vector figures before raster crops; a large PNG made from a low-resolution image is still a low-resolution source. `pdf_tools.py` records embedded-raster sampling where available, and `build_record.json` retains crop provenance and display-scale advisories.

Select an actual supplied figure/table, include its panel label, caption context, legend, axes and units, and identify it visibly and in notes. Use a high-quality crop of the source page if extraction loses labels. Do not redraw curves or reconstruct data from imagination. For crop coordinates see `pdf_tools.py --help`. If a figure is missing, say so and use supported text/table evidence where possible. Do not call a decorated text page an evidence figure.

## Render, inspect and deliver

```bash
python /skills/weekly-skill/scripts/deck.py render /app/output/talk.pptx --out /app/output/previews
python /skills/weekly-skill/scripts/audit.py --plan /app/work/plan.json --deck /app/output/talk.pptx --base /input/starting.pptx --render /app/output/previews/render.json --out /app/output/audit.json
```

The render command converts the actual PPTX to PDF with LibreOffice and rasterizes every page. Inspect **all** slide previews, not just exit codes or a contact sheet: title fit, readable text/axes, figure-claim match, formulas, colors, clipping, overlap and master compliance. Reopen the saved PPTX to check slide count, native notes, text/editable objects, layout relationships and unchanged master/theme hashes. The audit detects mechanical inconsistencies; it does not certify scientific correctness, persuasive quality, visibility or timing. Audit warnings need a reasoned disposition. Use [references/final-review.md](references/final-review.md) for the source-first and audience-first review. Correct demonstrated problems, then re-render and audit the final version.

When the source template itself renders badly, check its original export and `font_matches` before redesigning slides. Record the actual required font families in `constraints.required_fonts` when specified; do not include unused language fonts merely listed in a theme. A missing required font is not fixed by shrinking all text. Use legally available provided fonts or the native renderer when available; otherwise disclose the unresolved substitution. The package must not depend on fonts from the skill author's computer.

Audit now lists content-box intersections and their front-to-back order. A PDF text extractor can still find words that an image covers: resolve these candidates by actually viewing the PNG. Move or resize conflicting objects; for an intentional label/background overlay record the exact shape pair and reason in `layout_review` only after checking it. A zero-candidate report cannot certify legibility or internal text fit.

Keep a revision record with reason, changed slide IDs and actual before/after hashes. Record actual renderer/version, fonts requested and resolved, files and hashes, failed commands and repairs. Record visual review per slide only after actually viewing it; never write a fabricated review, playback check or measured rehearsal. A timing estimate is not a timed oral rehearsal.

Final `/app/output` should contain the editable deck, real PDF and page PNG previews, structured evidence map, speaker notes, Q&A, decision/change log, audit/render records, and `result.json` retaining **all original output_contract fields and case_id**. Add helpful auxiliary fields only if allowed by the original schema; otherwise use sidecars. See the delivery reference for a contract checklist. End with explicit status and uncertainty, not invented benchmark scores.

Use the original status vocabulary if specified. Distinguish missing material, scientifically indeterminate content, tool failure, and partial delivery. Render failure means the editable draft can still be returned, but render/playback verification is incomplete. Never mark a case complete merely because files exist. Do not leave the early partial JSON unchanged after delivering final artifacts.

## Usage and maintenance

See [README.md](README.md) for installation, an invocation example, limitations and version. [examples/README.md](examples/README.md) is a runnable synthetic interface demonstration, not an official answer. Research provenance is summarized in [references/sources.md](references/sources.md). Never copy example facts into a case.
