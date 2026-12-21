---
name: sci-paper-pipeline
description: >-
  Orchestrates the end-to-end reusable English SCI paper workflow: extracting
  facts from user-provided data and literature, building the claim-evidence
  outline, verifying statistics/UQ calculations, drafting logged LaTeX sections,
  running an independent red-team audit (strengths, weaknesses, fix plan),
  revising in a loop, and finalizing with humanization and numeric checks.
  Use when the user starts a new paper or asks to run/continue any stage of the
  paper workflow.
---

# SCI Paper End-to-End Pipeline

Follow these stages in order. Do not skip gates. Log every stage in `logs/writing_log.md`.

## Stage 0 — Check Inputs
1. Verify `inputs/idea.md`, `inputs/data/`, and `inputs/literature/` (including `references.bib`).
2. List any missing raw files or unclear target-journal constraints before proceeding.

## Stage 1 — Source Extraction (`source-extractor`)
1. Activate `source-extractor` to inspect all user files under `inputs/data/` and `inputs/literature/`.
2. Populate/update:
   - `extracted/data_ledger.md` (exact values + units + source file pointers)
   - `extracted/lit_matrix.md` (author/year/key, method, key finding, limitation, relevance)
   - `extracted/evidence_gaps.md` (missing data, validation runs, citations)
3. Log completion in `logs/writing_log.md`.

## Stage 1.5 — Live Novelty & Missing-Competitor Check
1. If web search is available, run targeted searches for the closest competing papers from the last 3 years (e.g., CFD + UQ + hemolysis / catheter blood pump).
2. Populate `extracted/novelty_matrix.md` comparing overlap, clear differentiation, and risk level.
3. Flag any must-cite competing paper missing from `inputs/literature/references.bib` inside `extracted/evidence_gaps.md` so the user can add it before drafting. Do NOT cite papers that were not verified and added to `references.bib`.

## Stage 2 — Claim-Evidence Outline & Stats/UQ Pre-Check
1. Convert `inputs/idea.md` + `extracted/` into:
   - Clear Research Question, Hypothesis, and Novelty Gap
   - Claim-Evidence matrix binding every major claim to a ledger ID, figure/table, or citation key
   - IMRaD outline (`Abstract`, `Introduction`, `Methods & V&V/UQ`, `Results`, `Discussion`, `Conclusion`, explicit `Limitations`)
2. Activate `cfd-uq-hemolysis` to verify whether equations, units, statistical tests, UQ propagation, and hemolysis metrics (e.g., ASTM F1841 NIH/MIH) are sound. Run Python scripts in `scripts/` to recompute derived statistics/UQ metrics whenever raw data is available — never rely on mental math.
3. Update `extracted/data_ledger.md` with verified computed metrics and log decisions in `logs/writing_log.md`.

## Stage 3 — Logged Section Drafting (Evidence-First Order)
1. Draft `manuscript/sections/` in this order so narrative never outruns evidence:
   1. `02_methods.tex` (CFD setup, V&V, UQ framework, hemolysis model/test protocol)
   2. `03_results.tex` (factual reporting with uncertainty bounds; no over-claiming)
   3. `04_discussion.tex` (interpretation, physical mechanism, benchmark comparison, explicit limitations)
   4. `01_introduction.tex` (gap → contribution strictly matching Results)
   5. `00_abstract.tex` and `05_conclusion.tex` (strictly consistent with Results)
2. Keep every number bound to `extracted/data_ledger.md` and every `\cite{...}` key present in `inputs/literature/references.bib`.
3. Insert `% TODO_EVIDENCE: ...` wherever evidence is missing instead of guessing.
4. Record drafting choices, word counts, and open markers in `logs/writing_log.md`.

## Stage 4 — Independent Red-Team Audit (`red-team-reviewer`)
1. Enforce **write–review separation**:
   - Preferably launch a **fresh isolated reviewer subagent** (or instruct the user to open a new chat) with **no drafting memory**.
   - Provide only: `manuscript/` (including actual figures in `manuscript/figures/`), `extracted/data_ledger.md`, `extracted/lit_matrix.md`, `extracted/novelty_matrix.md`, `inputs/literature/references.bib`, and the audit skills (`red-team-reviewer`, `cfd-uq-hemolysis`, `numeric-audit`).
   - Also remind the user they can run `reviews/CROSS_MODEL_PROMPT.md` on a **different model family** to break same-model blind spots.
2. Save the structured report to `reviews/review_round_N.md` containing:
   - Strengths (好的地方)
   - Weaknesses (不足的地方: Fatal / Major / Minor × Knowledge / Logic / Evidence / Numeric / Citation / Writing)
   - Actionable Fix Plan (改进方案: back-to-experiment vs manuscript edit)
   - Simulated Verdict
3. Log audit completion in `logs/writing_log.md`.

## Stage 5 — Triage, Revise & Re-Verify Loop
1. Split findings in `reviews/review_round_N.md`:
   - **Needs Real Data / CFD / Lab Run**: stop and report to the user; do NOT fabricate prose fixes.
   - **Knowledge / Logic / Clarity Edit**: revise `manuscript/sections/` directly.
2. Document every item and exact file/line changed in `reviews/response_round_N.md`.
3. Re-run Stage 4 (fresh reviewer) until `Fatal = 0` and `Major = 0` (typically 2–3 rounds max).

## Stage 6 — Humanization & Final Regression Gate (`academic-humanizer-gate` + `numeric-audit`)
1. Activate `academic-humanizer-gate` to remove AI-tell phrasing and calibrate verb strength to evidence while leaving numbers, equations, and citation keys untouched.
2. Run `python .agents/skills/numeric-audit/scripts/numeric_consistency.py`.
3. Review `git diff` (if Git is initialized) and verify LaTeX compilation (if `tectonic`/`pdflatex`/`latexmk` is installed).
4. Append final summary and AI-disclosure reminder (for target SCI journal guidelines) to `logs/writing_log.md`.
5. Note on target-journal formats: `manuscript/main.tex` is a generic `article` scaffold — swap in the target journal's official `.cls/.bst` template (Elsevier/ASME/Springer/Wiley) before submission, or export `.docx` via `pandoc` if the journal requires Word.
