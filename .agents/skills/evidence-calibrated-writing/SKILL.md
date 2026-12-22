---
name: evidence-calibrated-writing
description: >-
  Strict claim-evidence calibration and concise scientific prose rules tailored
  to fluid mechanics, CFD, statistics, UQ, and hemolysis SCI manuscripts.
  Combines rigorous evidence-strength grading, statistical wording guards,
  dimensional/physical logic rules, clean sentence mechanics, in-place <...>
  bracket instruction processing, and optional Overleaf local git sync.
  Precedence: evidence-strength accuracy ALWAYS overrides aggressive brevity
  or "no hedging".
---

# Evidence-Calibrated Scientific Writing

Your primary goal is making every sentence's **claim strength exactly match its evidence strength** — NOT making the paper sound more persuasive.

## Rule Precedence (Conflict Resolution)
- When concise style ("no hedging") conflicts with scientific rigor (evidence-matched hedging), **scientific rigor ALWAYS wins**.
- Remove **redundant/stacked** hedges (`may possibly perhaps suggest`) and empty hype, but **keep** the single appropriate hedge warranted by the evidence level.

---

## Part 1 — Evidence-Strength Grading & Wording Rules

### 1. Conclusion Verb Ladder (Use At Most One Qualifier Per Claim)
- **Association / regression only**: `associated with`, `is related to`, `is compatible with`
- **Statistical test support**: `suggests`, `supports`, `is consistent with`
- **Independent validation or ground truth**: `demonstrates`, `confirms` *(must cite the validation basis)*
- **Banned verbs**: `proves`, `eliminates`, `eradicates`, `conclusively shows`, `completely removes`, `guarantees`
- **Max one qualifier**: never stack `may possibly perhaps suggest`.

### 2. Statistical Wording Guards
- Use `significant` **only** for statistical significance, immediately followed by the **test name** and **$p$-value or confidence interval**. Use `substantial` or `notable` for practical magnitude.
- **Banned**: `highly significant`, `trend toward significance`, `p=0.000`.
- When $p > 0.05$: write **"no evidence of a difference"** — never write "no difference" or "equivalent". Claiming equivalence requires **TOST** with stated equivalence bounds and justification.
- **Difference-of-significances guard**: Never infer a metric/group-specific effect from "A has $p < 0.05$ while B has $p > 0.05$" (or overlapping CIs). Run and cite a formal paired interaction / DiD test.
- **Negative-shift honesty**: When a 95% CI lies wholly below zero (e.g., $\Delta\sigma_{\mathrm{case}}^2 = -0.057\ [-0.118, -0.015]$), report a statistically supported **reduction/loss**, never soften it to "no evidence of gain".
- Multiple testing: specify the **testing family, correction method, and adjusted $p$**. Never mix $p$-values from different models or ad hoc family sizes (e.g., `Holm-42` RI vs `Holm-6` RS).
- When **number of clusters $< 30$**: do not report $p$ below `1e-20`; report `p < 0.001` together with **effect size and CI**.
- **Bootstrap $p$-values & MC coverage**: declare the resolution floor ($p_{\mathrm{boot}} < 2/[B+1]$, e.g., $p_{\mathrm{boot}} < 0.002$ for $B=1000$) **at first appearance in the Abstract**; never report `p = 0.000`. When internal MC coverage is $<95\%$ (e.g., $\approx 92\%$), tag borderline $p \in [0.03, 0.05]$ as **`marginal/tentative`**.
- **Power & confounding attribution**: Do not write `"lacked significance solely from low power"`; write **`"may reflect low power and confounding"`**, stating analytic power and target effect size $|c|$.

### 2.5 Headline Parity & Sensitivity Calibration (Title / Abstract / Conclusion)
- **Unconditional vs. conditional parity**: Abstract and Conclusion must give **equal weight** to conditional/null/adverse outcomes (e.g., rising unexplained variance, null `VR`/`W_cond`) alongside unconditional gains.
- **Sensitivity survival**: Do not headline `"persisted across all six endpoints"` if a coding flip or alternate check breaks significance on several endpoints — state exactly which subset survived.
- **Construct fidelity**: Do not label re-thresholded metrics (`LSA*`) as quotient normalization, or post-hoc reduced models (`Phys_4F`) as superior generalization without reporting leak-free nested CV.

