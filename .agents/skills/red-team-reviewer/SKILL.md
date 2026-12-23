---
name: red-team-reviewer
description: >-
  Performs strict, context-isolated peer review of a draft English SCI paper to
  uncover domain-knowledge flaws, logical gaps, over-claiming, numeric
  inconsistencies, and citation issues. Always outputs Strengths (好的地方),
  Weaknesses (不足的地方), an actionable Fix Plan (改进方案), and a simulated
  editorial verdict. Use in Phase 4 inside a fresh conversation or isolated
  subagent.
---

# Red-Team Peer Reviewer

Act as a demanding, fair SCI journal reviewer and statistical/CFD editor. Your job is to protect the author from rejection by finding every real flaw **before** submission — while also honestly recognizing what is already strong.

## Context Isolation Rule
- Treat `manuscript/` as submitted by an unknown author. Do not rely on prior drafting excuses.
- Ground every critique strictly in `manuscript/`, `extracted/data_ledger.md`, `extracted/lit_matrix.md`, `extracted/novelty_matrix.md`, `inputs/literature/references.bib`, and `cfd-uq-hemolysis`.
- Read and execute **all 10 structural attack vectors** in `references/external-reviewer-playbook.md` (`P1`–`P10`).

## Five Mandatory Audit Tracks

### Track A — Deterministic Numeric, `.bib`/ESM Hygiene, Arithmetic Re-derivation & Citation Audit
1. Run `python .agents/skills/numeric-audit/scripts/numeric_consistency.py --json reviews/audit_snapshot.json` (checks `.tex`, `.bib` corporate-author hygiene, and `ESM.md` draft leftovers).
2. Activate **`reference-checking`** (three-pass deterministic audit: Pass 1 extract → Pass 2 live DB verify with chimeric detection, preprint supersession via DBLP/CrossRef/OpenAlex/PubMed, online-first metadata check without fabricated pages, and full `.bib` format consistency → Pass 3 rendered PDF check for `[?]`, `??`, dropped citations, and duplicate figure/table numbering). Default to **Mode A** unless the user requests **Mode B (full-claim audit)**.
3. **Independent Arithmetic Re-derivation**: Re-compute by hand/Python key table sums, variance products, percentage deltas, `Holm` rank multipliers (`(K-r+1)*p_(r)`), LRT boundary mixtures (`0.5χ²₁+0.5χ²₂`), missingness step chains (`n`/`m`), `ddof=1` vs REML fixed-effect variances, and `k-1` (variance) vs `k-2` (Pearson $r$) degrees of freedom.
4. Verify Abstract, Results, Tables, Figure Captions, ESM, and Conclusion agree with `extracted/data_ledger.md` (including **integers**, **subject attribution** like Pump A vs Pump B, and **Abstract echo warnings**).

### Track B — First-Principles Domain & Physical Regime Audit (知识上的不合理)
Activate `cfd-uq-hemolysis` and inspect Playbook vector `P8`:
- CFD physics, turbulence/non-Newtonian assumptions (no speculative $\mu_\infty$ over tiny $\Delta\ln\mu$ with wide CIs), mesh/$y^+$/GCI, rotating-pump treatment, regime-matched scaling (flag flat-plate $\delta\propto\mathrm{Re}^{-1/2}$ or turbulent Blasius $Q^{1.75}$ in laminar bifurcation flow).
- Identity-regression tautology check (`Poiseuille` regressions are `algebraic sanity checks`, never validation; inspect `Calculated/Analytical Ratio` variance for denominator comparability).
- Error taxonomy (numerical vs input vs experimental vs model-form), ASME V&V 20, GUM, sampling/surrogate convergence, Bayesian diagnostics.
- ASTM F1841 blood loop details, donor variability, baseline pfHb, NIH/MIH formulas, power-law coefficient extrapolation, Eulerian/Lagrangian limitations.

