# Provenance and method boundaries

Research checked 2026-12-11. Original implementation; no copied upstream code or bundled third-party templates. These inform method choices, not claims of official benchmark improvement.

- [Bourne 2007](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.0030077): audience-first selection, a coherent story and timing practice. Adaptation: explicit listener goal and time/selection ledger.
- [Naegle 2021](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1009554): one central idea, informative headings, matching graphics and immediate citation. Adaptation: fixed case page counts take priority over the article's minute-per-slide planning heuristic.
- [Assertion–Evidence](https://www.assertion-evidence.com/), [research descriptions](https://www.assertion-evidence.com/research-papers.html): message title with visual evidence. Adaptation: bind atomic scientific claims and spoken claims to exact source locations and evidence strength. Published comprehension studies do not establish this Skill's efficacy.
- [PPTAgent v1 paper](https://arxiv.org/html/2501.03936v1), [v0.2.0 documentation](https://raw.githubusercontent.com/icip-cas/PPTAgent/v0.2.0/DOC.md): inspect reference slides, plan, edit and review; evaluate content, design and coherence. Adaptation: lightweight local helpers instead of deploying the multi-service pipeline under a 900-second runtime. No reproduced PPTAgent scores.
- [Microsoft PresentationML](https://learn.microsoft.com/en-us/office/open-xml/presentation/structure-of-a-presentationml-document): preserve actual master/layout/theme relationships and native note parts.
- [LibreOffice filters](https://help.libreoffice.org/latest/en-US/text/shared/guide/convertfilters.html): actual editable-file to PDF export followed by page images. Successful conversion alone does not prove scientific or visual quality.

Expected added value: a reviewable connection from audience choice and timing to individual evidence and editable artifacts. It is an integration of established ideas, not a claim to invent assertion–evidence, slide planning or PowerPoint editing. Official base-Agent/Skill-Agent comparisons remain the platform's responsibility.
# Version 1.1 additions

- [Placeholder inheritance architecture](https://python-pptx.readthedocs.io/en/latest/user/placeholders-understanding.html): slide placeholders inherit by layout `idx`; layout placeholders inherit by master type. Used to improve measured geometry inspection, not to replace template geometry. The installed independent reader is used only in local validation, not required by this package.
- [Kehs research handout](https://writing.engr.psu.edu/slide_handouts/michelle_kehs.pdf), physical pages 6, 7, 10, 13, 14, and [Kirsch handout](https://writing.engr.psu.edu/slide_handouts/kathryn_kirsch.pdf), pages 3, 4, 7: actual method, result, navigation and conclusion designs were viewed in local qualitative comparisons. They motivate concrete figure-reading paths and evidence-bearing conclusions. Their scientific content and binary slides are not redistributed in this Skill.
