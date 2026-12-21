---
name: academic-humanizer-gate
description: >-
  Final-stage English SCI prose polishing that removes generic AI-writing tells,
  calibrates claim-evidence verb strength, improves scholarly readability, and
  protects every number, equation, unit, and citation key unchanged. Use only
  after Phase 4/5 reviews reach zero Fatal and zero Major issues.
---

# Academic Humanizer & Claim-Strength Gate

Polish `manuscript/` for natural, concise, journal-ready English **without changing scientific facts**.

## Strict Invariants (DO NOT MODIFY)
- Every number, decimal precision, sign, interval, $p$-value, percentage, and unit.
- Every LaTeX equation, mathematical symbol, variable name, `\ref{...}`, `\label{...}`, and `\cite{...}` key.
- Technical domain terms (e.g., `Normalized Index of Hemolysis`, `Grid Convergence Index`, `Reynolds shear stress`, `ASME V&V 20`, `ASTM F1841`).

## Editing Rules
Apply **`evidence-calibrated-writing`** rules strictly (evidence-strength accuracy always overrides aggressive brevity / "no hedging"):
1. **Remove generic AI-tell phrasing & throat-clearing**: e.g., `delve`, `tapestry`, `paves the way`, `groundbreaking`, `it is important to note that`, `it should be emphasized that`, `plays a crucial role`, `underscores the importance`, `in conclusion, it can be seen that`, paragraph openers `Furthermore`, `Moreover`, `Additionally`.
2. **Calibrate verb strength to evidence (max one qualifier)**:
   - Association/regression only → `associated with`, `is related to`, `is compatible with`
   - Statistical test support → `suggests`, `supports`, `is consistent with`
   - Independent validation / ground truth → `demonstrates`, `confirms` *(cite basis)*
   - Never use `prove`, `eliminate`, `eradicate`, `conclusively show`, `completely remove`, `guarantee`, `definitely`.
3. **Avoid hype & banned statistical phrasing**: replace `novel`, `first` (unless search scope stated; else `to our knowledge`), `landmark`, `remarkable`, `dramatic`, `striking`, `revolutionizes`, `highly significant`, `trend toward significance`, `p=0.000` with exact numbers and proper test + `p`/CI.
4. **Clean sentence mechanics**: one claim per sentence, active voice with named subjects, no em-dashes (`—`), no tell-then-show colons, no bullet points in running prose.
5. **Protect nuance & hedging**: Preserve explicit caveats about model limitations, extrapolation bounds, `dispersion` vs `uncertainty`, and overlapping uncertainty intervals.

## Mandatory Verification After Polishing
1. Run `python .agents/skills/numeric-audit/scripts/numeric_consistency.py`.
2. If Git is initialized, run `git diff` and verify **zero** altered numeric values, equations, or `\cite{...}` keys.
3. Record completion and remind the user to verify the target journal's AI-assistance disclosure policy in `logs/writing_log.md`.
