# Cover Letter Template

> **Mandatory Evidence-Calibration & Parity Rules (`evidence-calibrated-writing` + `academic-humanizer-gate`)**:
> - Tone must be accurate, rigorous, and restrained — **never** a promotional sales pitch. Do NOT use banned hype/over-claim terms (`novel`, `groundbreaking`, `paradigm-shifting`, `dramatic`, `striking`, `proves`, `eliminates`, `conclusively`, `superior accuracy`, `thrilled/delighted to submit`, `seamlessly`, `pivotal role`) or em-dashes (`—`).
> - **Title & Numeric Parity**: The quoted manuscript title must match `\title{...}` in `manuscript/main.tex` verbatim. Every decimal, interval, `n`, `m`, and test qualifier must match `extracted/data_ledger.md` and `00_abstract.tex` / `03_results.tex` / `05_conclusion.tex`.
> - **Headline Parity (`P3`)**: Retain the manuscript's key conditional/null results, sensitivity bounds, and `reproducibility dispersion` (vs unvalidated `accuracy`/`uncertainty`) caveats with the same restraint as the Abstract and Conclusion. Honor every `LOCKED` rule in `reviews/locked_decisions.md`.
> - Before uploading, pass `numeric_consistency.py`, `submission_qa.py`, `manuscript-typesetting-qa` (if exported to `.docx`/`.pdf`), and isolated `red-team-reviewer` cross-check (`reviews/submission_review.md`).

[Date]

Dear Editor-in-Chief,  
*[Journal Name]*

We submit our manuscript entitled **"[Manuscript Title]"** for consideration as a *[Article Type, e.g., Original Research Article / Full Length Article]* in *[Journal Name]*.

**[Paragraph 1 — Problem, Prior Benchmark & Studied Scope]**  
Frame the engineering or clinical motivation neutrally (prefer `"extending [prior benchmark]"` over disparaging prior work). State the exact studied cohort/regime (`n`, `m`, operating conditions, and whether ground-truth validation data are present).

**[Paragraph 2 — Method, Quantitative Findings & Conditional/Sensitivity Boundaries]**  
Summarize the methodology and 2–3 quantitative takeaways strictly matching `extracted/data_ledger.md`, `00_abstract.tex`, and `03_results.tex` (include exact units, uncertainty or `dispersion` intervals, test name, multiplicity family, and bootstrap resolution floor if applicable). State the main conditional/null results, sensitivity-check survival subset, and key limitation with equal weight.

**[Paragraph 3 — Journal Scope Fit]**  
Explain factually why the topic, methodology, and studied regime align with the aims and readership of *[Journal Name]* (avoid exaggerated impact statements).

**[Confirmations]**
- This manuscript is original, has not been published previously, and is not currently under consideration for publication elsewhere.
- All authors have read and approved the final manuscript and agree to its submission to *[Journal Name]*.
- *(If hybrid journal)* If accepted, we intend to publish under the **traditional subscription (non-open-access, $0 APC)** route.
- Conflicts of interest: `% TODO_USER: confirm none or disclose`.
- Generative AI disclosure: see the Declaration of Generative AI in `declarations.md` (aligned with `logs/writing_log.md` and the journal policy).

Thank you for your time and consideration.

Sincerely,

**[Corresponding Author Name]**  
*[Title / Affiliation]*  
*[Address]*  
Email: `% TODO_USER` | ORCID: `% TODO_USER`
