---
name: academic-humanizer-gate
description: >-
  Final-stage English SCI prose polishing that removes generic AI-writing tells,
  calibrates claim-evidence verb strength, improves scholarly readability, and
  protects every number, equation, unit, character limit, and citation key
  unchanged across both the main manuscript and ALL submission package files
  (cover letter, highlights, title page, declarations, graphical abstract brief,
  response to reviewers, and ESM). Use after Phase 4/5 reviews reach zero Fatal
  and zero Major issues, and during Stage 7D submission package preparation.
---

# Academic Humanizer & Claim-Strength Gate

Polish `manuscript/` (Stage 6) **and** every submission-facing file in `submission/package/*.md` plus `manuscript/Electronic_Supplementary_Material.md` (Stage 7D) for natural, concise, restrained, journal-ready English **without changing scientific facts**.

## Strict Invariants (DO NOT MODIFY)
- Every number, decimal precision, sign, interval, $p$-value, percentage, and unit.
- Every LaTeX equation, mathematical symbol, metric star (`AWSS*`, `MWSS*`, `LSA*`), variable name, `\ref{...}`, `\label{...}`, `\cite{...}` key, and `% TODO_USER` placeholder.
- Verbatim manuscript title matching `manuscript/main.tex`, verbatim reviewer blockquotes (`> ...`) in `response_to_reviewers.md`, and `highlights.md` journal character-limit budgets.
- Technical domain terms (e.g., `Normalized Index of Hemolysis`, `Grid Convergence Index`, `Reynolds shear stress`, `ASME V&V 20`, `ASTM F1841`) and all `LOCKED` terms in `reviews/locked_decisions.md`.

## Editing Rules
Apply **`evidence-calibrated-writing`** rules strictly (evidence-strength accuracy always overrides aggressive brevity / "no hedging"):
1. **Remove generic AI-tell phrasing, sales hype & throat-clearing**: e.g., `delve`, `tapestry`, `paves the way`, `groundbreaking`, `game-changer`, `paradigm-shifting`, `seamlessly`, `pivotal role`, `unrivaled`, `thrilled/delighted/honored to submit`, `wholeheartedly thank`, `it is important to note that`, `it should be emphasized that`, `plays a crucial role`, `underscores the importance`, `in conclusion, it can be seen that`, paragraph openers `Furthermore`, `Moreover`, `Additionally`.
2. **Calibrate verb strength to evidence (max one qualifier)**:
   - Association/regression only → `associated with`, `is related to`, `is compatible with`
   - Statistical test support → `suggests`, `supports`, `is consistent with`
   - Independent validation / ground truth → `demonstrates`, `confirms` *(cite basis)*
   - Never use `prove`, `eliminate`, `eradicate`, `conclusively show`, `completely remove`, `guarantee`, `definitely`.
3. **Avoid hype & banned statistical phrasing**: replace `novel`, `first` (unless search scope stated; else `to our knowledge`), `landmark`, `remarkable`, `dramatic`, `striking`, `revolutionizes`, `highly significant`, `trend toward significance`, `p=0.000` with exact numbers and proper test + `p`/CI.
4. **Clean sentence mechanics**: one claim per sentence, active voice with named subjects, no em-dashes (`—`), no tell-then-show colons, no bullet points in running prose.
5. **Protect nuance & hedging**: Preserve explicit caveats about model limitations, extrapolation bounds, `dispersion` vs `uncertainty`, and overlapping uncertainty intervals.

## Mandatory Verification After Polishing
1. Run `python .agents/skills/numeric-audit/scripts/numeric_consistency.py --root .`.
2. When `submission/package/` or exported deliverables exist (Stage 7), also run `python .agents/skills/numeric-audit/scripts/submission_qa.py --root .` (verifying Highlights character limits, title/count/numeric parity, and zero AI-tell or over-claim hits).
3. If Git is initialized, run `git diff` and verify **zero** altered numeric values, equations, metric stars, or `\cite{...}` keys.
4. Record completion and remind the user to verify the target journal's AI-assistance disclosure policy in `logs/writing_log.md`.