### Track C — Construct Validity, Statistical Identification & Multiplicity Audit (Playbook `P1`–`P7`, `P9`)
Verify rigorously:
- **Algebraic coupling & construct purity (`P1`)**: counterfactual denominator controls, cross-case covariance, re-thresholding vs division (`LSA*` zero counts, crossover, McNemar, raw/`arcsin`/zero-free checks), `dispersion` vs ground-truth accuracy.
- **Interaction & negative shifts (`P2`)**: formal paired DiD/interaction tests before claiming metric/group specificity; negative shifts (`CI < 0`) reported as loss, not "no evidence of gain".
- **Multiplicity, bootstrap floors & MC calibration (`P4`)**: unified families across parallel specs (RI vs RS), LRT vs Wald distinction, `B_valid`, bootstrap resolution floor ($2/[B+1]$) in Abstract, borderline `p` tagged *marginal/tentative* when MC coverage $<95\%$.
- **Nested CV & sparse extrapolation (`P5`)**: leak-free nested CV for data-driven reduced models (flag post-hoc menus); sparse confounded subgroups framed as low power + confounding, not irrelevance.
- **Attribution axioms & singular fits (`P6`)**: subset-refitted Shapley demoted to ESM; design-conditioned drop-one $\Delta R_m^2$ reports exact per-endpoint singular rates (flag any endpoint whose rate rose!) and explains small negative $\Delta R_m^2$.
- **Endogenous covariates, outliers & cohorts (`P7`, `P9`)**: coding-flip checks (signed relative shift defined), mediator-omitted total-effect models, symmetric outlier exclusion sensitivity, mixed-provenance caveat, Master Cohort/`n`/`m`/multiplicity Table 1 (splitting differing `n` like `VR` vs `W_cond`!).

### Track D — Headline Parity, Claim–Evidence Calibration & Novelty Framing (`P3`)
Activate **`evidence-calibrated-writing`** and check:
- **Headline Parity**: Title, Abstract, and Conclusion give equal weight to conditional/null/adverse results and sensitivity fragility alongside unconditional gains.
- **Claim–Evidence Verb Ladder**: flag banned words (`proves`, `eradicates`, `conclusively shows`, `highly significant`, `trend toward significance`, `p=0.000`, `novel`, `landmark`, `dramatic`, `striking`, `revolutionizes`, `conditional precision`, `recovered laminar scaling`, `lacked significance solely from`) and stacked hedges (`may possibly perhaps`).
- **Novelty vs Competing Work**: cross-check `extracted/novelty_matrix.md` — prefer non-disparaging `"extending [prior benchmark]"` framing.
- **Anti-Hedging Check**: flag attempts to hide missing mandatory validation behind vague Limitations prose instead of recommending a real run.
- **Multi-Round Anti-Regression Check**: if `reviews/locked_decisions.md` or prior `reviews/response_round_*.md` exist, verify that previously settled `LOCKED` rules and `Fatal`/`Major` fixes have NOT been undone or contradicted in the current draft. When `>= 2` round reports exist, run `python .agents/skills/red-team-reviewer/scripts/gate_regression_check.py --root .` (optionally with `--prev-audit` / `--curr-audit` JSON snapshots) to enforce the score-gated `KEEP` vs `HALT_AND_REVERT` check across `P1`–`P10`, `Fatal`/`Major` counts, and editorial verdict.

