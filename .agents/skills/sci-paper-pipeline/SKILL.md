---
name: sci-paper-pipeline
description: >-
  Orchestrates the end-to-end reusable English SCI paper workflow: extracting
  facts from user-provided data and literature, building the claim-evidence
  outline, verifying statistics/UQ calculations, drafting logged LaTeX sections,
  running an independent red-team audit (strengths, weaknesses, fix plan),
  revising in a loop, finalizing with humanization and numeric checks, and
  preparing a free-journal shortlist, verified author guidelines, reformatted
  manuscript, and full submission package. Use when the user starts a new paper
  or asks to run/continue any stage of the paper workflow.
---

# SCI Paper End-to-End Pipeline

Follow these stages in order. Do not skip gates. Log every stage in `logs/writing_log.md`.

## Stage 0 — Check Inputs
1. Verify `inputs/idea.md`, `inputs/data/`, and `inputs/literature/` (including `references.bib`).
2. List any missing raw files or unclear target-journal constraints before proceeding.

## Stage 0.5 — Unconstrained Raw Notes Triage (Optional, `source-extractor`)
1. If messy notes, solver stdout logs, email scraps, or raw bullet dumps were dropped into `inputs/raw_notes/`, treat them as **read-only** raw inputs.
2. Triage structured scope into `inputs/idea.md`, source-cited metrics into `extracted/data_ledger.md`, unknowns into `extracted/evidence_gaps.md`, and draft search queries into `extracted/outline_plan.json` (keeping `"status": "template"` until Stage 2).

## Stage 1 — Source Extraction (`source-extractor`)
1. Activate `source-extractor` to inspect all user files under `inputs/data/` and `inputs/literature/`.
2. Populate/update:
   - `extracted/data_ledger.md` (exact values + units + source file pointers)
   - `extracted/lit_matrix.md` (author/year/key, method, key finding, limitation, relevance)
   - `extracted/evidence_gaps.md` (missing data, validation runs, citations)
3. Log completion in `logs/writing_log.md`.

## Stage 1.5 — Live Novelty & Missing-Competitor Check
1. If web search is available, run targeted searches for the closest competing papers from the last 3 years (e.g., CFD + UQ + hemolysis / catheter blood pump). Optionally run `python .agents/skills/reference-checking/scripts/verify_bib_api.py --from-outline extracted/outline_plan.json --out-md extracted/candidate_refs.md --out-bib extracted/candidate_refs.bib` to perform rate-limited OpenAlex/Semantic Scholar discovery without mutating `inputs/literature/references.bib`.
2. Populate `extracted/novelty_matrix.md` comparing overlap, clear differentiation, and risk level.
3. Flag any must-cite competing paper missing from `inputs/literature/references.bib` inside `extracted/evidence_gaps.md` so the user can review and add it before drafting. Do NOT cite papers that were not verified and added to `references.bib`.

## Stage 2 — Claim-Evidence Outline & Stats/UQ Pre-Check
1. Convert `inputs/idea.md` + `extracted/` into:
   - Clear Research Question, Hypothesis, and Novelty Gap
   - Claim-Evidence matrix binding every major claim to a ledger ID, figure/table, or citation key
   - IMRaD outline (`Abstract`, `Introduction`, `Methods & V&V/UQ`, `Results`, `Discussion`, `Conclusion`, explicit `Limitations`)
2. Activate `cfd-uq-hemolysis` to verify whether equations, units, statistical tests, UQ propagation, and hemolysis metrics (e.g., ASTM F1841 NIH/MIH) are sound. Run Python scripts in `scripts/` to recompute derived statistics/UQ metrics whenever raw data is available — never rely on mental math.
3. **Pre-Drafting Methodological Stress-Test** (before writing prose!): verify (a) counterfactual denominator/threshold controls & cross-case covariance if using ratio or re-thresholded metrics, (b) formal paired interaction/DiD tests for any comparative claim, (c) unified multiplicity families across parallel specs (e.g., RI & RS) + Master Cohort/`n`/`m`/multiplicity Table (`Table 1`), (d) leak-free nested CV if comparing reduced models, (e) design-conditioned drop-one attribution instead of axiom-violating subset-refitted Shapley, and (f) direct vs total effects for endogenous post-solution mediators/colliders.
4. **Figure & Table Artifact Planning**: Inside the Claim-Evidence matrix, plan every visual artifact before drafting prose:
   - For quantitative claims, run **`scipilot-figure-skill`** (`profile_data.py` + `chart_selection.md`) to select the right chart family vs a companion table (`publication-chart-skill`), actively intercepting plotting pitfalls (e.g., `n<10` mean bars, dual Y-axes, `jet`/rainbow maps) and locking uncertainty basis (`SD`/`SEM`/`95% CI`), `n`/`m`, and axis scales.
   - For method pipelines, V&V frameworks, or mechanism schematics, structure module topology and arrow semantics on demand via **`scifig-scientific-figure`** (zero synthetic data curves).
