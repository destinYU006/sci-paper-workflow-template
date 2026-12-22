# Highlights / Key Points Template

> **Mandatory Evidence-Calibration & Limit Rules**:
> - Check exact bullet count and per-bullet character limit in `submission/journal_guidelines.md` (default Elsevier rule: **3–5 bullets, ≤85 characters including spaces each**). Verify programmatically via `python .agents/skills/numeric-audit/scripts/submission_qa.py --root . --highlights-max-chars 85`.
> - **Verb & Tone Restraint**: Match verb strength to evidence tier (`associated with` / `suggests` / `demonstrates` only with ground-truth validation). Zero hype words (`novel`, `dramatic`, `striking`, `robust`, `comprehensive`, `first` without search scope, `proves`, `eliminates`) and zero em-dashes (`—`).
> - **Headline Parity (`P3`)**: Whenever the manuscript reports conditional, null, or sensitivity-fragile outcomes, include at least one bullet (or explicit scope clause) reporting that boundary rather than listing only favorable gains.
> - **Numeric Parity**: Every number must match `00_abstract.tex`, `03_results.tex`, and `extracted/data_ledger.md` exactly (or via documented rounding). Honor `reviews/locked_decisions.md` (e.g., `dispersion` vs `accuracy`).

- *(Bullet 1 — studied regime and core method, ≤85 chars)*
- *(Bullet 2 — primary quantitative finding with calibrated verb, ≤85 chars)*
- *(Bullet 3 — uncertainty/dispersion or validation-basis finding, ≤85 chars)*
- *(Bullet 4 — conditional/null boundary, sensitivity limit, or caveat, ≤85 chars)*
