#!/usr/bin/env python3
"""Project-agnostic single-file Markdown review bundle builder for cross-model audits.

Packages the complete manuscript (rendered .docx text if present + verbatim .tex + .bbl + ESM),
extracted ledgers, references.bib, non-archive CSV datasets, Python analysis/audit scripts,
prior review/rebuttal records, submission docs, and writing_log.md into one Markdown file with
collision-safe CommonMark code fences and an indexed Table of Contents.
"""

from __future__ import annotations

import argparse
import re
import xml.etree.ElementTree as ET
import zipfile
from datetime import datetime
from pathlib import Path

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"


def read_utf8(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")


def safe_fence(content: str, min_ticks: int = 3) -> str:
    runs = [len(m.group(0)) for m in re.finditer(r"`+", content)]
    return "`" * max(min_ticks, (max(runs) + 1) if runs else min_ticks)


def fenced(content: str, lang: str = "", min_ticks: int = 3) -> str:
    f = safe_fence(content, min_ticks=min_ticks)
    return f"{f}{lang}\n{content.rstrip(chr(10))}\n{f}\n"


def csv_meta(content: str) -> str:
    lines = [ln for ln in content.splitlines() if ln.strip()]
    if not lines:
        return "0 rows, 0 cols"
    return f"{max(0, len(lines) - 1)} rows, ~{len(lines[0].split(','))} cols"


def render_docx_to_md(docx_path: Path) -> str:
    try:
        from docx import Document  # type: ignore
        from docx.oxml.table import CT_Tbl  # type: ignore
        from docx.oxml.text.paragraph import CT_P  # type: ignore
        from docx.table import Table  # type: ignore
        from docx.text.paragraph import Paragraph  # type: ignore

        doc = Document(str(docx_path))
        out: list[str] = []
        for child in doc.element.body.iterchildren():
            if isinstance(child, CT_P):
                p = Paragraph(child, doc)
                txt = "".join(p._p.xpath(".//w:t/text() | .//m:t/text()")).strip()
                if not txt:
                    continue
                style = p.style.name if p.style else ""
                if style in ("Title", "Heading 0"):
                    out.append(f"# {txt}\n")
                elif style.startswith("Heading 1"):
                    out.append(f"#### {txt}\n")
                elif style.startswith("Heading 2"):
                    out.append(f"##### {txt}\n")
                elif style.startswith("Heading 3"):
                    out.append(f"###### {txt}\n")
                else:
                    out.append(f"{txt}\n")
            elif isinstance(child, CT_Tbl):
                t = Table(child, doc)
                rows = [[c.text.replace("\n", " ").replace("|", "\\|").strip() for c in r.cells] for r in t.rows]
                if not rows:
                    continue
                ncols = max(len(r) for r in rows)
                norm = [r + [""] * (ncols - len(r)) for r in rows]
                out.append("| " + " | ".join(norm[0]) + " |")
                out.append("| " + " | ".join(["---"] * ncols) + " |")
                for r in norm[1:]:
                    out.append("| " + " | ".join(r) + " |")
                out.append("")
        return "\n".join(out)
    except ImportError:
        # Stdlib XML fallback
        with zipfile.ZipFile(docx_path, "r") as zf:
            root = ET.fromstring(zf.read("word/document.xml"))
        body = root.find(f"{{{W_NS}}}body")
        out = []
        if body is None:
            return ""
        for child in body:
            tag = child.tag.split("}")[-1]
            if tag == "p":
                txt = "".join(t.text or "" for t in child.iter() if t.tag in (f"{{{W_NS}}}t", f"{{{M_NS}}}t")).strip()
                if txt:
                    out.append(txt + "\n")
            elif tag == "tbl":
                rows = []
                for tr in child.findall(f"{{{W_NS}}}tr"):
                    cells = []
                    for tc in tr.findall(f"{{{W_NS}}}tc"):
                        ct = " ".join(
                            "".join(t.text or "" for t in p.iter() if t.tag in (f"{{{W_NS}}}t", f"{{{M_NS}}}t"))
                            for p in tc.findall(f"{{{W_NS}}}p")
                        ).replace("|", "\\|").strip()
                        cells.append(ct)
                    if cells:
                        rows.append(cells)
                if rows:
                    ncols = max(len(r) for r in rows)
                    norm = [r + [""] * (ncols - len(r)) for r in rows]
                    out.append("| " + " | ".join(norm[0]) + " |")
                    out.append("| " + " | ".join(["---"] * ncols) + " |")
                    for r in norm[1:]:
                        out.append("| " + " | ".join(r) + " |")
                    out.append("")
        return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description="Build complete cross-model Markdown review bundle.")
    parser.add_argument("--root", default=".", help="Project root directory.")
    parser.add_argument("--out", default="", help="Output Markdown path (default: <root>/Complete_Review_Bundle.md).")
    parser.add_argument("--include-archive", action="store_true", help="Include inputs/data/**/archive/*.csv.")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    out_path = Path(args.out) if args.out else root / "Complete_Review_Bundle.md"
    if not out_path.is_absolute():
        out_path = root / out_path

    toc: list[tuple[str, str, int, int, str]] = []
    body: list[str] = []

    def add_file(sec: str, p: Path, lang: str, note: str = "", min_ticks: int = 3) -> None:
        if not p.is_file():
            return
        rel = p.relative_to(root).as_posix()
        txt = read_utf8(p)
        n_lines = txt.count("\n") + (1 if txt and not txt.endswith("\n") else 0)
        extra = csv_meta(txt) if lang == "csv" else note
        toc.append((sec, rel, n_lines, len(txt), extra))
        hdr = f"### File: `{rel}` ({n_lines} lines, {len(txt):,} chars" + (f" — {extra}" if extra else "") + ")\n\n"
        body.append(hdr + fenced(txt, lang=lang, min_ticks=min_ticks) + "\n")

    # Section 1: Manuscript & ESM
    body.append("## Section 1 — Complete Manuscript & Supplementary Information\n\n")
    main_docx = None
    pkg_mains = sorted(
        p for p in root.glob("submission/package/Main_Manuscript_*.docx") if "blinded" not in p.name.lower()
    )
    if pkg_mains:
        main_docx = pkg_mains[0]
    elif (root / "manuscript" / "manuscript_preview.docx").is_file():
        main_docx = root / "manuscript" / "manuscript_preview.docx"
    if main_docx is not None:
        rendered = render_docx_to_md(main_docx)
        rel_d = main_docx.relative_to(root).as_posix()
        toc.append(("1.1 Rendered Manuscript", rel_d, rendered.count("\n") + 1, len(rendered), "Extracted reading copy"))
        body.append(f"### 1.1 Clean Rendered Manuscript (`{rel_d}`)\n\n{rendered}\n---\n\n")

    add_file("1.2 LaTeX Sources", root / "manuscript" / "main.tex", "latex", "Master LaTeX")
    for tex in sorted((root / "manuscript" / "sections").glob("*.tex")) if (root / "manuscript" / "sections").exists() else []:
        add_file("1.2 LaTeX Sources", tex, "latex")
    for bbl in sorted(root.glob("submission/package/*.bbl")):
        add_file("1.2 Bibliography", bbl, "latex", "Formatted .bbl")
    add_file("1.3 Supplementary", root / "manuscript" / "Electronic_Supplementary_Material.md", "markdown", "ESM", 4)

    # Section 2: Ledgers & Literature
    body.append("---\n\n## Section 2 — Literature, Novelty, Verification & Data Ledger\n\n")
    for md in sorted((root / "extracted").glob("*.md")) if (root / "extracted").exists() else []:
        add_file("2. Ledgers", md, "markdown", "", 4)
    add_file("2. Bibliography", root / "inputs" / "literature" / "references.bib", "bibtex")
    add_file("2. Citation Report", root / "reviews" / "reference_check_report.md", "markdown", "", 4)

    # Section 3: Data CSVs
    body.append("---\n\n## Section 3 — Benchmark & Computed CSV Tables\n\n")
    if (root / "inputs" / "data").exists():
        for csv_p in sorted((root / "inputs" / "data").rglob("*.csv")):
            rel_parts = csv_p.relative_to(root).parts
            if not args.include_archive and "archive" in rel_parts:
                continue
            add_file("3. Data CSVs", csv_p, "csv")

    # Section 4: Python Scripts
    body.append("---\n\n## Section 4 — Reproducibility & Audit Scripts (Python)\n\n")
    if (root / "scripts").exists():
        for py in sorted((root / "scripts").glob("*.py")):
            add_file("4. Scripts", py, "python")
    for audit_py in sorted((root / ".agents" / "skills" / "numeric-audit" / "scripts").glob("*.py")) if (root / ".agents" / "skills" / "numeric-audit" / "scripts").exists() else []:
        add_file("4. Audit Scripts", audit_py, "python")

    # Section 5: Reviews, Responses, Submission Docs & Log
    body.append("---\n\n## Section 5 — Reviews, Responses, Submission Docs & Writing Log\n\n")
    add_file("5. Idea", root / "inputs" / "idea.md", "markdown", "", 4)
    if (root / "reviews").exists():
        add_file("5. Locked Decisions", root / "reviews" / "locked_decisions.md", "markdown", "", 4)
        for md in sorted((root / "reviews").glob("review_round_*.md")) + sorted((root / "reviews").glob("response_*.md")):
            add_file("5. Reviews", md, "markdown", "", 4)
        add_file("5. Submission Review", root / "reviews" / "submission_review.md", "markdown", "", 4)
    for sub_md in [
        root / "submission" / "journal_guidelines.md",
        root / "submission" / "SUBMISSION_CHECKLIST.md",
    ]:
        add_file("5. Submission", sub_md, "markdown", "", 4)
    pkg_dir = root / "submission" / "package"
    if pkg_dir.is_dir():
        for pkg_md in sorted(pkg_dir.glob("*.md")):
            add_file("5. Submission Package", pkg_md, "markdown", "", 4)
    add_file("5. Process Log", root / "logs" / "writing_log.md", "markdown", "", 4)

    prompt_md = read_utf8(root / "reviews" / "CROSS_MODEL_PROMPT.md") if (root / "reviews" / "CROSS_MODEL_PROMPT.md").is_file() else ""
    toc_lines = ["| Section | Embedded Source | Lines | Chars | Notes |", "| :--- | :--- | ---: | ---: | :--- |"]
    for sec, rel, nl, nc, note in toc:
        toc_lines.append(f"| {sec} | `{rel}` | {nl:,} | {nc:,} | {note} |")

    header = (
        f"# Complete Cross-Model Review Bundle\n\n"
        f"- **Generated:** `{datetime.now().strftime('%Y-%m-%d %H:%M')}`\n"
        f"- **Project Root:** `{root.name}`\n"
        f"- **Indexed Files/Sections:** `{len(toc)}`\n"
        f"- **Figures Note:** Binary images (`manuscript/figures/*.png` or `submission/package/figures/*.png`) are NOT embedded; **attach them alongside this `.md` file** for visual inspection.\n\n"
        f"---\n\n## Section 0 — Cross-Model Reviewer Instructions\n\n"
        f"{prompt_md.strip()}\n\n### Embedded File Index\n\n"
        + "\n".join(toc_lines)
        + "\n\n---\n\n"
    )
    full = header + "".join(body)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(full, encoding="utf-8", newline="\n")
    print(f"Wrote {out_path} ({out_path.stat().st_size:,} bytes, {full.count(chr(10)):,} lines, {len(toc)} items)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
