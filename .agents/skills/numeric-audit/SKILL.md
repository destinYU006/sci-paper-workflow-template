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

## 1. Pre-Export LaTeX / BibTeX / ESM / Submission-Package Audit (`numeric_consistency.py`)

```powershell
python .agents/skills/numeric-audit/scripts/numeric_consistency.py --root . --json reviews/audit_snapshot.json [--strict-user-todos] [--strict-outline]
```

Checks:
1. **Placeholders / Evidence Gaps** (hard fail): `% TODO_EVIDENCE`, non-`TODO_USER` `TODO`, `TBD`, `XXX`, and unreplaced template brackets (`[Journal Name]`, `[Manuscript Title]`, etc.). Remaining `% TODO_USER` items are listed as `[INFO]` by default and become `[FAIL]` under `--strict-user-todos`.
2. **Citations (`\cite{...}` / `\citep{...}` / `\citet{...}`)** (hard fail): missing keys vs `inputs/literature/references.bib`, unused BibTeX entries, plus `citation_contexts` extraction in `--json` mode.
3. **Structured Outline Contract (`extracted/outline_plan.json`)**: when `"status": "active"` (skipped cleanly in `"template"` mode), verifies every section's `required_ledger_ids`, `required_citations`, `planned_figures`, `planned_tables`, and `visual_artifacts` exist and match target files (`[WARN]` by default, hard `[FAIL]` under `--strict-outline`; malformed JSON always fails).
4. **BibTeX Corporate-Author Hygiene & Math Metadata**: warns when institutional authors containing `"and"` lack outer `{{...}}` bracing (prevents `"U.S. Food, Drug"` splitting), and lists `.bib` math fields (`$`) as `[INFO]` for `.docx`/`.bbl` exporters.
5. **Raw Markdown Leaks in `.tex`** (hard fail): flags `**bold**` and inline-code `` `token` `` backticks (preserving LaTeX `` ``quotes'' ``).
6. **ESM Draft Leftovers & Submission-Package Parity**: flags `TODO`/`TBD`/`XXX` and `"omitted from the text extract"` in `manuscript/Electronic_Supplementary_Material.md`; verifies `cover_letter.md` and `title_page.md` title match `main.tex` (hard fail on mismatch); scans `submission/package/*.md` (ignoring `>` reviewer blockquotes in `response_to_reviewers.md`) for AI-tell clichés, sales hype, over-claim verbs, unledgered decimals, and Cover/Highlights/GA decimals missing from `manuscript/`.
7. **Cross-References (`\ref` / `\eqref` / `\autoref`)** (hard fail): broken targets without a matching `\label{...}`.
8. **Figures & Tables**: missing `\includegraphics` files (hard fail), unused files in `manuscript/figures/`, float environments missing `\caption` or `\label`, and low-DPI PNG warnings (`< 300 DPI`).
9. **Abstract Echo Check**: warns when decimals in `00_abstract.tex` do not appear (exact or rounded) in `03_results.tex`, `04_discussion.tex`, or `05_conclusion.tex`.
10. **Ledger Traceability (Rounding-Aware + Key Integers)**: accepts decimals matching `data_ledger.md` exactly or via rounding, flags unmatched decimals, and checks key-quantity integers.
11. **AI-Tell, Over-Claim & External-Reviewer Trap Scan**: flags filler/sales phrases (`thrilled to submit`, `paradigm-shifting`, `seamlessly`, `wholeheartedly thank`, em-dashes `—`), strong verbs, `conditional precision`, `recovered laminar scaling`, `eliminated negative`, `lacked significance solely from`, and mixed unit families.

## 2. Full-Package & Post-Export Deliverable QA Gate (`submission_qa.py`)

```powershell
python .agents/skills/numeric-audit/scripts/submission_qa.py --root . --forbid-terms "Author,Email,ORCID" --abstract-min 150 --abstract-max 250 --body-max 6000 --highlights-min-bullets 3 --highlights-max-bullets 5 --highlights-max-chars 85 [--strict-user-todos] [--warn-only-prose] --json reviews/submission_qa.json
```

Inspects ALL `submission/package/*.md`, `manuscript/Electronic_Supplementary_Material.md`, blinded `.tex`/`.md`/`.docx`, exported `.docx` (main + Cover Letter + Highlights + Title Page + Declarations + Rebuttal + ESM), `.bbl`, `.pdf`, and `.zip` deliverables for:
- Unresolved placeholders, template brackets, and (`--strict-user-todos`) leftover `TODO_USER` markers
- Banned over-claim verbs, promotional hype, and AI-tell clichés (hard fail by default; skipping `>` reviewer blockquotes in `response_to_reviewers*.md`)
- Title parity (`cover_letter.md`/`title_page.md` vs `main.tex`), manuscript metric parity (`Number of figures/tables/references` vs actual `.tex`), and numeric parity (vs `data_ledger.md` and `manuscript/`, masking URLs/DOIs/dates/ORCIDs/section refs)
- `highlights.md` bullet count and per-bullet character limit (`--highlights-max-chars`, default `85`)
- Stray `\`, raw non-currency `$` (allows `$0 APC`), `**`, backticks, dropped metric stars (`LSA < LSA` instead of `LSA* < LSA`), and split corporate authors (`U.S. Food, Drug`)
- Native Word OMML equations (`<m:oMathPara>`) and Abstract / body word counts
- Blinded-copy author-identifier leaks (`--forbid-terms`) across both `.docx` and blinded `.tex`/`.md`
- Missing BibTeX entries / raw `$` in `.bbl`, valid `%PDF-` headers (`> 1 KB`), and `zipfile.testzip() is None`

## Interpretation Rules
- **Exit code 0**: No hard failures. Review any `[WARN]` lines manually.
- **Exit code 1**: One or more hard integrity or post-export defects exist and must be fixed before submission.
