<div align="center">

<img src="assets/hero_banner.svg" width="100%" alt="SCI Paper Workflow Template Animated Banner">

<br/>

<p>
  <a href="README.md"><img src="https://img.shields.io/badge/语言-切换为中文-1E293B?style=for-the-badge" alt="Switch to Chinese"></a>
  <a href="README_en.md"><img src="https://img.shields.io/badge/Language-English_(Current)-0072B2?style=for-the-badge" alt="English"></a>
  <a href="https://github.com/destinYU006/sci-paper-workflow-template/releases/latest"><img src="https://img.shields.io/badge/Release-v1.9.0-009E73?style=for-the-badge" alt="Release v1.9.0"></a>
  <a href="THIRD_PARTY_SKILLS.md"><img src="https://img.shields.io/badge/Agent_Skills-49_(10_Core_+_39_OSS)-D55E00?style=for-the-badge" alt="49 Skills"></a>
</p>

**A Reusable, Auditable End-to-End SCI Paper Workflow Template (CFD · Statistics · UQ · Hemolysis)**  
*Source Extraction → Evidence-First Drafting → Isolated Red-Team Review → Anti-Regression Revision → Publication Figures → $0-APC Journal Selection & Full-Package Parity Gate*

[Core Iron Laws](#-core-engineering-iron-laws) · [Animated Pipeline](#-animated-closed-loop-workflow-stage-07e) · [Real Examples](#-concrete-examples-raw-ai-vs-this-template) · [Directory Layout](#-repository-architecture) · [Copy-Paste Prompts](#-step-by-step-prompts-for-antigravity) · [Figure & Flowchart Synergy](#-scientific-figure--flowchart-synergy-matrix) · [Lossless Upgrade](#-lossless-upgrade-for-existing-projects)

</div>

---

> 🌐 **Language / 语言切换**：[**中文**](README.md) · **English (Current)**

For every new paper, **copy this folder and rename it**, drop in your research idea, raw data, and literature, and run an auditable closed-loop workflow from **structured extraction → competitor check → statistical/UQ recomputation → logged drafting → isolated red-team review → anti-regression revision → de-AI finalization → cross-model blind-spot review → $0-APC journal recommendation → full submission-package parity & typesetting QA**.

> [!IMPORTANT]
> **Four Always-On Iron Laws (see [GEMINI.md](GEMINI.md))**:
> 1. **Zero-Hallucination & Single Source of Truth**: Never invent, interpolate, or silently alter numbers, $p$-values, confidence intervals, or citations. Every number in `manuscript/`, figures, and `submission/package/` must trace back to `extracted/data_ledger.md` and `inputs/literature/references.bib`.
> 2. **Write–Review Context Separation**: Stages 4 and 7E MUST run in a **fresh isolated subagent or new conversation** with zero drafting memory.
> 3. **Multi-Round Anti-Regression**: Take a Git snapshot before every revision round, read `reviews/locked_decisions.md`, and stop to ask the user if a new comment conflicts with a `LOCKED` rule.
> 4. **Full-Package Submission Parity**: Cover Letter, Highlights, Title Page, Declarations, Graphical Abstract, Rebuttal, and ESM undergo the **same** evidence-calibration, de-AI, deterministic script, typesetting, and isolated red-team gates as the main manuscript.

---

## 🔄 Animated Closed-Loop Workflow (Stage 0–7E)

<p align="center">
  <img src="assets/workflow_pipeline.gif" width="94%" alt="SCI Paper Closed-Loop Workflow Animation">
</p>

---

## 🎬 Concrete Examples: Raw AI vs. This Template

### Example 1: Why Unaudited AI Abstracts & Cover Letters Get Rejected

<p align="center">
  <img src="assets/before_after_demo.gif" width="94%" alt="Before and After AI Audit Demo Animation">
</p>

- ❌ **Typical LLM Failure**: Invents `"99.2% accuracy"`, uses hype verbs (`"novel / proves / eliminates"`), labels unvalidated `reproducibility dispersion` as `"accuracy"`, and omits the manuscript's conditional negative shift (`-0.057`) from the Cover Letter.
- ✅ **How This Template Catches It**:
  1. `numeric_consistency.py` immediately flags `99.2%` as missing from `data_ledger.md`;
  2. `evidence-calibrated-writing` + `reviews/locked_decisions.md` calibrate verbs to evidence strength and enforce **Headline Parity (`P3`)** so `-0.057` stays visible;
  3. `submission_qa.py` + isolated `red-team-reviewer` (`reviews/submission_review.md`) verify **100% parity** across Cover Letter, Highlights (`<= 85` chars), Title Page, and the main text.

---

### Example 2: Active Plot Interception — `n=5` Bar Chart Stopped Before Drawing

Suppose you hand the agent a hemolysis CSV with `n=5` samples per group and ask for a *"mean bar chart with error bars"*.

- ❌ **Typical AI**: Blindly plots 3 tall bars with error bars, hiding the true distribution and small `n` (an instant reviewer complaint: *"show individual data points"*).
- ✅ **This Template (`scipilot-figure-skill`)**:
  1. Runs `profile_data.py`, detecting `min_group_n = 5`;
  2. Triggers **Pitfall P1 Interception**: recommends a **boxplot / dot plot + stripplot showing all individual points** with an Okabe-Ito colorblind-safe palette;
  3. Runs `visual_qa.py` (glyph/clipping/tick-overlap check) → multimodal `read_file` PNG review → grayscale check → `check_figure.py --strict` (`>= 300 DPI` & Type-42 font embedding).

---

### Example 3: Catching Last-Minute Portal Mistakes in 5 Seconds

Before uploading to a journal portal, run the deterministic full-package gate:

```powershell
python .agents/skills/numeric-audit/scripts/submission_qa.py --root . --highlights-max-chars 85 --strict-user-todos
```

It automatically catches:
- `cover_letter.md` or `title_page.md` title drifting from `\title{...}` in `main.tex`;
- `Number of figures: 9` on `title_page.md` disagreeing with actual `\begin{figure}` count;
- `highlights.md` bullets exceeding 85 characters;
- Author/institution leaks (`--forbid-terms`) inside blinded copies;
- Dropped metric stars (`LSA*` → `LSA`) or split corporate BibTeX authors (`U.S. Food, Drug`) in `.docx` / `.bbl` exports.

---

## 📁 Repository Architecture

| Path | Responsibility | Key Artifacts |
| :--- | :--- | :--- |
| [GEMINI.md](GEMINI.md) | **Always-On Iron Laws** | Zero-hallucination, write–review separation, 10-point structural gate, full-package parity, anti-regression |
| `.agents/skills/` | **49 Auto-Discovered Skills** | 10 core workflow/audit skills + 39 curated open-source skills (loaded on demand) |
| `inputs/` | **User Raw Materials** | `raw_notes/` (unconstrained scraps/solver logs), `idea.md` (scope/target journal), `data/` (CSV/Excel/solver logs), `literature/` (PDFs & `references.bib`) |
| `extracted/` | **Auditable Fact Ledgers & Plan** | `data_ledger.md`, `lit_matrix.md`, `novelty_matrix.md`, `evidence_gaps.md`, `outline_plan.json` (machine-readable section/figure/citation contract) |
| [logs/writing_log.md](logs/writing_log.md) | **Process Audit Trail** | Dated log of every extraction, drafting pass, AI schematic use, review, and revision |
| `manuscript/` | **English SCI LaTeX Draft** | `main.tex`, `sections/` (`00_abstract`–`05_conclusion`), `figures/` |
| `reviews/` | **Review & Anti-Regression Vault** | `review_round_N.md`, `response_round_N.md`, `submission_review.md`, `locked_decisions.md`, [CROSS_MODEL_PROMPT.md](reviews/CROSS_MODEL_PROMPT.md) |
| `submission/` | **Stage 7 Journal & Package Prep** | `journal_shortlist.md`, `journal_guidelines.md`, [SUBMISSION_CHECKLIST.md](submission/SUBMISSION_CHECKLIST.md), 7 calibrated submission templates; runtime `backup_pre_format/` & `package/` |
| `scripts/` | **Paper & Upgrade Scripts** | Custom GCI/NIH/GUM/UQ/stats scripts + built-in [upgrade_template.py](scripts/upgrade_template.py) |
| `benchmark/` | **Template Regression Suite** | [run_benchmark.py](benchmark/run_benchmark.py) (5 isolated temp-dir checks verifying zero-hallucination catches, halt-and-revert gating, prompts, and lossless upgrades) |

<details>
<summary><b>Expand: 10 Core Built-In / Integrated Skills</b></summary>

| Skill | Role |
| :--- | :--- |
| `sci-paper-pipeline` | End-to-end orchestrator (Stage 0–7E) |
| `source-extractor` | Stage 0.5 `inputs/raw_notes/` triage + structured fact/gap extraction and `outline_plan.json` scaffolding |
| `cfd-uq-hemolysis` | Domain & statistical rigor (CFD, ASME V&V 20, GUM, UQ, ASTM F1841, ratio/DiD/multiplicity/nested CV) |
| `red-team-reviewer` | Isolated 5-track manuscript audit + Stage 7E submission-package audit (`external-reviewer-playbook.md` P1–P10, `gate_regression_check.py` `KEEP`/`HALT_AND_REVERT`, `build_review_bundle.py`) |
| `evidence-calibrated-writing` | Claim-evidence verb ladder, dimensional/physical checks, and restrained submission-package writing |
| `academic-humanizer-gate` | De-AI prose polishing across `manuscript/` and `submission/package/*.md` while locking numbers, formulas, stars, and citations |
| `numeric-audit` | Deterministic `numeric_consistency.py` (incl. `--strict-outline` plan-coverage check) & `submission_qa.py` gates |
| `manuscript-typesetting-qa` | Dual-track LaTeX (`.tex`/`.pdf`) & Word (`.docx` OMML + `WINWORD.EXE` COM PDF + page-by-page visual audit) |
| `reference-checking` | Three-pass deterministic citation verification + `verify_bib_api.py` (rate-limited CrossRef/OpenAlex/Semantic Scholar/DBLP verifier, `--offline` hygiene, non-mutating discovery) |
| `journal-submission-pack` | Stage 7 $0-APC SCI journal selection, live guideline verification, reformatting, and full-package QA |

</details>

---

## 🚀 Step-by-Step Prompts for Antigravity

### 0️⃣ Drop In Your Materials
Fill in [inputs/idea.md](inputs/idea.md), put raw CSV/Excel/solver logs in `inputs/data/`, and place PDFs + `references.bib` in `inputs/literature/`.

### 1️⃣ Extract + Plan + Draft (Stage 1–3)
> Please run Stage 1 through Stage 3 using `sci-paper-pipeline`: extract `extracted/` ledgers from `inputs/` (flagging gaps without inventing values), verify statistical/UQ equations, draft `manuscript/sections/` in evidence-first order, and log progress in `logs/writing_log.md`.

### 2️⃣ Isolated Red-Team Audit (Stage 4 · Write–Review Separation)
> Please launch a **fresh isolated reviewer subagent** (zero drafting context) using `red-team-reviewer` + `cfd-uq-hemolysis` + `numeric-audit` to audit `manuscript/`, identify domain-knowledge and logical flaws, list Strengths, Weaknesses (`Fatal`/`Major`/`Minor`), and an Actionable Fix Plan in `reviews/review_round_1.md`.

*(Or open a **brand-new chat** with the same prompt for even stricter isolation.)*

### 3️⃣ Revise with Anti-Regression Lock (Stage 5)
> Revise `manuscript/` based on `reviews/review_round_1.md`: take a Git snapshot first, read `reviews/locked_decisions.md` and prior `response_round_*.md` (ask me if any conflict arises), stop to list items requiring real CFD/lab/stats re-runs, apply the rest, update `reviews/response_round_1.md` and `locked_decisions.md`, inspect `git diff`, and commit.

*(Re-run Step 2 until `Fatal = 0` and `Major = 0`.)*

### 4️⃣ De-AI Polish & Regression Gate (Stage 6)
> Run `academic-humanizer-gate` on `manuscript/` to remove AI tells and calibrate verb strength, then run `numeric_consistency.py` and inspect `git diff` to confirm zero unintended changes to numbers, equations, figures, or `\cite{...}` keys.

### 5️⃣ Cross-Model Full-Bundle Review (Stage 6.5 · Recommended)
Build a single-file Markdown review bundle and submit it with [reviews/CROSS_MODEL_PROMPT.md](reviews/CROSS_MODEL_PROMPT.md) and your PNG/PDF figures to a **second model family** to break same-model blind spots:
```powershell
python .agents/skills/red-team-reviewer/scripts/build_review_bundle.py --root .
```

### 6️⃣ Free SCI Journal Selection → Full-Package Parity & Submission (Stage 7)
- **Step 7A (Shortlist & Hard Stop)**:
  > Run `journal-submission-pack` Stage 7A: search online and recommend 5–8 suitable **free ($0 APC: subscription / hybrid non-OA / diamond OA)** SCI journals in `submission/journal_shortlist.md`, noting any hidden page/color charges, and **wait for me to choose**.
- **Step 7B–7E (Verify Guidelines, Reformat & Audit Full Submission Package)**:
  > I select ***[Journal Name]***. Run `journal-submission-pack` Stage 7B–7E: verify official Author Guidelines & AI-use policy online (`submission/journal_guidelines.md`), back up `manuscript/` to `submission/backup_pre_format/`, reformat `manuscript/`, prepare `submission/package/` (Cover Letter, Title Page, Highlights, Declarations, Graphical Abstract Brief, Suggested Reviewers, Response to Reviewers if revising, and `SUBMISSION_CHECKLIST.md`). Process **every submission file with the same skills as the main text**: `evidence-calibrated-writing` (`P3` parity, title/count/numeric alignment, restrained tone) → `academic-humanizer-gate` → `manuscript-typesetting-qa` → `numeric_consistency.py` + `submission_qa.py` → launch a **fresh isolated `red-team-reviewer` subagent** for `reviews/submission_review.md` (`Fatal = 0`, `Major = 0`).

---

## 🎨 Scientific Figure & Flowchart Synergy Matrix

| Use Case | Primary Skill | On-Demand Partner | Workflow & Hard Guardrails |
| :--- | :--- | :--- | :--- |
| **Quantitative Data Plots** | `scipilot-figure-skill` | `scientific-visualization` | `profile_data.py` EDA → claim-matched chart + alternatives → 18-pitfall interception → `.mplstyle` / Okabe-Ito palettes → `visual_qa.py` + `read_file` PNG check + grayscale preview + `check_figure.py --strict` |
| **Flowcharts, V&V Frameworks, Mechanisms & Graphical Abstracts** | `scifig-scientific-figure` | `evidence-calibrated-writing` | `flowchart_and_framework_structuring.md` + `visual_critic_rubric.md` (max-3-round 6-dimension `C1`–`C6` VLM critic loop, halt-and-revert, vector escalation after 2 label failures) + `build_figure_prompt.py --revise-from/--critic-checklist`; **zero AI-generated quantitative plots** |
| **Figure + Companion LaTeX Table** | `publication-chart-skill` | `manuscript-typesetting-qa` | `pubtab` / `booktabs` three-line tables & page-by-page PDF visual inspection |

---

## 🧩 49 Bundled Skills (10 Core + 39 Curated Open-Source)

All bundled directly under `.agents/skills/` with full upstream commits and licenses recorded in [THIRD_PARTY_SKILLS.md](THIRD_PARTY_SKILLS.md) (license texts in `.agents/third_party_licenses/`):

| Upstream Repository | License | Count | Skills Included |
| :--- | :---: | :---: | :--- |
| **K-Dense-AI/scientific-agent-skills** | MIT | 11 | `scientific-writing`, `statistical-analysis`, `statistical-power`, `statsmodels`, `pymc`, `uncertainty-and-units`, `peer-review`, `citation-management`, `literature-review`, `matplotlib`, `fluidsim` |
| **K-Dense-AI/scientific-agents** | MIT | 8 | `fluid-dynamicist`, `fluid-mechanics-engineer`, `bayesian-statistician`, `biostatistician`, `biomedical-engineer`, `hematologist`, `metrology-scientist`, `numerical-analyst` |
| **Galaxy-Dawn/claude-scholar** | MIT | 10 | `nature-writing`, `nature-polishing`, `nature-response`, `citation-verification`, `paper-self-review`, `review-response`, `writing-anti-ai`, `latex-conference-template-organizer`, `publication-chart-skill`, `results-analysis` |
| **Imbad0202/academic-research-skills** | CC-BY-NC 4.0 | 3 + `shared/` | `academic-paper`, `academic-paper-reviewer`, `deep-research` *(non-commercial academic/personal use)* |
| **dvdsosa/scientific-writing-skills** | MIT | 3 | `sciwrite-manuscript`, `sciwrite-prose`, `sciwrite-publish` |
| **AIScientists-Dev/academic-humanizer** | MIT | 1 | `academic-humanizer` |
| **Haojae/scipilot-figure-skill** | MIT | 1 | `scipilot-figure-skill` *(6 scripts incl. `profile_data.py`, `visual_qa.py`, `check_figure.py`)* |
| **davila7/claude-code-templates** | MIT | 1 | `scientific-visualization` *(journal `.mplstyle` presets & Okabe-Ito/Paul Tol palettes)* |
| **lilingm963/scifig-ai-scientific-figure-skill** | MIT | 1 | `scifig-scientific-figure` *(flowchart/framework/mechanism/GA structuring & prompt builder)* |

---

## 🔁 Lossless Upgrade & Template Self-Test

Use [scripts/upgrade_template.py](scripts/upgrade_template.py) to upgrade an older paper folder without touching `inputs/`, `extracted/`, `manuscript/`, `logs/`, custom scripts, or prior `review_round_*`/`response_round_*` files (updates `benchmark/` and adds missing `extracted/outline_plan.json` / `inputs/raw_notes/README.md` safely):

```powershell
# Run the 5-case isolated regression benchmark (never modifies repo files)
python benchmark/run_benchmark.py

# Online upgrade from GitHub (preview first with --dry-run)
python scripts/upgrade_template.py --target "C:\path\to\old-paper" --from-github --dry-run
python scripts/upgrade_template.py --target "C:\path\to\old-paper" --from-github

# Or offline upgrade from a downloaded sci-paper-workflow-template.zip
python scripts/upgrade_template.py --target "C:\path\to\old-paper" --from-zip "C:\path\to\sci-paper-workflow-template.zip"
```
