---
name: journal-submission-pack
description: >-
  Handles Stage 7 of the SCI paper workflow: recommends suitable free (no-APC /
  subscription / hybrid non-OA / diamond OA) SCI journals matched to the
  manuscript, waits for the user to select one, verifies that journal's official
  Author Guidelines online, reformats the manuscript strictly to those rules
  (with a backup), and prepares the complete submission package (cover letter,
  title page, highlights, declarations, AI disclosure, checklist). Use when a
  manuscript is ready for journal selection, formatting, or submission prep.
---

# Journal Selection, Guideline Verification & Submission Package (Stage 7)

Never guess journal fees, limits, or formatting rules from memory. Always verify live online against the journal's official website when details are unclear or outdated.

## Step 7A — Recommend Free (No-APC) SCI Journals & Stop for User Selection
1. Read `manuscript/` (`00_abstract.tex`, `01_introduction.tex`, `02_methods.tex`, `03_results.tex`, `04_discussion.tex`), `extracted/novelty_matrix.md`, and `inputs/idea.md`.
2. Perform **live web search** to identify 5–8 well-matched SCI/SCIE journals whose **standard publication path is free (0 APC)**:
   - Clearly distinguish:
     - `Subscription / Traditional (0 APC)`
     - `Hybrid — choose Subscription / non-OA route (0 APC)`
     - `Diamond OA (0 APC)`
   - Explicitly flag any **hidden charges** (e.g., mandatory page charges, excess-page fees, color-in-print fees, submission fees). Do NOT recommend paid Gold-OA-only journals unless clearly labeled as excluded.
   - Verify current publisher, scope fit, and official homepage / Guide for Authors URL online.
3. Populate `submission/journal_shortlist.md` with comparison rows, rationale, risks/fit caveats, official URLs, and verification date.
4. **HARD STOP**: Present the shortlist concisely to the user in Chinese and **wait for the user to pick the target journal**. Do NOT reformat the manuscript or generate final submission files until the user chooses.

## Step 7B — Verify Official Author Guidelines Online
1. Once the user picks a journal, search and read that journal's **official** Guide / Instructions for Authors (and LaTeX/Word template page, plus publisher AI-use policy).
2. Populate `submission/journal_guidelines.md`, recording **every verified requirement + official source URL + date**:
   - Accepted submission format (LaTeX `.cls/.bst` vs Word `.docx`, single-file PDF vs source files)
   - Review model (single-blind vs double-blind; whether anonymized manuscript + separate Title Page are required)
   - Abstract type (unstructured vs structured headings) & word limit
   - Total manuscript word/page limit, reference limit, keywords count
   - Section naming/ordering conventions & line-numbering / double-spacing requirements
   - Citation & bibliography style (numbered vs author-year, journal abbreviations, DOI requirement)
   - Figure specs (file formats, DPI minimums for line/color/halftone, max count, column width, separate vs embedded, color rules) & Table specs
   - Mandatory declarations (CRediT, Competing Interests, Funding, Ethics/Blood Source approval, Data/Code Availability, **AI-Use Disclosure**)
   - Extra portal deliverables (Cover Letter, Highlights/Key Points char limits, Graphical Abstract, Suggested/Opposed Reviewers)
3. Anything behind a login wall or ambiguous MUST be marked `UNVERIFIED — confirm on portal` (never guessed).

## Step 7C — Back Up & Reformat Manuscript Strictly to Journal Spec
1. **Safety backup first**: Copy `manuscript/` to `submission/backup_pre_format/` before making any formatting changes.
2. Reformat `manuscript/` to strictly follow `submission/journal_guidelines.md`:
   - Swap `main.tex` document class / packages / `\bibliographystyle` to the journal's official template (or convert to native editable OMML `.docx` via `Pandoc` + **`manuscript-typesetting-qa`** if Word is required, enforcing style-contract `reference-doc.docx`, three-line tables, and pagination locks — protect `\{`/`\}`, split LaTeX table rows on `(?<!\\)&` so `\&` never creates extra columns, convert `\mid` → `|`, protect metric stars `AWSS*`/`MWSS*`/`LSA*` and inline backtick spans before Markdown italic stripping, double-brace corporate BibTeX authors `{{U.S. Food and Drug Administration}}` so `"and"` is not split, convert `$R^2$` → `R²` in `.bib` titles, preserve `Online ahead of print` entries without fabricated volume/pages, and prefer native OMML equations).
   - Adjust Abstract word count & structure, Keywords, section titles, line numbering, double spacing, figure/table placement & captions, reference formatting, and equation numbering. Re-export quantitative figures at exact journal single/double-column dimensions via **`scipilot-figure-skill`** (`setup_style.py`, `export_figure.py`) and **`scientific-visualization`** (`configure_for_journal`, `check_figure_size`) so final printed fonts never drop below 6 pt from secondary LaTeX/Word scaling.
   - If the journal uses **double-blind review**, create a separate blinded copy under `submission/package/manuscript_blinded/` stripping author names, affiliations, funding, acknowledgments, and identifying repository URLs.
   - **Never alter scientific numbers, results, statistical values, or citation meanings while reformatting.**
   - If an abstract/word-count trim is required, verify every remaining number matches `extracted/data_ledger.md` and `03_results.tex`.

