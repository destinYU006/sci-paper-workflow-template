---
name: source-extractor
description: >-
  Extracts structured, source-cited facts, numerical metrics, CFD/test
  parameters, and literature summaries from user-supplied files in inputs/data/
  and inputs/literature/. Use at the start of a paper project or whenever the
  user adds new data, solver logs, spreadsheets, PDFs, standards, or BibTeX
  entries.
---

# Source Extractor

Turn raw user-supplied materials into auditable, citation-linked project ledgers without inventing missing information.

## Inputs to Inspect
1. `inputs/raw_notes/` — optional messy/unconstrained raw materials (solver stdout logs, rough notes, scraps, donor logs). **Read-only**: never delete or overwrite; triage extractable scope into `inputs/idea.md`, metrics into `extracted/data_ledger.md`, unknowns into `extracted/evidence_gaps.md`, and search queries into `extracted/outline_plan.json` (keeping `"status": "template"` until Stage 2).
2. `inputs/idea.md` — user's core idea, goals, target journal.
3. `inputs/data/` — CSV, Excel (`.xlsx`), solver logs, JSON/TXT summaries, tables, scripts, plot notes.
4. `inputs/literature/` — PDFs, markdown notes, standards excerpts, `references.bib`.

## Extraction Procedure
1. Inventory every file found in `inputs/` (name, type, size, brief content summary). For large spreadsheets or PDFs, inspect carefully and note which sheets/pages were read.
2. Populate `extracted/data_ledger.md`:
   - Assign a stable ID (`D-001`, `D-002`, ...).
   - Record: Metric/Parameter, Exact Value (keep original precision & units), Uncertainty/Dispersion (SD, SE, 95% CI, min–max, or `not reported`), Category (`CFD_Setup / Mesh_VV / UQ / Hemolysis_Exp / Hemolysis_Model / Statistics / Geometry / Operating_Condition`), Exact Source (`path` + sheet/row/page/line), Notes.
   - Do NOT round destructively or convert units silently; if converting, record both original and converted values with the conversion formula.
3. Populate `extracted/lit_matrix.md`:
   - Record every real reference from `inputs/literature/references.bib` and PDFs: BibTeX Key, Authors & Year, Title/Venue, Domain/Method, Core Finding, Stated Limitations, Exact Quote/Section Supporting Our Paper (verify against PDF text if available).
   - Flag any BibTeX key that lacks full-text confirmation (`metadata-only`).
4. Populate `extracted/evidence_gaps.md`:
   - List everything needed for a strong SCI paper in CFD/UQ/hemolysis that is NOT present in `inputs/` (e.g., missing grid convergence study, missing donor hematocrit, missing validation benchmark, missing uncertainty intervals, unsupported claim).
5. Scaffold `literature_search_directions` and section notes inside `extracted/outline_plan.json` if raw notes name target topics or references (keep `"status": "template"` until Stage 2 populates IDs/labels and flips it to `"active"`).
6. Append an extraction summary (files scanned, IDs created, gaps flagged) to `logs/writing_log.md`.

## Validation
- Every number in `extracted/data_ledger.md` has a traceable source path.
- Zero invented values; unknowns are explicitly marked `MISSING` or `not reported`.
- BibTeX keys in `extracted/lit_matrix.md` match `inputs/literature/references.bib` exactly.