5. **Machine-Readable Outline Contract**: Populate `extracted/outline_plan.json` and switch `"status"` from `"template"` to `"active"`, binding each section to its `required_ledger_ids`, `required_citations`, `planned_figures`, `planned_tables`, and `visual_artifacts` so `numeric_consistency.py --strict-outline` can audit plan coverage programmatically.
6. Update `extracted/data_ledger.md` with verified computed metrics and log decisions in `logs/writing_log.md`.

## Stage 3 — Logged Section Drafting (Evidence-First Order)
1. Draft `manuscript/sections/` in this order so narrative never outruns evidence (apply **`evidence-calibrated-writing`** — evidence-strength accuracy always overrides aggressive brevity):
   1. `02_methods.tex` (CFD setup, V&V, UQ framework, hemolysis model/test protocol)
   2. `03_results.tex` (factual reporting with uncertainty bounds; no over-claiming)
   3. `04_discussion.tex` (interpretation, physical mechanism, benchmark comparison, explicit limitations)
   4. `01_introduction.tex` (gap → contribution strictly matching Results)
   5. `00_abstract.tex` and `05_conclusion.tex` (strictly consistent with Results)
2. Keep every number bound to `extracted/data_ledger.md` and every `\cite{...}` key present in `inputs/literature/references.bib`.
3. Insert `% TODO_EVIDENCE: ...` wherever evidence is missing instead of guessing.
4. For every figure saved to `manuscript/figures/`, complete the closed-loop visual & file QA gate via **`scipilot-figure-skill`** (`visual_qa.py` layout/glyph audit + `read_file` multimodal PNG inspection + grayscale check + `check_figure.py --strict` for `>= 300 DPI`, vector/Type-42 fonts, zero JPEG data plots; optionally paired with **`scientific-visualization`** `.mplstyle`/palettes), and remove temporary `_preview.png` / `_grayscale.png` drafts afterward. For conceptual schematics/flowcharts (`scifig-scientific-figure`), complete the max-3-round 6-dimension VLM Visual Critic Loop (`references/visual_critic_rubric.md`, Route A fallback after 2 label/symbol failures) and log any AI-generated draft inside `logs/writing_log.md`.
5. Record drafting choices, word counts, and open markers in `logs/writing_log.md`.

## Stage 4 — Independent Red-Team Audit (`red-team-reviewer`)
1. Enforce **write–review separation**:
   - Preferably launch a **fresh isolated reviewer subagent** (or instruct the user to open a new chat) with **no drafting memory**.
   - Provide only: `manuscript/` (including actual figures in `manuscript/figures/`), `extracted/data_ledger.md`, `extracted/lit_matrix.md`, `extracted/novelty_matrix.md`, `inputs/literature/references.bib`, and the audit skills (`red-team-reviewer`, `cfd-uq-hemolysis`, `reference-checking`, `evidence-calibrated-writing`, `numeric-audit`).
   - Also remind the user they can run `reviews/CROSS_MODEL_PROMPT.md` on a **different model family** to break same-model blind spots.
2. Save the structured report to `reviews/review_round_N.md` containing:
   - Strengths (好的地方)
   - Weaknesses (不足的地方: Fatal / Major / Minor × Knowledge / Logic / Evidence / Numeric / Citation / Writing)
   - Actionable Fix Plan (改进方案: back-to-experiment vs manuscript edit)
   - Simulated Verdict
3. Log audit completion in `logs/writing_log.md`.

## Stage 5 — Triage, Revise & Anti-Regression Loop
1. **Snapshot before editing**: Ensure a clean Git commit exists (`git add -A && git commit -m "pre-round-N"`, initializing Git if needed; if Git is unavailable, copy `manuscript/` to `reviews/snapshots/round_N-1/`).
2. **Load prior constraints**: Read `reviews/locked_decisions.md` and all existing `reviews/response_round_*.md` from Rounds $1 \dots N-1$.
3. **Triage & conflict gate**: Split findings in `reviews/review_round_N.md`:
   - **Needs Real Data / CFD / Lab Run**: stop and report to the user; do NOT fabricate prose fixes.
   - **Conflicts with a `LOCKED` decision** from an earlier round: **stop and present the conflict** (`Round X vs Round Y`) to the user before editing.
   - **Knowledge / Logic / Clarity Edit**: apply targeted edits (`edit_file`) to `manuscript/sections/` directly, preserving all prior `LOCKED` fixes.
