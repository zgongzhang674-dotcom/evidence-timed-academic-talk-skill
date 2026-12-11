# Evidence-timed academic talks — 1.2.0

An Agent skill for organizing existing scientific material for a specified audience and duration, while preserving exact evidence, native editable templates, speaking notes and reproducible export checks.

## Install and invoke

Place this directory where your Agent loads Skills. Entry point is `SKILL.md` with valid YAML name/description. In the Playground runtime it is installed as `/skills/weekly-skill`. Invoke, for example:

> Use evidence-timed-talk to organize the actual materials in /input/case.json and task.md for the specified audience/time, preserve the supplied template and starting-deck edit scope, and deliver the original output_contract under /app/output. Read all actual sources and inspect every exported slide.

The Skill uses the invoking Agent for reasoning and installed local tools for file operations; it has no separate API or credentials. Check `environment/resources.yaml` first. Required for bundled tools: Python 3.9+, lxml 4.9–6.x. In a permitted environment with no installed equivalent: `python -m pip install 'lxml>=4.9,<7'`. Optional: PyMuPDF for PDF text/crops and jsonschema for a supplied JSON Schema. Avoid redundant installs under the runtime budget.

Rendering needs LibreOffice (`soffice`) and Poppler (`pdftoppm`, preferably `pdftotext`), plus fonts suitable for the actual template. Use the provided renderer first; on a separately managed Debian/Ubuntu environment these are `libreoffice-impress poppler-utils fonts-liberation2` and, where appropriate, `fonts-noto-cjk`. Do not assume installing fonts resolves a requirement to use a particular font. Local validation used Python 3.12, lxml 6.2.1, LibreOffice 24.2.7.2 and Poppler 24.02.0; these are tested versions, not a claim about the official environment.

## Workflow and output

Read case and full sources → brief and evidence ledger → audience-specific selection and seconds → actual template editing → native notes and Q&A → actual PDF/PNG export → source/visual/mechanical review → original result contract. [Method](references/method.md), [command/schema reference](references/interface.md), [delivery/failures](references/delivery.md).

Outputs are an editable PPTX, real rendered previews, per-slide evidence, presenter notes, Q&A, provenance/change records and original-contract result JSON. Sources and official inputs are never embedded as prepared answers in this package. The [runnable example](examples/README.md) is fictional and labeled; it demonstrates the full interface outside official cases.

## Scope and limits

Useful for lab meetings, defenses, reviews and adapting existing academic presentations. Not a paper-writing, experimental-design, scientific-image-generation or all-purpose presentation service. The bundled OOXML helper preserves actual package parts and supports ordinary text, images, native tables, layouts and notes; it does not create native charts, edit SmartArt/animations, or migrate arbitrary templates. Use installed native tools for those tasks and retain the audit trail. Never replace required editable artifacts with screenshots.

Checks detect some mechanical errors, not scientific entailment or visual quality. Timing is allocated/estimated unless rehearsed. Official quality/efficiency gains require the platform's fair base-Agent comparison; no benchmark score is claimed here. [Research provenance](references/sources.md).

Version 1.1 adds inherited-placeholder/table geometry inspection, content-overlap review candidates, source-raster sampling/crop provenance, and a figure-reading plan for audience-specific explanation. These changes address observed inspection gaps; they are not a substitute for looking at every final slide. An intentionally overlapping label can be recorded with a reason after actual review.

Version 1.2 adds literal text patches that preserve other run formatting, explicit grouped-text selection, unchanged native-note preservation, sparse native-table cell emphasis, PDF page/excerpt checks and required-font substitution detection. Its [final review](references/final-review.md) checks metric-specific claims, training-versus-result figures, source precision and audience adaptation against actual exported pages. The PDF checker can confirm a literal location, not scientific support; scanned/unextractable pages still need a documented visual check. Narrow patches do not cross fields, equations, breaks or paragraphs; ambiguous matches require an explicit occurrence.

Maintenance: update rules only from observed failures, keep source links and helper interfaces aligned, rerun the synthetic example and regression checks after changes, and preserve the original case contract. All code and illustrative materials in this directory are original and available under the MIT license. Third-party papers/software retain their own licenses; no third-party binary template is redistributed.

Reproduce deterministic helper checks with `python tests/check_tools.py --out /tmp/evidence-talk-checks --render`. These tests exercise ordinary creation, scoped editing, real export and several error paths. They do not compare independent base/Skill Agents or predict official scores.

Run `python tests/check_layout.py --out /tmp/evidence-talk-layout-checks` for the inherited geometry, native table-frame, overlap, PNG checksum and stale crop-provenance regressions. Use a fresh output directory when repeating these failure-path tests.

Run `python tests/check_preservation.py --out /tmp/evidence-talk-preservation-checks --render` for narrow-edit, mixed-format, grouped-text, note, PDF-evidence and required-font checks. These are deterministic helper checks, not independent base/Skill-Agent trials. Actual local paper and public-slide comparisons informed the rules; they are not bundled as official answers or claimed as an official gain.
