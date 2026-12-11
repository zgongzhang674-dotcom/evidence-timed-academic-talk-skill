# Minimal runnable example — fictional, not an official case

Input: [source.md](source.md), with explicitly invented 6/12 and 8/12 illustrative counts, no causal inference. The script constructs an original native master/layout template at runtime, a four-page internal plan, and editable slides with notes/evidence/Q&A. No binary or official answer is bundled.

```bash
python /skills/weekly-skill/examples/demo.py --out /app/work/example-lab --audience lab --render
python /skills/weekly-skill/scripts/audit.py --plan /app/work/example-lab/plan.json --deck /app/work/example-lab/output/talk.pptx --base /app/work/example-lab/template.pptx --render /app/work/example-lab/output/previews/render.json --out /app/work/example-lab/output/audit.json
```

Use your actual skill installation path outside the platform. Omit `--render` only to test build functionality without LibreOffice/Poppler; that does not satisfy a real case's preview requirement. Run `--audience review` in a separate directory to demonstrate a shorter, result-first talk from the same source. These are example plans authored to demonstrate the interface, not independent Agent trials or evidence of benchmark gain.

Illustrative output structure: `plan.json`, `template.pptx`, copied fictional `source.md`, `output/talk.pptx`, `evidence_map.json`, `speaker_notes.md`, `qa.json`, `qa.md`, `build_record.json`, and, with rendering, real PDF/PNG previews plus `render.json`. `audit.json` reports checks and remaining limitations. Expect four editable slides with native notes and a source-bound native table. The runtime-specific `result.json` is not synthesized here, because the original case's contract must govern that file.

To use real inputs, replace the illustrative plan with a plan grounded in the actual materials, inspect the actual supplied template and substitute its paths and IDs. Do not use the fictional counts, synthetic template, source locators or ready-made narrative in official cases. View every exported page and audit source facts before calling a real case complete.