4. **Record & lock**: Document every item and exact file/line changed in `reviews/response_round_N.md`, and append newly settled scientific/structural/terminology rules to `reviews/locked_decisions.md`.
5. **Anti-regression check, halt-and-revert gate & snapshot**: Run `python .agents/skills/numeric-audit/scripts/numeric_consistency.py` (add `--strict-outline` to check `outline_plan.json` coverage), inspect `git diff` against the pre-round snapshot to confirm zero unintended regressions of earlier fixes, and commit `"post-round-N"`.
6. Re-run Stage 4 (fresh reviewer) and then run `python .agents/skills/red-team-reviewer/scripts/gate_regression_check.py --root .` (`KEEP` vs `HALT_AND_REVERT` across `P1`–`P10`, `Fatal`/`Major`, and verdict). If `HALT_AND_REVERT` triggers (exit `2`), revert the regressing hunk(s) before proceeding. Repeat until `Fatal = 0` and `Major = 0` (typically 2–3 rounds max).

## Stage 6 — Humanization & Final Regression Gate (`academic-humanizer-gate` + `numeric-audit`)
1. Activate `academic-humanizer-gate` to remove AI-tell phrasing and calibrate verb strength to evidence while leaving numbers, equations, and citation keys untouched.
2. Run `python .agents/skills/numeric-audit/scripts/numeric_consistency.py --strict-outline`.
3. Review `git diff` (if Git is initialized) and verify LaTeX compilation (if `tectonic`/`pdflatex`/`latexmk` is installed).
4. Append final summary and AI-disclosure reminder (for target SCI journal guidelines) to `logs/writing_log.md`.

## Stage 6.5 — Full-Bundle Cross-Model Review (Recommended Before Submission)
1. Run `python .agents/skills/red-team-reviewer/scripts/build_review_bundle.py --root .` to package the complete manuscript, ESM, ledger, `references.bib`, tidy/summary CSVs, Python scripts, and prior review logs into a single Markdown review bundle.
2. Submit the bundle + key PNG/PDF figures together with `reviews/CROSS_MODEL_PROMPT.md` to a **different model family** to break same-model blind spots. Triage any new structural findings back through Stage 5.

## Stage 7 — Free Journal Selection, Guideline Verification & Submission Package (`journal-submission-pack`)
1. Activate `journal-submission-pack`:
   - **7A**: Search online and recommend 5–8 suitable **free (no-APC: subscription / hybrid non-OA / diamond OA)** SCI/SCIE journals matched to the manuscript; save to `submission/journal_shortlist.md` (explicitly noting any hidden page/color charges). **HARD STOP and wait for the user to choose one.**
   - **7B**: Once chosen, verify that journal's **official** Author Guidelines, LaTeX/Word template, and AI-use policy online (mark unclear items `UNVERIFIED — confirm on portal`); record in `submission/journal_guidelines.md`.
   - **7C**: Back up `manuscript/` to `submission/backup_pre_format/`, then reformat `manuscript/` strictly to the journal spec (plus blinded copy if double-blind; `.docx` via `pandoc` if Word is required).
   - **7D**: Prepare ALL submission materials in `submission/package/` (`cover_letter.md`, `title_page.md`, `highlights.md`, `declarations.md`, `suggested_reviewers.md` placeholders only, `graphical_abstract_brief.md` via **`scifig-scientific-figure`** if needed, `response_to_reviewers.md` when revising, `SUBMISSION_CHECKLIST.md`) and process **every** file with the **same skills as the main manuscript**: **`evidence-calibrated-writing`** + **`cfd-uq-hemolysis`** (strict claim ceiling, `P3` parity, `locked_decisions.md`) → **`academic-humanizer-gate`** (restrained scholarly prose, zero hype/AI clichés) → **`manuscript-typesetting-qa`** (for any companion `.docx`/`.pdf` uploads).
   - **7E**: Run `python .agents/skills/numeric-audit/scripts/numeric_consistency.py --root .` AND `python .agents/skills/numeric-audit/scripts/submission_qa.py --root .` (pass `--forbid-terms` if double-blind, `--highlights-max-chars N`, and `--strict-user-todos` right before final upload), run `check_figure.py --strict` + `manuscript-typesetting-qa` across **all** `.docx`/`.pdf` deliverables, then run an **isolated `red-team-reviewer` submission-package audit** comparing `submission/package/*` against `manuscript/` and `data_ledger.md` (`reviews/submission_review.md`: require `Fatal = 0`, `Major = 0`). Log completion in `logs/writing_log.md`.
