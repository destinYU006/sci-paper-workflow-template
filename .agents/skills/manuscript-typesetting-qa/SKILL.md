---
name: manuscript-typesetting-qa
description: >-
  Enforces zero-defect formatting, layout, and typesetting quality for both
  Microsoft Word (.docx) and LaTeX (.tex / .bib / .pdf) academic and technical
  manuscripts. Use when formatting or reformatting a paper for journal
  submission, building or repairing LaTeX/BibTeX builds, generating editable
  OMML Word (.docx) files from LaTeX or Markdown, enforcing three-line tables
  and pagination controls, checking figure DPI and margins, or performing final
  PDF visual layout QA before submission.
---

# Manuscript Typesetting QA (LaTeX & Word Dual-Track Zero-Defect Pipeline)

Use this skill whenever producing, converting, reformatting, or auditing final submission-ready **LaTeX (`.tex` / `.bib` / `.pdf`)** or **Microsoft Word (`.docx`)** manuscripts.

## Core Iron Laws

1. **Source/XML checks alone never pass.** Every deliverable must pass **all three gates**:
   - Gate 1: Deterministic static / log linting (`audit_latex_build.py` or `audit_docx_layout.py --strict`).
   - Gate 2: Real native engine PDF rendering (`pdflatex`/`xelatex`/`lualatex` for LaTeX; genuine `WINWORD.EXE` COM via `export_docx_via_word.ps1` for Word on Windows).
   - Gate 3: **Page-by-page multimodal visual inspection** (`read_file` with `page_image` on every rendered PDF page).
2. **Zero scientific mutation.** Never alter numbers, statistical bounds, equations, units, or citation meanings while fixing layout. Back up `manuscript/` before reformatting; when inside an SCI paper project, run `numeric_consistency.py` after formatting changes.
3. **Never patch GUI artifacts by hand.** Fix defects in the `.tex` source, `reference-doc.docx` template contract, or `python-docx` post-processor and re-run the pipeline so every build is 100% reproducible.

---

## Track A — LaTeX Zero-Defect Typesetting Pipeline (4 Layers)

See detailed snippets and survival checklists in [latex_typesetting_playbook.md](./references/latex_typesetting_playbook.md).

### Layer L1 — Defensive Preamble & Journal Spec Contract
- Lock paper size, margins (`geometry`), encoding (`utf8` + `T1`), target font family (`helvet`/`times`/`lmodern`), `booktabs`, `graphicx`, `amsmath`, and float placement `[htbp]`.
- Prevent long-URL/path right-margin overflow using `\usepackage{xurl}` + `\path{...}` and `\setlength{\emergencystretch}{2em}`.
- Confirm journal-specific constraints (abstract structure/word limit, section names, caption trailing periods, line numbering, double-blind anonymization) before compiling.

### Layer L2 — Table, Equation & BibTeX Hygiene
- Use `booktabs` (`\toprule`, `\midrule`, `\bottomrule`) with zero vertical rules; wrap wide tables in `tabularx`/`p{}` columns or `\resizebox{\textwidth}{!}{...}` (verify effective font remains legible).
- Promote wide inline `$...$` expressions to display math `\[...\]` or `aligned`/`split`/`multline` so lines never spill past `\textwidth`.
- Protect corporate authors with double braces (`author = {{U.S. Food and Drug Administration}}`) and mixed-case acronyms with braces (`{GUM}`).
- **Never place `@` characters inside `%` comment lines in `.bib` files** (BibTeX parses `@` outside entries even after `%`). Map non-standard `@standard` entries to `@techreport` when using classic `.bst` styles.

### Layer L3 — Deterministic 4-Pass Build & Log Gate
Run [audit_latex_build.py](./scripts/audit_latex_build.py) to compile (`engine -> bibtex -> engine -> engine`) and parse `.tex`, `.bib`, `.log`, `.blg`, and embedded figure DPI:

```powershell
python "<skill_dir>\scripts\audit_latex_build.py" "manuscript\main.tex" --compile --engine pdflatex --max-overfull-pt 1.0 --min-dpi 300
```

Required exit status: **`0`** (`0` TeX `!` errors, `0` BibTeX errors or `Warning--` entries, `0` undefined references/citations, `0` multiply-defined labels, `0` missing font characters, `0` `Overfull \hbox > 1.0 pt`, `0` `Overfull \vbox`, `0` missing or low-DPI figures).

### Layer L4 — Page-by-Page Multimodal PDF Visual Audit
- Inspect **every page** of the compiled PDF using `read_file` with `ContentLayers: ["page_image"]` (batch 10 pages per call at `medium` resolution; re-check dense tables/equations at `high`).
- Check for clipped equations, margin protrusion, orphaned headings, unreadable resized tables, overlapping figure labels, awkward URL breaks, and trailing empty pages.
- Fix root causes in Layer L1/L2 source files and repeat L3–L4 until zero visual defects remain.

---

## Track B — Word (`.docx`) Zero-Defect Typesetting Pipeline (4 Layers)

See Pandoc commands, OpenXML internals, and CJK/English pairing details in [word_typesetting_playbook.md](./references/word_typesetting_playbook.md).

### Layer W1 — Style-Contract `reference-doc.docx` (Zero Direct Formatting)
Generate a locked styles template using [polish_docx_academic.py](./scripts/polish_docx_academic.py) instead of manual toolbar formatting:

```powershell
python "<skill_dir>\scripts\polish_docx_academic.py" --init-reference-doc "reference-doc.docx" --page-size letter --margin-in 1.0 --font "Arial" --east-asia-font "Microsoft YaHei" --font-size 12 --line-spacing 1.5
```