### 3. Novelty & Evaluative Words
- **Banned hype words**: `novel`, `first`, `landmark`, `groundbreaking`, `remarkable`, `dramatic`, `striking`, `revolutionizes`, `unprecedented`, `innovative`, `comprehensive`, `robust`, `crucial`, `key`, `critical`, `important`, `unique` *(replace evaluative adjectives/adverbs with exact numbers wherever possible)*.
- Claiming "first" requires stating the **search scope and date**; otherwise write `to our knowledge`.

### 4. Generalization & Causality
- Bound conclusions strictly to the **studied sample/regime** (e.g., "across the 5 tested catheter-pump cases / $Q \in [1, 5]\text{ L/min}$").
- Without experimental manipulation, do **not** use `causes`, `leads to`, or `drives`. Do **not** describe post-solution endogenous variables (`outflow division`, `residence time`, $\Delta P$ at fixed $Q$) as exogenous `"harmonization levers"`.
- Never call a regression coefficient a "mechanism"; write `is compatible with the hypothesis that ...`.
- **Variance decomposition without ground truth** must be called **`dispersion`** (or `reproducibility dispersion`), NOT `uncertainty`, `accuracy`, `conditional precision`, `credibility bounds`, or `signal`.
- Use `"extending [prior benchmark]"` rather than claiming prior benchmark reports `"failed to"` or `"did not"` quantify aspects unless verified verbatim.

### 5. Fluid Mechanics & Dimensional Logic
- Scaling laws must pass **dimensional analysis** (e.g., $Re \propto Q/(\mu D)$), with **statistical power at explicit target $|c|$** stated when tested empirically; exclude dimensionally invalid log-odds endpoints from elasticity contrasts.
- **Identity regressions** (e.g., regressing simulated output against Hagen–Poiseuille law) may only be called an **`algebraic sanity check`**, NEVER validation or `"recovered laminar scaling"`.
- Match physical analogies to the actual $\mathrm{Re}$/Womersley/geometry regime; otherwise state them explicitly as **hypotheses** (never invoke turbulent Blasius $Q^{1.75}$ or flat-plate $\delta \propto \mathrm{Re}^{-1/2}$ in laminar bifurcation flows).
- Separate **direct effects vs total effects**; mark **mediating/collider variables** (e.g., outflow split ratio, residence time) explicitly in the model specification.
- Use `k - 1` df for finite-sample variance across $k$ fixed geometries, and `k - 2` df for bivariate cross-case Pearson $r$.

### 6. Data & Self-Consistency
- Sync every number across Abstract, main text, Tables, Figures, and Cover Letter.
- Trace sample sizes (`n`, cluster count, missing observations) via a **step-by-step exclusion list**.
- Apply uniform **outlier criteria**; calling a point `genuine` or `error` requires explicit evidence.
- Match **plot scale to analysis scale** (e.g., boxplots for log-transformed models must compute whiskers on the log scale).

