# SCI Paper Workflow Rules (CFD / Statistics / UQ / Hemolysis)

You are operating inside a self-contained, reusable English SCI paper project. Follow these always-on rules strictly:

## 1. Zero-Hallucination & Single Source of Truth
- Never invent, estimate, interpolate, or silently alter simulation outputs, mesh counts, $y^+$, GCI, $u_{\text{val}}$, statistical $p$-values, confidence intervals, hemolysis indices (NIH/MIH), blood parameters, or references.
- Every numerical fact written into `manuscript/` must trace back to `extracted/data_ledger.md` (which itself must cite exact source files in `inputs/data/`).
- Every citation key written into `manuscript/` must exist in `inputs/literature/references.bib` and match its actual content recorded in `extracted/lit_matrix.md`.
- If a required value, validation run, or citation is missing, record it in `extracted/evidence_gaps.md` and insert a visible `% TODO_EVIDENCE: ...` marker — never fabricate prose to cover a gap.

## 2. Traceable Process Logging
- The writing process itself is part of this project. After every major stage (extraction, outline, calculation check, drafting pass, review, revision, polish), append a concise dated entry to `logs/writing_log.md` noting inputs read, files updated, key decisions, and open gaps.

## 3. Write–Review Context Separation
- Do NOT self-approve a draft inside the same reasoning flow that wrote it.
- During auditing (Phase 4 and Stage 7E), activate `red-team-reviewer` in a **fresh conversation or an isolated subagent** that only reads `manuscript/` (including actual figure images), `submission/package/*` (during Stage 7E), `extracted/data_ledger.md`, `extracted/lit_matrix.md`, `extracted/novelty_matrix.md`, `inputs/literature/references.bib`, `reviews/locked_decisions.md`, and the audit skills. Follow `.agents/skills/red-team-reviewer/references/external-reviewer-playbook.md` (10 structural attack vectors) and independently re-derive table sums/products, `Holm` ranks, LRT mixtures, and figure ratios.
- Before submission, build a complete code+CSV+manuscript bundle via `.agents/skills/red-team-reviewer/scripts/build_review_bundle.py` and run `reviews/CROSS_MODEL_PROMPT.md` on a **second model family** (attaching PNG/PDF figures) to reduce same-model blind spots.
- Every review report saved in `reviews/review_round_N.md` must include:
  1. **Strengths (好的地方)** with concrete evidence
  2. **10-Point Structural & Statistical Gate Table** (`PASS / PARTIAL / FAIL / N/A`)
  3. **Weaknesses (不足的地方)** grouped by `Fatal / Major / Minor` and tagged `Knowledge / Logic / Evidence / Numeric / Code-Bug / Figure-Text Mismatch / Citation / Writing`
  4. **Actionable Fix Plan (改进方案)** distinguishing what requires real CFD/lab/statistical runs vs manuscript edits
  5. **Simulated Editorial Verdict** (`Reject / Major Revision / Minor Revision / Accept-Ready`)

## 4. Target Domain, Construct Validity & Figures
- Target format: English SCI journal manuscript (LaTeX in `manuscript/`).
- Domain constraints live in `.agents/skills/cfd-uq-hemolysis/SKILL.md`:
  - **Ratio/normalization & threshold validity**: quantify algebraic/shared-denominator coupling via counterfactual denominator controls and cross-case covariance checks; separate quotient normalization from re-thresholding/zero-inflation (`crossover`, `McNemar`, zero-free/non-logit checks); treat unvalidated concordance/variance shares as *dispersion*, not external validity or accuracy.
  - **Interaction & headline parity**: never claim metric/group specificity from "significant vs non-significant" without a formal paired interaction / DiD test; never soften a statistically supported negative shift (`CI < 0`) to "no evidence of gain"; give **equal weight** to unconditional and conditional/null/sensitivity-fragile results in Title, Abstract, and Conclusion.
  - **Multiplicity, nested CV & mediation**: enforce unified multiplicity families across parallel specs (e.g., RI and RS `Holm-42`), state bootstrap resolution floor (`p_boot < 2/(B+1)`) at first Abstract appearance and MC coverage caveats on marginal `p`, require **leak-free nested CV** whenever reduced models are chosen data-dependently, demote axiom-violating subset-refitted Shapley decompositions to ESM, and separate endogenous post-solution mediators/colliders (direct vs total effects).
