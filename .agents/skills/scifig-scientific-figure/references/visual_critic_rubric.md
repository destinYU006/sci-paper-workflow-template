# VLM Visual Critic Rubric for Conceptual Figures (Max 3 Rounds)

Use this rubric during **Step 4 (Iterate)** of `scifig-scientific-figure` after generating any flowchart, V&V framework architecture, mechanism schematic, or Graphical Abstract draft. The goal is to catch layout, terminology, arrow, and print-readability defects systematically before promoting a figure into `manuscript/figures/`.

## 1. Six-Dimension Critic Rubric (`C1`–`C6`)

Score every dimension as `PASS`, `PARTIAL`, or `FAIL` by opening the actual rendered image (via `read_file`) and inspecting a grayscale preview.

| ID | Dimension | Pass Criterion | Common Defects to Flag |
| :--- | :--- | :--- | :--- |
| **C1** | **Topology & Reading-Flow Clarity** | Clear single reading direction (left-to-right, top-down, or dual-track V&V), `<= 5–7` top-level nodes, balanced whitespace. | Circular clutter, ambiguous start/end node, overcrowded canvas. |
| **C2** | **Symbol & Terminology Parity** | Every module title, symbol, subscript, and unit matches `02_methods.tex`, `extracted/data_ledger.md`, and `reviews/locked_decisions.md` verbatim. | Renamed variables, dropped metric stars (`LSA*` → `LSA`), invented abbreviations, unapproved claims (`accuracy` vs `dispersion`). |
| **C3** | **Typography Legibility & Clipping/Overlap** | All text sharp, high-contrast, properly padded inside boxes; zero mangled glyphs, zero clipped edges, zero overlapping labels. | AI-garbled letters, tiny unreadable captions, text spilling across box borders. |
| **C4** | **Arrow Semantics & Edge Routing** | Unambiguous arrowheads, minimal crossings, consistent line styles (solid `-->` for primary flow, dashed `-.->` for feedback/UQ/calibration), inline legend if `> 1` style. | Missing arrowheads, disconnected edges, crossing spaghetti arrows, mixed meanings on identical arrows. |
| **C5** | **Colorblind & Grayscale Print Survival** | White background, restrained low-saturation academic or Okabe-Ito palette; hierarchy remains legible after grayscale conversion. | Rainbow/`jet` fills, red-green-only contrasts, dark low-contrast text on saturated boxes. |
| **C6** | **Zero Synthetic Data Compliance** | Strictly conceptual/structural. Zero fabricated quantitative curves, CFD contours, residuals, error bars, or unledgered numbers. | Hallucinated trend lines, fake axes/plots inside boxes, invented counts or percentages. |

## 2. Max-3-Round VLM Visual Critic Loop (with Halt-and-Revert)

1. **Round 1 — Draft Generation & Critic Audit**
   - Generate Draft v1 (prefer Route A editable vector: TikZ / Mermaid / SVG / Draw.io; use Route B raster draft only for rich conceptual schematics or Graphical Abstracts).
   - Inspect Draft v1 visually via `read_file` (plus grayscale version if color-coded).
   - Record `C1`–`C6` scores and concrete defect notes (location + exact fix needed).
2. **Round 2–3 — Targeted Defect-Only Revision**
   - If every criterion is `PASS`, stop and promote to `manuscript/figures/` (logging AI draft provenance in `logs/writing_log.md` if Route B was used).
   - Otherwise compose a focused revision prompt preserving all passing elements:
     ```powershell
     python .agents/skills/scifig-scientific-figure/scripts/build_figure_prompt.py `
       --topic "<topic>" --flow "<flow>" --keep "<locked terms>" `
       --revise-from "<exact C1-C6 defects to fix>" --critic-checklist
     ```
   - Re-score Draft v2 (and v3 if needed) on `C1`–`C6`.
3. **Halt-and-Revert Rule**
   - Keep a revised candidate **only** if total score increases or ties (`PASS=2, PARTIAL=1, FAIL=0`) **with zero sub-dimension regressions** on previously `PASS` criteria (especially `C2`, `C3`, and `C6`). Otherwise **revert** to the best prior candidate.
4. **Route Escalation Rule (Anti-Spin Guard)**
   - If a raster generator (Route B) misspells or corrupts locked symbols/labels (`C2` or `C3` = `FAIL`) **twice in a row**, **stop regenerating raster drafts** and switch immediately to **Route A editable vector** (TikZ, Mermaid, SVG, Draw.io, or PowerPoint → PDF/SVG) or SciFig Vector Canvas so text remains exact and editable.
