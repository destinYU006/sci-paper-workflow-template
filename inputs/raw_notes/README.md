# `inputs/raw_notes/` — Unconstrained Raw Material Drop Zone

Drop messy, unformatted pre-writing materials here without spending time organizing them first:

- Rough bullet notes, meeting summaries, advisor feedback, or voice-to-text scraps
- Raw CFD / solver stdout logs (ANSYS Fluent, CFX, OpenFOAM, Star-CCM+)
- Uncleaned experiment notes, sensor dumps, donor metadata notes, or pilot calculations
- Paper links, DOIs, or copied citation fragments before Zotero export

## How Stage 0.5 Handles This Folder

When you run `source-extractor` / `sci-paper-pipeline` Stage 0.5:
1. All files in `inputs/raw_notes/` are treated as **read-only raw evidence** (never deleted or overwritten).
2. Extractable scope, research questions, and constraints are triaged into `inputs/idea.md`.
3. Source-cited numbers are logged in `extracted/data_ledger.md` with exact file/line pointers; missing data or unverified scraps go to `extracted/evidence_gaps.md`.
4. Candidate literature search directions and planned sections are scaffolded into `extracted/outline_plan.json` (kept at `"status": "template"` until Stage 2 locks it to `"active"`).