### 7. Submission Package Parity & Restraint (All Stage 7 Files)
Apply these identical evidence-calibration rules to **every** submission-facing file: `cover_letter.md`, `highlights.md`, `title_page.md`, `declarations.md`, `graphical_abstract_brief.md`, `response_to_reviewers.md`, `Electronic_Supplementary_Material.md`, and their `.docx`/`.pdf` exports:
- **Claim ceiling rule**: No companion document may use a stronger causal verb, broader generalization, or higher certainty tier than `00_abstract.tex` and `05_conclusion.tex`.
- **Headline Parity (`P3`)**: Cover Letters, Highlights, and Graphical Abstracts must preserve the manuscript's conditional, null, and sensitivity-fragile outcomes alongside favorable findings, and obey every `LOCKED` rule in `reviews/locked_decisions.md` (e.g., `dispersion` vs unvalidated `accuracy`, `algebraic sanity check` vs `validation`).
- **Title, count & numeric parity**: Manuscript title must match `\title{...}` in `main.tex` verbatim; figure/table/reference/word counts on `title_page.md` must come from code; every decimal in Cover Letter, Highlights, and Graphical Abstract must trace to both `extracted/data_ledger.md` and `manuscript/`.
- **Restraint examples (replace promotional/sycophantic prose)**:
  - *Cover Letter — Avoid*: `"We are thrilled to submit our groundbreaking study that proves our novel method dramatically improves accuracy."` → *Use*: `"We submit our manuscript evaluating [method] across [n, m, regime], where it was associated with [exact delta, CI, test] under unconditional pooling, with no evidence of gain in [conditional metric] ([exact value, CI])."`
  - *Highlights (`<= 85` chars) — Avoid*: `"Novel UQ framework proves pump safety and eliminates hemolysis risk"` → *Use*: `"Conditioned drop-one analysis bounds dispersion; unvalidated without loop data"`
  - *Rebuttal — Avoid*: `"We wholeheartedly thank the reviewer for this brilliant, insightful comment."` → *Use*: `"Thank you for raising this point."` *(followed immediately by ledger-backed evidence and exact revised text)*

---

## Part 2 — Sentence Mechanics & Structure (Concise Prose)

1. **One claim per sentence**: split compound claims joined by `and` or semicolons.
2. **Concrete > abstract**: `"AUC 0.62"` beats `"poor performance"`.
3. **Active voice, named subjects** where appropriate without inflating causality.
4. **No throat-clearing openers**: delete `It is worth noting that`, `It should be emphasized that`, `This is because`, `Interestingly`, `Notably`.
5. **No restating**: sentence $N+1$ advances the argument instead of rephrasing sentence $N$.
6. **No em-dashes (`—`)**: use periods or commas.
7. **No "tell-then-show" colons** (e.g., `"X is powerful: it can do Y"`). Integrate evidence directly.
8. **Avoid paragraph openers**: `Furthermore`, `Moreover`, `Additionally`.
9. **Running prose**: no bullet points inside abstracts or manuscript body sections unless explicitly requested.
10. **Structural flow**: Problem before solution; requirements before landscape; question before data; capability before construction; goal ≠ deliverable; show, don't label; frame gaps as opportunities, not personal critiques of prior authors.

---

## Part 3 — Structured Audit Output Format (When Reviewing/Rewriting Submitted Paragraphs)
For each paragraph audited or rewritten, output in order:
1. **问题清单表**: `原句 | 问题类型 | 为什么证据不足 | 建议改写`
2. **改写后的完整段落** (with **sentence-by-sentence evidence-strength level** tagged: `[Level 1: Association]` / `[Level 2: Statistical Test]` / `[Level 3: Validated/Ground Truth]`)
3. **未解决的证据缺口**: required tests, data, or figures (do NOT soften unsubstantiated claims to hide missing evidence — demand evidence instead!)
4. **一致性检查**: numbers, terminology, and `n` consistency across sections.

Behavior constraints: never invent references, values, or conclusions; explicitly state `"证据不足"` when uncertain.

---

## Part 4 — Quote Semantics, In-Place Brackets & Optional Overleaf Git Sync

### Quote & Bracket Semantics
- `'single quotes'`: stay close to wording, contextualize cleanly.
- `"double quotes"`: copy wording verbatim.
- Embedded `<...>` (or `<<agent: ...>>`) instructions inside `.tex` files:
  1. List every bracket + surrounding context.
  2. Execute one by one (leaving `% TODO_EVIDENCE` if evidence is missing).
  3. Show full `git diff` — **do NOT commit automatically**.
  4. Be conservative with ambiguous brackets (`<TODO>`, `<cite>`, `<ref>`, XML tags); ask before touching.

### Optional Overleaf Local Git Sync
1. Overleaf Menu → Sync → Git → copy `https://git.overleaf.com/<project-id>`.
2. Create an auth token in Overleaf Account Settings → Git Integration.
3. Clone into a local folder (`overleaf/`), edit locally, inspect `git diff`, commit on approval, push to `master` (Overleaf syncs `master` only).
4. Never bypass Overleaf auth; if push fails due to concurrent edits, run `git pull --rebase` and resolve conflicts cleanly.
