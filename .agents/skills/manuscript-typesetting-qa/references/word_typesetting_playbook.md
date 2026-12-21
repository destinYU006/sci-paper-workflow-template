# Word (`.docx`) Typesetting & OpenXML QA Playbook

Reference companion to [SKILL.md](../SKILL.md) (Track B: Layers W1–W4).

## 1. Windows Prerequisite Check & Pandoc Setup

Verify components in PowerShell 5.1:

```powershell
# Check Microsoft Word (COM engine)
Get-ItemProperty "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\App Paths\WINWORD.EXE" -ErrorAction SilentlyContinue

# Check python-docx and Pandoc
python -c "import docx; print(docx.__version__)"
pandoc --version
```

If `pandoc` is missing, install cleanly via `winget`:

```powershell
winget install --id JohnMacFarlane.Pandoc --accept-package-agreements --accept-source-agreements
```

*(Genuine Microsoft Word is preferred over LibreOffice/WPS because reviewers and journal production teams render `.docx` files with Word's exact line-breaking, math-kerning, and pagination engine.)*

## 2. Exact `Pandoc` Conversion Commands (Native OMML Math)

Pandoc converts LaTeX `$...$`, `\[...\]`, `\begin{equation}`, and Markdown math directly into **native editable Microsoft Word OMML (`m:oMath` / `m:oMathPara`)** equations — never blurry bitmaps.

### A. LaTeX -> OMML `.docx`

```powershell
pandoc "manuscript_pandoc_clean.tex" `
  -f latex -t docx `
  --reference-doc="reference-doc.docx" `
  --resource-path="manuscript;manuscript\figures" `
  --citeproc `
  --bibliography="inputs\literature\references.bib" `
  --csl="journal-style.csl" `
  -o "raw.docx"
```

### B. Markdown -> OMML `.docx`

```powershell
pandoc "report.md" `
  -f markdown+tex_math_dollars+pipe_tables+table_captions `
  -t docx `
  --reference-doc="reference-doc.docx" `
  --citeproc `
  --bibliography="references.bib" `
  --csl="journal-style.csl" `
  -o "raw.docx"
```

> **Note:** Download official journal `.csl` files from the Zotero Style Repository (`https://www.zotero.org/styles`) when matching exact citation styles (e.g., `springer-basic-brackets.csl`, `vancouver.csl`, `apa.csl`).

## 3. Common Pandoc-to-Word Pitfalls & Deterministic Fixes

| Pitfall | Root Cause | Deterministic Fix |
| --- | --- | --- |
| `\resizebox{\textwidth}{!}{...}` breaks or drops table | Pandoc does not parse layout-only scaling wrappers | Strip `\resizebox{\textwidth}{!}{` ... matching `}` **in a temp copy** of `.tex` before running Pandoc; keep pure `tabular` intact |
| Multi-panel `\subfigure` / `minipage` flattens awkwardly | Complex LaTeX float nesting loses side-by-side grid | Pre-composite panels (a, b, c) into one 600-DPI PNG/PDF figure in Python `matplotlib` |
| `\ref{...}` / `\eqref{...}` renders literal `[fig:1]` | Plain Pandoc lacks LaTeX cross-ref resolver | Use `pandoc-crossref` filter or run a pre-conversion Python pass resolving labels to `Fig. 1`, `Table 2`, `Eq. (3)` |
| Long unbreakable URL pushes right margin wide | Word refuses to break `https://...` strings with no spaces | Insert zero-width space `\u200b` after `/` or `-` inside **visible `w:t` text only** (never mutate hyperlink `r:id` target URIs) — handled automatically by `polish_docx_academic.py` |
| Tables split mid-row or lose headers on page 2+ | Missing `w:cantSplit` / `w:tblHeader` | Automatically injected on every row / row 0 by `polish_docx_academic.py` |
| Floating textboxes jump pages across Word versions | `wp:anchor` or VML `v:textbox` elements | Keep all visuals as `wp:inline`; `audit_docx_layout.py --strict` rejects any `wp:anchor` or `v:textbox` |

## 4. OpenXML Internals Enforced by `polish_docx_academic.py`

### Three-Line Academic Table (`w:tblBorders` + Row-0 Bottom Border)
- Table-level borders inside `w:tblPr`:
  - `w:top`: `val="single" sz="12" space="0" color="000000"` (`1.5 pt`)
  - `w:bottom`: `val="single" sz="12" space="0" color="000000"` (`1.5 pt`)
  - `w:left`, `w:right`, `w:insideH`, `w:insideV`: `val="none"`
- Row-0 cell bottom borders (`w:tcBorders/w:bottom`):
  - `val="single" sz="6" space="0" color="000000"` (`0.75 pt`)
- Non-header cell borders cleared so interior horizontal/vertical rules never appear.

### Schema-Safe Element Ordering
Microsoft Word validates `w:tblPr` and `w:trPr` child element ordering strictly:
- `w:tblPr` order: `tblStyle` → `tblpPr` → `tblOverlap` → `bidiVisual` → `tblStyleRowBandSize` → `tblStyleColBandSize` → `tblW` → `jc` → `tblCellSpacing` → `tblInd` → `tblBorders` → `shd` → `tblLayout` → `tblCellMar` → `tblLook`.
- `w:trPr` order includes: `cantSplit` (prevent row split across pages) and `tblHeader` (repeat header row on continuation pages).

### Width Locking
- Printable text width (`dxa`) = `section.page_width - section.left_margin - section.right_margin` (e.g., `US Letter 8.5 in - 2×1.0 in = 6.5 in = 9360 dxa`).
- Both `w:tblW` (`type="dxa"`), `w:tblGrid/w:gridCol`, and each cell's `w:tcW` are scaled proportionally to sum to printable width so Word renders tables flush to the margins without overflow.

### Pagination Locks
- `Heading 1–3`: `w:keepNext` + `w:keepLines` + `w:widowControl`.
- `Table <N>` caption immediately before a table: `w:keepNext` (never leaves title stranded at bottom of previous page).
- Paragraph containing `wp:inline` figure immediately before `Fig.`/`Figure <N>` caption: `w:keepNext` (never splits graphic from caption).

### Paired Latin + East Asian Fonts (`w:rFonts`)
For bilingual (Chinese + English) Word documents, always pair `w:ascii` / `w:hAnsi` (e.g., `Arial` or `Times New Roman`) with `w:eastAsia` (e.g., `Microsoft YaHei` or `SimSun`) on style definitions so Word never falls back to mismatched default fonts mid-sentence.

## 5. Non-Windows Fallback

When running on Linux/macOS CI without Microsoft Word installed, LibreOffice may provide an approximate visual check:

```bash
soffice --headless --convert-to pdf --outdir ./preview manuscript_polished.docx
```

Document clearly that LibreOffice metrics differ slightly from Microsoft Word (especially for OMML math kerning and East Asian font widths), and run `export_docx_via_word.ps1` on Windows before final submission.
