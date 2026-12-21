---
name: numeric-audit
description: >-
  Runs deterministic Python checks on manuscript LaTeX files against
  extracted/data_ledger.md and inputs/literature/references.bib, plus post-export
  QA on .docx, blinded .docx, .bbl, .pdf, and .zip deliverables. Use during
  Phase 4 (red-team review), Phase 6 (final regression gate), and Stage 7E
  (post-export submission gate).
---

# Numeric, Citation, Hygiene & Post-Export Submission Audit

## 1. Pre-Export LaTeX / BibTeX / ESM Audit (`numeric_consistency.py`)

```powershell
python .agents/skills/numeric-audit/scripts/numeric_consistency.py --root . --json reviews/audit_snapshot.json
```

Checks:
1. **Placeholders / Evidence Gaps** (hard fail): `% TODO_EVIDENCE`, `TODO`, `TBD`, `XXX`.
2. **Citations (`\cite{...}` / `\citep{...}` / `\citet{...}`)** (hard fail): missing keys vs `inputs/literature/references.bib`, unused BibTeX entries, plus `citation_contexts` extraction in `--json` mode.
3. **BibTeX Corporate-Author Hygiene & Math Metadata**: warns when institutional authors containing `"and"` lack outer `{{...}}` bracing (prevents `"U.S. Food, Drug"` splitting), and lists `.bib` math fields (`$`) as `[INFO]` for `.docx`/`.bbl` exporters.
4. **Raw Markdown Leaks in `.tex`** (hard fail): flags `**bold**` and inline-code `` `token` `` backticks (preserving LaTeX `` ``quotes'' ``).
5. **ESM Draft Leftovers** (hard fail): flags `TODO`/`TBD`/`XXX` and `"omitted from the text extract"` inside `manuscript/Electronic_Supplementary_Material.md`.
6. **Cross-References (`\ref` / `\eqref` / `\autoref`)** (hard fail): broken targets without a matching `\label{...}`.
7. **Figures & Tables**: missing `\includegraphics` files (hard fail), unused files in `manuscript/figures/`, float environments missing `\caption` or `\label`, and low-DPI PNG warnings (`< 300 DPI`).
8. **Abstract Echo Check**: warns when decimals in `00_abstract.tex` do not appear (exact or rounded) in `03_results.tex`, `04_discussion.tex`, or `05_conclusion.tex`.
9. **Ledger Traceability (Rounding-Aware + Key Integers)**: accepts decimals matching `data_ledger.md` exactly or via rounding, flags unmatched decimals, and checks key-quantity integers.
10. **AI-Tell, Over-Claim & External-Reviewer Trap Scan**: flags filler phrases, strong verbs, `conditional precision`, `recovered laminar scaling`, `eliminated negative`, `lacked significance solely from`, and mixed unit families.

## 2. Post-Export Deliverable QA Gate (`submission_qa.py`)

```powershell
python .agents/skills/numeric-audit/scripts/submission_qa.py --root . --forbid-terms "Author,Email,ORCID" --abstract-min 150 --abstract-max 250 --body-max 6000 --json reviews/submission_qa.json
```

Inspects exported `.docx`, blinded `.docx`, `.bbl`, `.pdf`, and `.zip` deliverables for:
- Stray `\`, raw non-currency `$` (allows `$0 APC`), `**`, backticks, `TODO`/`TBD`/`XXX`
- Dropped metric stars (`LSA < LSA` instead of `LSA* < LSA`) and split corporate authors (`U.S. Food, Drug`)
- Native Word OMML equations (`<m:oMathPara>`) and Abstract / body word counts
- Blinded-copy author-identifier leaks (`--forbid-terms`)
- Missing BibTeX entries / raw `$` in `.bbl`
- Valid `%PDF-` headers (`> 1 KB`) and `zipfile.testzip() is None`

## Interpretation Rules
- **Exit code 0**: No hard failures. Review any `[WARN]` lines manually.
- **Exit code 1**: One or more hard integrity or post-export defects exist and must be fixed before submission.