## Step 7D — Prepare Complete Submission Package (`submission/package/`)
Generate tailored, ready-to-upload drafts based on the templates in `submission/`:
1. `cover_letter.md` — addressed to the journal editor, concise novelty/significance pitch, explicit confirmation of original work / not under consideration elsewhere, and (for hybrid journals) reminder to select the **no-APC subscription route**.
2. `title_page.md` — title, running title, author list placeholders, affiliations, corresponding author, ORCID placeholders, word/figure/table counts.
3. `highlights.md` — strictly obeying bullet count and character limits (verify character counts programmatically with Python!).
4. `declarations.md` — CRediT roles, Funding, Competing Interests, Ethics/Blood Source approval, Data & Code Availability, and **AI-Use Disclosure** matching the publisher's policy.
5. `graphical_abstract_brief.md` — only if required or recommended (exact pixel/DPI specs & content brief structured on demand via **`scifig-scientific-figure`**; do NOT fabricate fake data visuals, and sync any AI-generated schematic disclosure into `declarations.md`).
6. `suggested_reviewers.md` — structured template fields ONLY (**never invent reviewer names, affiliations, or email addresses**).
7. `SUBMISSION_CHECKLIST.md` — completed item-by-item check mapped to each portal upload slot.

## Step 7E — Regression, Typesetting QA & Post-Export Integrity Gate
1. Run `python .agents/skills/numeric-audit/scripts/numeric_consistency.py` (`.tex`, `.bib` hygiene, `ESM.md` draft leftovers).
2. Run `python .agents/skills/numeric-audit/scripts/submission_qa.py --root . [--forbid-terms "Author,Email,ORCID,Affiliation"] [--abstract-min 150 --abstract-max 250 --body-max 6000]` to verify ALL exported `.docx` / blinded `.docx` / `.bbl` / `.pdf` / `.zip` deliverables (zero stray `\`, `$`, `**`, backticks, `TODO`, dropped metric stars, split corporate authors, blinded leaks, or corrupt archives).
3. Run `python .agents/skills/scipilot-figure-skill/scripts/check_figure.py manuscript/figures/* --min-dpi 300 --strict` (when figures exist) to confirm journal DPI, non-JPEG data-plot format, and TrueType/Type-42 PDF font embedding.
4. Run the dual-track pre-submission typesetting QA gate in **`manuscript-typesetting-qa`**:
   - **LaTeX track**: `audit_latex_build.py --compile` (4-pass build, `0` TeX/BibTeX errors/warnings, `0` undefined refs/citations, `0` `Overfull \hbox > 1.0 pt`, `>= 300 DPI`) + page-by-page PDF visual check.
   - **Word (`.docx`) track**: `polish_docx_academic.py`, `audit_docx_layout.py --strict`, and `export_docx_via_word.ps1` (real `WINWORD.EXE` COM PDF export on Windows) + page-by-page PDF visual check.
   - If any local TeX/Word/Pandoc component is unavailable, clearly state what was not run.
5. Verify **zero unintended changes** to numerical values, equations, and `\cite{...}` keys compared to `submission/backup_pre_format/` (report any intentional trims like Abstract shortening explicitly).
6. Verify Highlights character counts and Abstract/body word counts programmatically.
7. Record the chosen journal, verified URLs, reformatting changes, QA results, and any remaining user actions (`TODO_USER` items like real author names, funding numbers, ethics IDs, suggested reviewers) in `logs/writing_log.md`.
