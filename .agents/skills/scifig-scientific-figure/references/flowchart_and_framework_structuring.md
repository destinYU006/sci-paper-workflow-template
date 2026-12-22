# Flowchart & Framework Structuring Guide (SCI Manuscripts)

Use this reference before drawing any **conceptual / non-data** figure (method flowchart, CFD–UQ–experiment framework diagram, physical/hemolysis mechanism schematic, or Graphical Abstract).

## 1. Four Canonical Topologies

1. **Left-to-Right Pipeline Flowchart (`flowchart`)**
   - Best for linear experimental or computational workflows in `02_methods.tex`.
   - Skeleton: `Inputs / Geometry -> Preprocessing / Mesh -> Solver / Model -> UQ / Statistical Inference -> Outputs / Endpoints`
   - Keep `5–7` primary blocks across the canvas; push sub-parameters into compact two-line bullet tags or a companion table.

2. **Dual-Track V&V Framework (`framework-architecture`)**
   - Best for papers combining numerical modeling with bench/loop experiments or public benchmarks (e.g., ASME V&V 20, ASTM F1841).
   - Skeleton:
     - Top lane (Computational): `CAD/CT -> Mesh & GCI (u_num) -> CFD + Input UQ (u_input) -> Predicted Output S`
     - Bottom lane (Experimental / Benchmark): `Loop Setup / Protocol -> Repeatability & Donor Variance (u_D) -> Measured Output D`
     - Convergence node: `Validation Comparison |E| = |S - D| vs u_val` -> `Credibility / Sensitivity Decision`

3. **Multi-Layer System / Model Architecture (`model-architecture`)**
   - Best for surrogate modeling (PCE / GP / Kriging), ML pipelines, or coupled multi-physics solvers.
   - Use horizontal swimlanes or stacked boxes separating `Data Layer`, `Modeling / Physics Layer`, and `Evaluation / Decision Layer`.

4. **Graphical Abstract (`graphical-abstract`)**
   - Best for Stage 7D journal portal requirements (typically `16:9` or journal-specified pixel box, e.g., Elsevier `1328 x 531 px` at `300 DPI` — always verify live in `submission/journal_guidelines.md`).
   - Skeleton: `Problem / Gap -> Core Method -> Key Verified Finding (exact symbol/direction, no fake curve) -> Engineering / Clinical Implication`.

## 2. Node & Edge Structuring Checklist

- **Module budget**: `<= 5–7` top-level stages; split overly dense diagrams into Figure 1 (overview) + Figure 2 (detail).
- **Terminology lock**: Match exact module names, symbols, and units used in `02_methods.tex` and `extracted/data_ledger.md` (e.g., `Q`, `ΔP`, `y+`, `GCI`, `u_val`, `NIH`, `MIH`).
- **Arrow semantics** (include a tiny legend if using >1 line style):
  - **Solid arrow** (`-->`): primary data, fluid, or execution flow.
  - **Dashed arrow** (`-.->`): validation feedback, uncertainty propagation, or calibration loop.
- **Color & print safety**: White background, low-saturation academic palette aligned with Okabe-Ito (`#0072B2`, `#009E73`, `#E69F00`, `#D55E00`, `#56B4E9`, `#CC79A7`) or muted grayscale tints; ensure hierarchy survives grayscale conversion.
- **Typography density**: Keep labels concise (`2–5` words per node title, short subtitle if needed); never paste abstract paragraphs into boxes.

## 3. Output Route Decision Matrix

| Need | Recommended Route | Why |
| :--- | :--- | :--- |
| Clean Methods flowchart or V&V block diagram for LaTeX | **Route A — Editable Vector** (`TikZ`, `Mermaid`, `Draw.io`, PowerPoint → PDF/SVG) | Crisp Type-42 vector text, zero hallucinated spelling, trivial revision after peer review. |
| Rich conceptual mechanism schematic, anatomical cross-section, or Graphical Abstract visual draft | **Route B — Structured Prompt + Draft Generation** (`build_figure_prompt.py` → Antigravity `image-generator` subagent, configured image API, or SciFig Vector Canvas) | Fast layout exploration; convert to editable SVG/PPTX or verify every single label before submission. |

## 4. Hard SCI Integrity Guardrails (`GEMINI.md` Rule 4)

- **Zero synthetic quantitative data**: Never use AI image generators for CFD velocity/shear contours, residual histories, error bars, scatter/box plots, UQ distributions, or hemolysis curves. Route all quantitative plots to `scipilot-figure-skill` (plus `scientific-visualization` for styles/palettes).
- **Exact-value discipline**: Do not invent numbers inside flowchart callouts; trace any displayed count or threshold to `extracted/data_ledger.md` or omit numeric values from the schematic.
- **AI-use logging & disclosure**: Every AI-generated schematic draft or Graphical Abstract element considered for a manuscript must be logged in `logs/writing_log.md` (tool, prompt summary, date, target file) and disclosed in Stage 7D `declarations.md` according to the target journal's official AI-use policy.
