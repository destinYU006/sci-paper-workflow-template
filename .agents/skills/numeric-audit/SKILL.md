---
name: numeric-audit
description: >-
  Runs deterministic Python checks on manuscript LaTeX files against
  extracted/data_ledger.md and inputs/literature/references.bib to catch missing
  citations, broken references, TODO evidence markers, AI-tell phrases,
  over-claim verbs, mixed units, and potentially unledgered numbers. Use during
  Phase 4 (red-team review) and Phase 6 (final regression gate).
---

# Numeric, Citation & Prose Audit

Run the local verification script from the project root:

```powershell
python .agents/skills/numeric-audit/scripts/numeric_consistency.py
```

Optional JSON report output:

```powershell
python .agents/skills/numeric-audit/scripts/numeric_consistency.py --json reviews/audit_snapshot.json
```

## What It Checks
1. **Placeholders / Evidence Gaps** (hard fail): `% TODO_EVIDENCE`, `TODO`, `TBD`, `XXX`.
2. **Citations (`\cite{...}` / `\citep{...}` / `\citet{...}`)** (hard fail): missing keys vs `inputs/literature/references.bib`, unused BibTeX entries, plus `citation_contexts` extraction in `--json` mode for semantic quote verification.
3. **Cross-References (`\ref` / `\eqref` / `\autoref`)** (hard fail): broken targets without a matching `\label{...}`.
4. **Figures & Tables**: missing `\includegraphics` files (hard fail), unused files in `manuscript/figures/`, float environments missing `\caption` or `\label`, and low-DPI PNG warnings (`< 300 DPI`).
5. **Abstract Echo Check**: warns when decimals in `00_abstract.tex` do not appear (exact or rounded) in `03_results.tex`, `04_discussion.tex`, or `05_conclusion.tex`.
6. **Ledger Traceability (Rounding-Aware + Key Integers)**: accepts decimals matching `data_ledger.md` exactly or via rounding, flags unmatched decimals, and checks key-quantity integers (`n=`, `RPM`, `cells`/`elements`, `°C`/`K`, `Pa`, `L/min`, `mL/min`, `mmHg`, `mg/dL`, `g/L`, `%`).
7. **AI-Tell, Over-Claim & Mixed-Unit Scan**: flags generic filler phrases, overly strong verbs, and conflicting unit families.

## Interpretation Rules
- **Exit code 0**: No hard integrity failures (`missing citations`, `broken labels`, `TODO_EVIDENCE`). Review warnings manually.
- **Exit code 1**: One or more hard integrity failures exist and must be fixed before submission.
