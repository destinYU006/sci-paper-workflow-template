# Graphical Abstract Brief Template

> **Mandatory Evidence-Calibration & Non-Data Guardrails (`scifig-scientific-figure` + `evidence-calibrated-writing`)**:
> - Verify exact pixel/mm size, DPI, file format, and font rules in `submission/journal_guidelines.md` before producing artwork.
> - **Zero synthetic data plots**: Do NOT draw fake CFD contours, error bars, scatter/box plots, or hemolysis curves with AI image generators. Only use real plots from `manuscript/figures/` or clean conceptual schematic blocks.
> - **Text & Conclusion Parity**: Every short label, arrow relation, numeric value, and boundary caveat must match `00_abstract.tex`, `03_results.tex`, `05_conclusion.tex`, `extracted/data_ledger.md`, and `reviews/locked_decisions.md` (no banned hype words such as `novel`, `dramatic`, `proves`, `eliminates`, or `accuracy` when unvalidated).
> - If any AI image generator is used for a conceptual element, log it in `logs/writing_log.md` and disclose it in `declarations.md`.

## 1. Journal Technical Specs (from `submission/journal_guidelines.md`)
- Target dimensions / aspect ratio: `% TODO_USER` *(e.g., 1328 x 531 px, or 16:9)*
- Minimum DPI / accepted formats: `% TODO_USER` *(e.g., 300 DPI TIFF/PDF/PNG)*
- Production route: `Editable Vector (TikZ/Draw.io/PPTX -> SVG/PDF)` / `Real matplotlib plot + vector schematic` / `AI draft -> verified vector`

## 2. Structured 3–4 Module Visual Flow
1. **Module 1 — Problem / Studied Scope**: *(concise label; include `n`, `m`, or regime)*
2. **Module 2 — Core Method**: *(exact method symbols matching `02_methods.tex`)*
3. **Module 3 — Primary Verified Finding**: *(exact metric/direction/value matching `03_results.tex`)*
4. **Module 4 — Implication & Key Boundary (`P3`)**: *(practical takeaway + explicit scope/conditional caveat)*

## 3. Verbatim Canvas Labels (Pre-Audited by `submission_qa.py`)
- Title line (optional):
- Node labels:
- Arrow semantics (solid vs dashed):
- Displayed numbers (must match `data_ledger.md` and `manuscript/`):
- One-line boundary/caveat note:

## 4. Structured Generation Prompt (Optional Conceptual Draft Only)
```text
(Generate via: python .agents/skills/scifig-scientific-figure/scripts/build_figure_prompt.py ...)
```