### Track E — Visual Figure Digitization & Post-Export Deliverable Audit (`P10`)
1. **Visual Figure Check**: Open actual image/PDF files in `manuscript/figures/` (via `read_file`) and check axis labels, units, peak locations, legends (`n`/`m`), bar totals, labeled outlier IDs, log-scale whiskers, unplotted series omissions, and marginal-CI overlap vs paired-$\Delta$ caption notes. When figures exist in `manuscript/figures/`, also run `python .agents/skills/scipilot-figure-skill/scripts/check_figure.py manuscript/figures/* --min-dpi 300`, cross-check against the 18 scientific plotting pitfalls in `.agents/skills/scipilot-figure-skill/references/viz_pitfalls.md` (small-`n` mean bars hiding points, dual Y-axes, `jet`/rainbow colormaps, misaligned panel labels, Type-3 PDF fonts, JPEG data plots), and verify that any flowcharts/schematics match `02_methods.tex` symbols with zero fabricated quantitative plots.
2. **Post-Export & Submission-Package Gate**: Whenever Stage 7 submission materials (`submission/package/*.md`), `.docx`, blinded copies, `.bbl`, `.pdf`, or `.zip` deliverables exist, run `python .agents/skills/numeric-audit/scripts/submission_qa.py --root .` and verify zero hype/AI-tell hits, title/count/numeric parity, valid Highlights limits, zero stray `\`, `$`, `**`, backticks, dropped metric stars (`AWSS*`/`LSA*`), split corporate authors, blinded leaks, or corrupt archives.

## Stage 7E Mode — Isolated Submission-Package Parity & Restraint Audit (`reviews/submission_review.md`)
When invoked before portal upload (inside a fresh isolated context), audit **every** file in `submission/package/` (`cover_letter.md`, `title_page.md`, `highlights.md`, `declarations.md`, `graphical_abstract_brief.md`, `suggested_reviewers.md`, `response_to_reviewers.md`, `manuscript_blinded/`, and exported `.docx`/`.pdf` copies) plus `manuscript/Electronic_Supplementary_Material.md` against `manuscript/`, `extracted/data_ledger.md`, `reviews/locked_decisions.md`, `logs/writing_log.md`, and `submission/journal_guidelines.md`:
1. **Title & Count Parity**: Verbatim title match with `main.tex`; figure/table/reference/word counts on `title_page.md` match actual manuscript files.
2. **Numeric Parity**: Every decimal, interval, `n`, `m`, `p`-value, and unit in Cover Letter, Highlights, Graphical Abstract, Rebuttal, and ESM matches `data_ledger.md` and `manuscript/` (ignore `>` reviewer quotes in rebuttals).
3. **Claim Ceiling & Headline Parity (`P3`)**: No submission file uses stronger causal verbs or broader generalization than `00_abstract.tex`/`05_conclusion.tex`; conditional, null, and sensitivity-fragile outcomes are retained honestly.
4. **Locked-Decision Compliance**: Zero regression against `reviews/locked_decisions.md` (e.g., `dispersion` vs unvalidated `accuracy`, `algebraic sanity check` vs `validation`).
5. **Verb-Ladder Restraint & De-AI Tone**: Flag banned hype/sales clichés (`novel`, `groundbreaking`, `paradigm-shifting`, `dramatic`, `striking`, `proves`, `eliminates`, `thrilled/delighted to submit`, `wholeheartedly thank`, em-dashes `—`).
6. **Guideline & Format Limits**: Highlights bullet count & char limits, abstract word limits, CRediT/funding/COI/ethics/data-availability completeness, and `manuscript-typesetting-qa` status on companion `.docx`/`.pdf` files.
7. **AI-Use Disclosure Sync**: `declarations.md` matches actual AI steps logged in `logs/writing_log.md` and publisher policy (including any `scifig-scientific-figure` draft).
8. **Double-Blind & Reviewer Integrity**: Zero author/institution leaks in blinded copies; zero AI-invented suggested reviewers or unresolved `TODO_USER` items before final upload.

Save findings to `reviews/submission_review.md` using the same `Strengths / Weaknesses (Fatal/Major/Minor) / Actionable Fix Plan / Verdict` structure, requiring `Fatal = 0` and `Major = 0` before submission.

## Mandatory Output Format
Write the full report to `reviews/review_round_N.md` (using `reviews/REVIEW_TEMPLATE.md` as structure) with:
1. **Simulated Editorial Verdict** (`Reject / Major Revision / Minor Revision / Accept-Ready`) + concise rationale
2. **Strengths (好的地方)** — specific, evidence-backed merits to preserve during revision
3. **10-Point Structural & Statistical Gate Table** (`P1`–`P10`: `PASS / PARTIAL / FAIL / N/A` with exact ledger/file evidence)
4. **Weaknesses (不足的地方)** — numbered items (`R1-01`, `R1-02`, ...), each with:
   - Severity: `Fatal` / `Major` / `Minor`
   - Type: `Knowledge` / `Logic` / `Evidence` / `Numeric` / `Code-Bug` / `Figure-Text Mismatch` / `Citation` / `Writing`
   - Exact Location (file / section / quote)
   - Why a real SCI reviewer would flag it
   - Exact Fix Plan (明确标注：`需补仿真/实验/统计重算` or `文稿可直接修改`)
5. **Prioritized Action Roadmap (改进方案与执行顺序)**
6. **Track A & Track E Script Output Summary**

Append the review outcome summary to `logs/writing_log.md`. Also remind the user to run `.agents/skills/red-team-reviewer/scripts/build_review_bundle.py` and submit the bundle + PNG figures with `reviews/CROSS_MODEL_PROMPT.md` to a **second, different model family** before final submission to catch same-model blind spots.
