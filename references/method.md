# Audience, selection, evidence and time

## One brief, several legitimate talks

| Situation | Listener needs | Selection and order | Likely pressure |
|---|---|---|---|
| Lab/group meeting | Understand mechanism, implementation, progress and next experiment | Minimum shared background; decisive design choices; controls, failed attempts and current result; next action | Why this control? What failed? What should we do next? |
| Defense | Assess original contribution and ability to defend its boundary | Research gap; attributed prior work; specific contribution; method needed to understand evidence; comparisons; limitations | What is yours? What is novel? What supports causality/generalization? |
| Review/decision | Assess claim strength, relevance and risk | Bounded conclusion and decision context early; strongest comparison; key methods/assumptions; limits and unresolved risk | Is the comparison fair? Is the effect meaningful? What would change the decision? |
| Broad audience | Understand significance and the minimum technical model | Concrete problem; define only needed terms; method intuition; interpretable result; scope | Why should I care? What does this measurement mean? |

These are routing aids, not mandatory page templates. The actual task may mix audiences. Write what is known about this audience, not stereotypes. Preserve scientific content while changing explanation, order and detail. Do not turn a cautious source into a stronger conclusion for a review panel.

## Selection ledger

For each candidate unit record `topic`, `decision` (main/notes/qa/omit), `audience_reason`, `evidence_ids`, `destination` and, if omitted, the reason. Mandatory topics and evidence that limit the main claim cannot be omitted to make a smoother story. Rank discretionary content by relevance to the audience goal, evidence strength, prerequisite burden, uniqueness and cost in spoken seconds. Avoid invented numerical quality scores. Remove redundant detail before shrinking font size or speaking faster.

For each planned slide ask: What should the audience understand here? What visible evidence supports it? What prior concept is needed? Why does the next slide follow? Test the title sequence without the bodies. Use a descriptive question where the source genuinely leaves a question open; do not force a positive assertion.

## Evidence is a relation, not a reference list

Evidence entry: stable ID; exact source file and SHA256; PDF physical page (1-based) and printed label if different, section/paragraph or table/figure/panel; short quote or exact data; population, comparator, metric/unit, denominator and uncertainty when pertinent. A CSV locator can be row/column plus headers; a source deck locator includes slide and shape. Hashing establishes version identity, not truth.

Claims: exact slide wording or substantive speaking point, evidence IDs, strength and transformations. Keep numeric facts as structured objects (`value`, `unit`, `population`, `comparison`, `locator`). Percent and percentage-point change differ; compute only when operands and denominators exist and record the calculation. Never silently round a p-value across a threshold, mix test/validation sets, or drop a confidence interval needed to interpret the result. Reconcile the page, title, notes, Q&A and displayed table.

- **Direct**: source explicitly reports the observation under the stated conditions. It does not automatically establish causation or novelty.
- **Inference**: reasoned interpretation; state inference, premises and limits visibly/verbally as appropriate.
- **Hypothesis**: untested proposal or mechanism; label it.
- **Missing**: source cannot establish the requested fact. The supported claim is the absence/uncertainty, not a made-up number.

Background scientific statements also need sources. Administrative titles, transitions and an explicit proposed agenda may use `kind: framing`; this is not an exemption for scientific claims. Evidence used only in Q&A still needs a locator. A figure must support the actual assertion, not merely concern the same topic. Preserve negative findings and discordant evidence when they affect the conclusion.

## Time and note design

Resolve whether a stated duration covers the talk alone or talk plus Q&A. Follow explicit allocation; otherwise record a noncritical assumption, not a hidden deduction. Allocate individual slide seconds with content difficulty in mind: an opening generally needs less time than a new mechanism or multi-axis result. Reserve transition/figure-reading pauses within those seconds. A fixed count is a constraint, not a license to fill every page with equal amounts of text.

For main pages, sum allocated seconds and confirm it fits the usable talk time. Backup pages do not enter the main timing sum but do enter total count where required. Record both. Provide a shorter fallback route (what to skip and what caveat/conclusion must remain) when useful. Do not shorten by skipping the validity boundary.

Native notes should cue an opening line, explanation of the plot/diagram, what the comparison does and does not show, then the transition. Add sources in a separate notes paragraph. Avoid reading out a paragraph already on screen. A script estimate may use roughly 130 English words/minute or 240 Chinese characters/minute plus pauses, explicitly as adjustable assumptions. Actual timing requires rehearsal; do not label an estimate as measured. If the notes cannot fit their allocation, simplify content rather than deleting evidence.

## Questions with defensible answers

Prepare relevant questions covering mechanism, sample/data, comparator/control and limitations. Use the listener's actual likely objections. Store `question`, concise answer, slide/backup destination, evidence IDs, uncertainty and `cannot_answer_from_source`. Keep the wording consistent with the main deck. An answer may correctly say that the supplied material does not test a mechanism or external population. If appendix slides violate the fixed page count, use the Q&A sidecar and point to an existing slide.