This enforces uniform paper size (`Letter` or `A4`), exact margins, paired Latin + East Asian `w:rFonts`, `widow_control=True`, `keep_with_next=True` and `keep_together=True` on `Heading 1–3`, a `Caption` style, continuous footer `PAGE` field, and zero floating elements.

### Layer W2 — Structured Conversion, Native OMML Math & `python-docx` Post-Processing
1. Convert verified `.tex` or `.md` to `.docx` with `Pandoc` (`--reference-doc`, `--citeproc`, `--bibliography`, `--csl`, `--resource-path`) so **all formulas become native editable Word OMML (`m:oMath`)**, never blurry bitmaps. Strip layout-only LaTeX wrappers like `\resizebox{...}{!}{...}` in a temporary conversion copy (never edit the master `.tex`).
2. Run deterministic post-processing via [polish_docx_academic.py](./scripts/polish_docx_academic.py):

```powershell
python "<skill_dir>\scripts\polish_docx_academic.py" --input "raw.docx" --output "manuscript_polished.docx" --page-size letter --margin-in 1.0 --max-fig-width-in 6.3
```

This enforces:
- Uniform section paper size and margins across every section;
- `Heading 1–3` pagination locks (`keep_with_next`, `keep_together`, `widow_control`);
- Academic three-line (`booktabs`) borders on every table (`1.5 pt` top/bottom, `0.75 pt` header bottom, zero vertical/interior rules), centered alignment, total width locked to printable text width, `w:tblHeader` repeating headers, and `w:cantSplit` preventing row splits;
- `keep_with_next` linking `Table <N>` titles to tables and inline figures (clamped proportionally to `--max-fig-width-in`) to `Fig.`/`Figure` captions;
- Zero-width space (`\u200b`) break opportunities inside long unbroken URL visible text without altering hyperlink target URIs.

### Layer W3 — Static XML/DOM Linter & Real `WINWORD.EXE` Engine PDF Rendering
1. Run [audit_docx_layout.py](./scripts/audit_docx_layout.py) with `--strict`:

```powershell
python "<skill_dir>\scripts\audit_docx_layout.py" "manuscript_polished.docx" --strict --min-dpi 300
```

Hard-fail assertions cover: `0` floating anchors/textboxes (`wp:anchor`, `v:textbox`), `0` leaked LaTeX/Markdown/TODO tokens, `0` broken Word fields, uniform section paper sizes, tables within printable width, headings with `keep_with_next`, table rows with `w:cantSplit`, multi-row tables with `w:tblHeader`, effective embedded DPI `>= 300`, and sequential `Fig.`/`Table` caption numbering.

2. Render through **real Microsoft Word** on Windows via [export_docx_via_word.ps1](./scripts/export_docx_via_word.ps1) (runs `Repaginate()`, `Fields.Update()`, logs exact Word page/word counts, exports PDF via `ExportAsFixedFormat`, and releases COM cleanly with zero orphan `WINWORD.EXE` processes):

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File "<skill_dir>\scripts\export_docx_via_word.ps1" -InputDocx "manuscript_polished.docx" -OutputPdf "manuscript_word_preview.pdf"
```

*(On Linux/macOS without Microsoft Word, `soffice --headless --convert-to pdf` may be used only as an approximate preview fallback; always verify final deliverables in genuine Microsoft Word when available.)*

### Layer W4 — Page-by-Page Multimodal PDF Visual Audit
- Read **every page** of `manuscript_word_preview.pdf` via `read_file` (`ContentLayers: ["page_image"]`).
- Inspect table column proportions, repeating headers on split tables, OMML equation line breaks, figure-caption pairing, header/footer page numbers, and CJK/Latin baseline alignment.
- Fix issues in the conversion copy or `polish_docx_academic.py` parameters, then re-run W2–W4 until zero defects remain.

---

## Format Selection Matrix

| Scenario | Recommended Track | Final Deliverable |
| --- | --- | --- |
| Journal accepts LaTeX (preferred for math-heavy SCI papers) | Track A (L1–L4) | Master `.tex`/`.bib` + `figures/` + compiled `.pdf` |
| Journal requires `.docx` or collaborator reviews in Word | Track B (W1–W4) | Polished OMML `.docx` + Word-rendered preview `.pdf` |
| Submit LaTeX + keep Word backup for reviewers/archive | Track A first (master source), then Track B | Master LaTeX + verified OMML `.docx` |
| Companion portal uploads (`Cover_Letter.docx`, `Title_Page.docx`, `Highlights.docx`, `Declarations.docx`, `Response_to_Reviewers.docx`, `ESM.docx`/`.pdf`) | Track B (W1–W4) or Track A (L1–L4) | Polished companion deliverables passing `submission_qa.py` + visual PDF audit |
| Pure Markdown draft converted for reports/standards | Track B (W1–W4) | Polished `.docx` + Word-rendered preview `.pdf` |

## Completion Criteria Checklist

- [ ] Track A: `audit_latex_build.py` exited `0` and all PDF pages inspected visually.
- [ ] Track B: `audit_docx_layout.py --strict` exited `0`, `export_docx_via_word.ps1` exited `0` with zero new orphan `WINWORD.EXE` processes, and all Word-rendered PDF pages inspected visually.
- [ ] Scientific parity: zero unintended changes to numbers, units, equations, or citations (verified via `numeric_consistency.py` inside SCI paper workflows).
