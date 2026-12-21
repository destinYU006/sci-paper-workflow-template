# Red-Team Peer Review — Round N

- **Date**:
- **Reviewer Context**: Isolated fresh conversation / subagent
- **Manuscript Snapshot**: `manuscript/`
- **Simulated Editorial Verdict**: `Reject` / `Major Revision` / `Minor Revision` / `Accept-Ready`
- **Verdict Summary**:

---

## 1. Strengths（好的地方）
- **S-01**: *(具体指出论文在问题定义、方法学、V&V/UQ 严谨度、数据复算或图表上的优势，并附精确数据/台账 ID)*

---

## 2. 10-Point Structural & Statistical Gate (`external-reviewer-playbook.md`)

| Vector | Audit Dimension | Status (`PASS / PARTIAL / FAIL / N/A`) | Exact Evidence / File & Ledger ID |
| :--- | :--- | :---: | :--- |
| **P1** | Algebraic/denominator coupling, cross-case covariance, re-thresholding vs division & external validity | — | — |
| **P2** | Paired interaction / DiD test (no diff-of-significances fallacy) & negative-shift honesty | — | — |
| **P3** | Unconditional vs conditional & sensitivity-survival parity in Title/Abstract/Conclusion | — | — |
| **P4** | Unified multiplicity families across parallel specs, LRT vs Wald, bootstrap floor & MC coverage | — | — |
| **P5** | Leak-free nested CV (no post-hoc selection leakage) & sparse-subgroup confounding | — | — |
| **P6** | Variance-attribution axioms, singular-fit rates & heuristic Shapley demotion | — | — |
| **P7** | Endogenous post-solution mediator/collider checks, outlier symmetry & mixed provenance | — | — |
| **P8** | First-principles physical regime, identity-regression tautology check, dimensional power & CFD/hemolysis rigor | — | — |
| **P9** | Unit-of-analysis alignment, fixed-`k` df (`k-1` vs `k-2`), Master Cohort Table 1 & arithmetic re-derivation | — | — |
| **P10** | Visual figure audit & post-export deliverable gate (`.docx`/blinded/`.bbl`/`.pdf`/`.zip`) | — | — |

---

## 3. Weaknesses（不足的地方）

| ID | Severity (`Fatal/Major/Minor`) | Type (`Knowledge/Logic/Evidence/Numeric/Code-Bug/Figure-Text Mismatch/Citation/Writing`) | Location | Issue & Why Reviewers Will Flag It | Fix Type (`需补仿真/实验/重算` / `文稿可直接修改`) | Specific Fix Plan |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| R1-01 | — | — | — | — | — | — |

---

## 4. Prioritized Fix Plan（改进方案与执行顺序）

### A. 需回到真实 CFD / 溶血实验 / Python 重算（AI 不得代编）
1. 

### B. 可直接在文稿 / 补充材料 / 导出脚本中修正
1. 

### C. 次要润色与排版问题
1. 

---

## 5. Track A & Track E Script Audit Summary
- **Track A (`numeric_consistency.py`)**: command, exit status, warnings, `.bib` hygiene & `ESM.md` leftovers.
- **Track E (`submission_qa.py`)**: command, exit status, `.docx`/blinded/`.bbl`/`.pdf`/`.zip` checks & word counts.