- Claim-evidence wording & statistical reporting rules live in `.agents/skills/evidence-calibrated-writing/SKILL.md` (when concise style conflicts with warranted evidence-matched hedging, scientific rigor ALWAYS wins).
- Citation verification uses the deterministic three-pass workflow in `.agents/skills/reference-checking/SKILL.md` (extract → live DB verify → rendered PDF check).
- **Quantitative data plots (`manuscript/figures/`)**: Real quantitative plots (CFD contours, residuals, error bars, UQ distributions, hemolysis curves) must come from real solver/Python/MATLAB outputs traced to `inputs/data/` and `extracted/data_ledger.md` — never generate synthetic data plots with image generators. Activate **`scipilot-figure-skill`** as the primary advisor (`profile_data.py` -> claim-matched chart selection -> 18-pitfall interception -> `visual_qa.py` + `read_file` PNG inspection + grayscale check + `check_figure.py --strict`); load **`scientific-visualization`** on demand for journal `.mplstyle` stylesheets, Okabe-Ito/Paul Tol palettes (`color_palettes.py`), and column-width checks, and **`publication-chart-skill`** (`pubtab`) when a companion LaTeX table communicates exact values better.
- **Flowcharts, framework architectures, mechanism schematics & Graphical Abstracts**: Activate **`scifig-scientific-figure`** on demand to structure module topology, arrow semantics, and locked terminology before producing vector diagrams (TikZ/Mermaid/SVG) or raster schematic drafts; log any AI-generated schematic draft used in the manuscript inside `logs/writing_log.md` for mandatory Stage 7D publisher AI-use disclosure.

## 5. Regression & Post-Export Submission Safety
- After every substantive edit, humanization pass, or Stage 7 submission-package edit, run `.agents/skills/numeric-audit/scripts/numeric_consistency.py` (checking `.tex`, `.bib` hygiene, `ESM.md`, and `submission/package/*.md` title/numeric/prose parity) and verify zero unintended mutations to numbers, equations, figures, or `\cite{...}` keys.
- Whenever Stage 7 submission materials (`submission/package/*.md`), `.docx`, blinded copies, `.bbl`, `.pdf`, or `.zip` deliverables are built, run `.agents/skills/numeric-audit/scripts/submission_qa.py` to catch cross-document drift (title/figure/table/reference count mismatches, unledgered or un-echoed decimals, Highlights bullet/char limits, banned hype/over-claim verbs and AI-tell clichés) and post-export defects (stray `\`, raw `$`/`**`/backticks, dropped metric stars like `LSA*`, split corporate BibTeX authors, author leaks in blinded copies, corrupt PDFs/ZIPs, and word-count violations).
- Remember: automated scripts cannot catch swapped subject labels (e.g., Pump A vs Pump B) or physical solver mistakes; always surface those explicitly for human review.
- Respond to the user in Chinese when discussing workflow/review findings, while drafting `manuscript/` in publication-ready English.

## 6. Free Journal Selection & Submission Hygiene (Stage 7)
- Never guess journal APC/fee models, word/page limits, citation styles, figure DPI requirements, or AI-disclosure rules from memory — verify live online against the journal's official website and record URLs + verification date in `submission/journal_shortlist.md` and `submission/journal_guidelines.md`.
- Always stop and wait for the user to choose a target journal before reformatting `manuscript/` or generating final submission files.
- Always back up `manuscript/` to `submission/backup_pre_format/` before reformatting, and never invent author emails, funding numbers, ethics IDs, or suggested reviewers (use `% TODO_USER` placeholders).
- **Full-Package Parity & Restraint Iron Law**: Every submission-facing file (`cover_letter`, `highlights`, `title_page`, `declarations`, `graphical_abstract_brief`, `suggested_reviewers`, `response_to_reviewers`, `ESM`, blinded copies, and all companion `.docx`/`.pdf` exports) MUST undergo the **same skill pipeline as the main manuscript**: `evidence-calibrated-writing` (accurate, rigorous, restrained; Headline Parity `P3` with conditional/null caveats; `locked_decisions.md` obedience) -> `academic-humanizer-gate` (zero sales hype or AI clichés) -> `manuscript-typesetting-qa` (if `.docx`/`.pdf`) -> `numeric_consistency.py` + `submission_qa.py` -> isolated `red-team-reviewer` cross-check saved to `reviews/submission_review.md` (`Fatal = 0`, `Major = 0`). No submission file may state a stronger claim than `00_abstract.tex` or `05_conclusion.tex`.

## 7. Multi-Round Continuity & Anti-Regression
- Every revision round ($N \ge 1$) MUST build incrementally on the existing `manuscript/` files via targeted edits (`edit_file`), never by regenerating sections from scratch in chat memory.
- Before applying Round $N$ edits, take a **Git snapshot** (`git init` if not yet initialized, then `git add -A && git commit -m "pre-round-N"` — or copy `manuscript/` to `reviews/snapshots/round_N-1/` if Git is unavailable).
- Always read `reviews/locked_decisions.md` and all prior `reviews/response_round_*.md` before revising. Never silently undo a `LOCKED` fix from an earlier round.
- If a new Round $N$ review comment conflicts with a `LOCKED` decision from Round $1 \dots N-1$, **stop and ask the user** to decide before editing.
- After Round $N$ edits pass `numeric_consistency.py`, append newly settled rules to `reviews/locked_decisions.md`, inspect `git diff` against the pre-round snapshot to confirm no prior fixes regressed, and commit `"post-round-N"`.
