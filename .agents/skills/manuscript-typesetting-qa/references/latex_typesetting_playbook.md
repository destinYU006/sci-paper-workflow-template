# LaTeX Typesetting & Zero-Defect Build Playbook

Reference companion to [SKILL.md](../SKILL.md) (Track A: Layers L1–L4).

## 1. Defensive Preamble Snippet

Adapt font/class options to match the target journal's official instructions:

```latex
\documentclass[12pt,letterpaper]{article}

\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage[margin=1in]{geometry}
\usepackage[scaled=0.95]{helvet}      % Or mathptmx / newtxtext / lmodern per journal
\usepackage{amsmath,amssymb}
\usepackage{graphicx}
\usepackage{booktabs}
\usepackage{tabularx}
\usepackage{xurl}                      % Breaks arbitrarily long URLs/DOIs cleanly
\usepackage[hidelinks]{hyperref}
\usepackage{microtype}                 % Subtle protrusion/expansion reduces overfull boxes

\setlength{\emergencystretch}{2em}     % Last-resort interword stretch for tight lines
\urlstyle{same}
```

> **URL/Path Rule:** Wrap URLs in `\url{...}` and file/code paths in `\path{...}` (both powered by `xurl`) instead of raw `\texttt{...}` strings, which frequently cause `Overfull \hbox` errors.

## 2. Wide Table Recipes

1. **Preferred — Fluid Column Widths (`tabularx`):** Use `X` columns for narrative cells and `c`/`r`/`l` for short numeric columns.
   ```latex
   \begin{table}[htbp]
   \centering
   \caption{Summary of parameters.}
   \label{tab:params}
   \begin{tabularx}{\textwidth}{l X r r}
   \toprule
   ID & Description & Value & Unit \\
   \midrule
   P1 & Long descriptive label that wraps cleanly inside column & 12.34 & \% \\
   \bottomrule
   \end{tabularx}
   \end{table}
   ```
2. **Decimal Alignment (`siunitx`):** Align numeric columns around decimal points and `±` uncertainties without manual spacing hacks.
3. **Controlled Fallback (`\resizebox`):** When a dense multi-column numeric table cannot wrap meaningfully, scale it strictly to `\textwidth`:
   ```latex
   \resizebox{\textwidth}{!}{%
     \begin{tabular}{lccccccc}
     ...
     \end{tabular}%
   }
   ```
   **Legibility guard:** Visually inspect the rendered PDF at `high` resolution; if effective body text shrinks below ~6.5–7 pt, switch the table to `sidewaystable` (`rotating`) or split it into Panels A/B.
4. **Academic Footnotes:** Use lowercase superscripts (`^{\mathrm{a}}`, `^{\mathrm{b}}`) inside the `tabular` or `threeparttable`, with no vertical rules (`|`).

## 3. Equation Overflow Patterns

- **Never cram long formulas inline.** If an inline `$...$` expression exceeds ~25–35 characters or triggers `Overfull \hbox`, promote it to display math:
  ```latex
  \begin{equation}
  \begin{aligned}
    u_c^2(y) &= \sum_{i=1}^{N} \left(\frac{\partial f}{\partial x_i}\right)^2 u^2(x_i) \\
             &\quad + 2 \sum_{i=1}^{N-1} \sum_{j=i+1}^{N}
               \frac{\partial f}{\partial x_i}\frac{\partial f}{\partial x_j} u(x_i, x_j).
  \end{aligned}
  \end{equation}
  ```
- **Do not span `\left ... \right` across `\\`.** Replace with `\bigl ... \bigr`, `\Bigl ... \Bigr`, or insert `\right.` / `\left.` pairs.
- Use `multline` for single unaligned long expressions and `split` inside `equation` to keep a single equation number.

## 4. BibTeX & `.bst` Survival Checklist

1. **CRITICAL — No `@` inside `%` comments.** Classic BibTeX ignores TeX `%` comment semantics outside entries: any line like `% converted @standard -> @techreport` causes BibTeX parse errors! Use plain words (`standard -> techreport`) in header comments.
2. **Classic `.bst` entry types.** Many publisher styles (`unsrt`, `spmpsci`, `elsarticle-num`, `plainnat`) do not define `@standard`. Convert standards to `@techreport` (putting `Standard No.` in `number` and issuing body in `institution`) unless using `biblatex`.
3. **Corporate authors & acronyms.**
   - Double-brace organizations so BibTeX does not invert names: `author = {{U.S. Food and Drug Administration}}`.
   - Brace mixed-case acronyms inside titles: `title = {Evaluation of {GUM} Uncertainty Budgets for {FDA} {RST26CV02.01}}`.
4. **Special characters & ranges.**
   - Escape `%` as `\%` and `&` as `\&` inside fields (except inside raw `url` if handled by `hyperref`).
   - Use en-dashes `--` in page ranges: `pages = {101--115}`.
5. **Deterministic 4-pass order:**
   1. `pdflatex main.tex` (writes `.aux` citation/label keys)
   2. `bibtex main` (resolves `.aux` + `.bib` -> `.bbl`, checks `.blg`)
   3. `pdflatex main.tex` (inserts bibliography + cross-refs)
   4. `pdflatex main.tex` (stabilizes final page numbers & hyperlinks)

## 5. Double-Blind Anonymization Checklist (When Required)

- Strip author names, emails, ORCIDs, affiliations, and grant/ethics numbers identifying the lab from the blinded copy.
- Replace identifying GitHub/Zenodo links with anonymized placeholders (`https://anonymous.4open.science/...` or `[Anonymized for review]`).
- Rewrite first-person self-citations (`our previous study [12]`) to third-person (`Smith et al. [12]`).
- Scrub PDF metadata (`\hypersetup{pdfauthor={}, pdfcreator={}, pdfsubject={}}`).
- Keep unblinded Title Page, Funding, Acknowledgments, and Declarations in a separate upload file.

## 6. Windows Local TeX Notes (`MiKTeX`)

- Default user install bin directory: `%LOCALAPPDATA%\Programs\MiKTeX\miktex\bin\x64`.
- Machine-wide install bin directory: `C:\Program Files\MiKTeX\miktex\bin\x64`.
- Enable silent package auto-install once (`[MPM]AutoInstall=1` via MiKTeX Console or `initexmf`) so missing CTAN `.sty` packages resolve automatically without blocking headless builds.
- Use `xelatex` or `lualatex` instead of `pdflatex` when CJK text (`ctex` / `xeCJK`) or system OpenType fonts are required.
