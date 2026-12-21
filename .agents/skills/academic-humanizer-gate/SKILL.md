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
1. **Remove generic AI-tell phrasing**: e.g., `delve`, `tapestry`, `paves the way`, `groundbreaking`, `it is important to note that`, `plays a crucial role`, `underscores the importance`, `in conclusion, it can be seen that`.
2. **Calibrate verb strength to evidence**:
   - Deterministic numerical/experimental match within uncertainty → `agree with`, `are consistent with`, `remain within the validation uncertainty`
   - Strong trend under tested conditions → `indicate`, `suggest`, `demonstrate under the tested conditions`
   - Never use `prove`, `guarantee`, `definitely`, `completely eliminate` for CFD or empirical hemolysis tests.
3. **Prefer concise, direct academic prose**: Replace bloated nominalizations and repetitive paragraph openers; maintain consistent tense (past for performed methods/results, present for established facts/equations/figures).
4. **Protect nuance & hedging**: Preserve explicit caveats about model limitations, extrapolation bounds, and overlapping uncertainty intervals.

## Mandatory Verification After Polishing
1. Run `python .agents/skills/numeric-audit/scripts/numeric_consistency.py`.
2. If Git is initialized, run `git diff` and verify **zero** altered numeric values, equations, or `\cite{...}` keys.
3. Record completion and remind the user to verify the target journal's AI-assistance disclosure policy in `logs/writing_log.md`.
