#!/usr/bin/env python3
r"""Post-export deliverable QA gate for SCI submission packages.

Inspects exported .docx (incl. blinded copies), .bbl, .pdf, and .zip files
for conversion artifacts that .tex-only audits miss:
  - Stray backslashes (\), raw non-currency $, raw **, raw backticks, TODO/TBD/XXX
  - Dropped metric stars (e.g., 'LSA < LSA' instead of 'LSA* < LSA')
  - Split corporate BibTeX authors (e.g., 'U.S. Food, Drug')
  - Native Word OMML equation count (<m:oMathPara>)
  - Abstract & body word counts vs optional journal limits
  - Blinded-copy author-identifier leaks (--forbid-terms)
  - .bbl missing-entry / raw-$ checks
  - .pdf valid '%PDF-' header & non-trivial size
  - .zip CRC integrity (zipfile.testzip() is None)

Uses python-docx when available and falls back to stdlib XML parsing if absent.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
NS = {"w": W_NS, "m": M_NS}

DROPPED_STAR_RE = re.compile(r"\b(AWSS|MWSS|LSA)\s*[<>]\s*\1\b")
SPLIT_CORP_RE = re.compile(r"\b(?:U\.S\.\s*Food,\s*Drug|World\s*Health,\s*Organization)\b", re.IGNORECASE)
TODO_RE = re.compile(r"(TODO_EVIDENCE|\bTODO\b|\bTBD\b|\bXXX\b)")
RAW_DOLLAR_RE = re.compile(r"\$(?!\d)")  # Allow currency like "$0 APC" or "$1500"


def _extract_docx_stdlib(path: Path) -> tuple[list[str], list[str], int, list[tuple[str, str]]]:
    """Return (paragraph_texts, table_cell_texts, omml_count, [(style_name, text), ...])."""
    with zipfile.ZipFile(path, "r") as zf:
        xml_bytes = zf.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    omml_count = len(root.findall(f".//{{{M_NS}}}oMathPara"))
    body = root.find(f"{{{W_NS}}}body")
    paras: list[str] = []
    cells: list[str] = []
    styled_paras: list[tuple[str, str]] = []
    if body is None:
        return paras, cells, omml_count, styled_paras

    for child in body:
        tag = child.tag.split("}")[-1]
        if tag == "p":
            txt = "".join(t.text or "" for t in child.iter() if t.tag in (f"{{{W_NS}}}t", f"{{{M_NS}}}t"))
            p_style = ""
            ppr = child.find(f"{{{W_NS}}}pPr")
            if ppr is not None:
                ps = ppr.find(f"{{{W_NS}}}pStyle")
                if ps is not None:
                    p_style = ps.attrib.get(f"{{{W_NS}}}val", "")
            paras.append(txt)
            styled_paras.append((p_style, txt))
        elif tag == "tbl":
            for tc in child.findall(f".//{{{W_NS}}}tc"):
                ctext = " ".join(
                    "".join(t.text or "" for t in p.iter() if t.tag in (f"{{{W_NS}}}t", f"{{{M_NS}}}t"))
                    for p in tc.findall(f".//{{{W_NS}}}p")
                ).strip()
                cells.append(ctext)
    return paras, cells, omml_count, styled_paras


def extract_docx(path: Path) -> tuple[list[str], list[str], int, list[tuple[str, str]]]:
    try:
        from docx import Document  # type: ignore
    except ImportError:
        return _extract_docx_stdlib(path)

    doc = Document(str(path))
    paras: list[str] = []
    styled: list[tuple[str, str]] = []
    for p in doc.paragraphs:
        txt = "".join(p._p.xpath(".//w:t/text() | .//m:t/text()"))
        style_name = p.style.name if p.style else ""
        paras.append(txt)
        styled.append((style_name, txt))
    cells = [c.text for tbl in doc.tables for row in tbl.rows for c in row.cells]
    omml_count = len(doc._element.body.xpath(".//m:oMathPara"))
    return paras, cells, omml_count, styled


def count_main_docx_words(styled_paras: list[tuple[str, str]]) -> dict[str, int]:
    in_abs = False
    abs_incl = 0
    abs_excl = 0
    total_excl = 0
    for style, raw in styled_paras:
        t = raw.strip()
        if not t:
            continue
        is_h1 = style.lower().startswith("heading 1") or style.lower() == "heading1"
        if is_h1:
            if t == "Abstract":
                in_abs = True
            elif in_abs:
                in_abs = False
            total_excl += len(t.split())
            continue
        if in_abs and not t.startswith("Keywords:"):
            abs_incl += len(t.split())
            t_no_lbl = re.sub(r"^(Purpose|Methods|Results|Conclusions|Background|Objective):\s*", "", t)
            abs_excl += len(t_no_lbl.split())
        if (
            t.startswith("Fig. ")
            or t.startswith("Figure ")
            or t.startswith("Table ")
            or re.match(r"^[a-d]\s", t)
            or t.startswith("Note:")
        ):
            continue
        total_excl += len(t.split())
    return {
        "abstract_incl_labels": abs_incl,
        "abstract_excl_labels": abs_excl,
        "total_excl_tables_figs": total_excl,
    }


def check_docx_file(
    path: Path,
    root: Path,
    is_blinded: bool,
    forbid_terms: list[str],
    abstract_min: int | None,
    abstract_max: int | None,
    body_max: int | None,
) -> tuple[dict[str, object], list[str]]:
    paras, cells, omml, styled = extract_docx(path)
    items = paras + cells
    issues: list[str] = []
    rel = path.relative_to(root).as_posix()

    bs = [s for s in items if "\\" in s]
    raw_dl = [s for s in items if RAW_DOLLAR_RE.search(s)]
    stars = [s for s in items if "**" in s]
    ticks = [s for s in items if "`" in s]
    todos = [s for s in items if TODO_RE.search(s)]
    dropped = [s for s in items if DROPPED_STAR_RE.search(s)]
    split_corp = [s for s in items if SPLIT_CORP_RE.search(s)]

    for lbl, hits in [
        ("backslash", bs),
        ("non_currency_dollar", raw_dl),
        ("markdown_bold", stars),
        ("backtick", ticks),
        ("TODO/TBD/XXX", todos),
        ("dropped_metric_star", dropped),
        ("split_corporate_author", split_corp),
    ]:
        if hits:
            issues.append(f"{rel}: {lbl}={len(hits)} (sample: {hits[0][:100]!r})")

    leaks: dict[str, int] = {}
    if is_blinded and forbid_terms:
        for term in forbid_terms:
            cnt = sum(1 for s in items if term.lower() in s.lower())
            leaks[term] = cnt
            if cnt > 0:
                issues.append(f"{rel}: blinded_leak[{term}]={cnt}")

    words = None
    is_main_ms = (
        not is_blinded
        and ("main_manuscript" in path.name.lower() or path.name.lower() == "manuscript_preview.docx")
    )
    if is_main_ms:
        words = count_main_docx_words(styled)
        if words["abstract_incl_labels"] > 0:
            if abstract_min is not None and words["abstract_incl_labels"] < abstract_min:
                issues.append(
                    f"{rel}: abstract_incl_labels={words['abstract_incl_labels']} < {abstract_min}"
                )
            if abstract_max is not None and words["abstract_incl_labels"] > abstract_max:
                issues.append(
                    f"{rel}: abstract_incl_labels={words['abstract_incl_labels']} > {abstract_max}"
                )
        if body_max is not None and words["total_excl_tables_figs"] > body_max:
            issues.append(f"{rel}: total_excl_tables_figs={words['total_excl_tables_figs']} > {body_max}")

    info: dict[str, object] = {
        "file": rel,
        "omml_equations": omml,
        "backslash": len(bs),
        "non_currency_dollar": len(raw_dl),
        "markdown_bold": len(stars),
        "backtick": len(ticks),
        "todos": len(todos),
        "dropped_metric_star": len(dropped),
        "split_corporate_author": len(split_corp),
    }
    if is_blinded:
        info["blinded_leaks"] = leaks
    if words is not None:
        info["word_counts"] = words
    return info, issues


def discover_targets(root: Path) -> tuple[list[Path], list[Path], list[Path], list[Path]]:
    docx_files: list[Path] = []
    for pat in [
        "manuscript/*.docx",
        "submission/package/*.docx",
        "submission/package/manuscript_blinded/*.docx",
    ]:
        docx_files.extend(sorted(root.glob(pat)))
    bbl_files = sorted(root.glob("submission/package/*.bbl"))
    pdf_files = sorted(root.glob("submission/package/*.pdf"))
    zip_files = sorted(
        list(root.glob("manuscript/*.zip"))
        + list(root.glob("submission/package/*.zip"))
        + [p for p in root.glob("*.zip") if p.name != "sci-paper-workflow-template.zip"]
    )
    # Deduplicate preserving order
    def uniq(seq: list[Path]) -> list[Path]:
        seen: set[Path] = set()
        out: list[Path] = []
        for p in seq:
            rp = p.resolve()
            if rp not in seen and p.is_file():
                seen.add(rp)
                out.append(p)
        return out

    return uniq(docx_files), uniq(bbl_files), uniq(pdf_files), uniq(zip_files)


def main() -> int:
    parser = argparse.ArgumentParser(description="Post-export deliverable QA check.")
    parser.add_argument("--root", default=".", help="Project root directory.")
    parser.add_argument("--forbid-terms", default="", help="Comma-separated author identifiers forbidden in blinded .docx.")
    parser.add_argument("--abstract-min", type=int, default=None, help="Minimum Abstract word count (optional).")
    parser.add_argument("--abstract-max", type=int, default=None, help="Maximum Abstract word count (optional).")
    parser.add_argument("--body-max", type=int, default=None, help="Maximum total excl. tables/figures word count (optional).")
    parser.add_argument("--json", dest="json_out", default="", help="Optional JSON report path.")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    forbid_terms = [t.strip() for t in args.forbid_terms.split(",") if t.strip()]
    docx_files, bbl_files, pdf_files, zip_files = discover_targets(root)

    failures: list[str] = []
    docx_reports: list[dict[str, object]] = []
    bbl_reports: list[dict[str, object]] = []
    pdf_reports: list[dict[str, object]] = []
    zip_reports: list[dict[str, object]] = []

    print(
        f"=== Post-Export Submission QA "
        f"(docx={len(docx_files)}, bbl={len(bbl_files)}, pdf={len(pdf_files)}, zip={len(zip_files)}) ==="
    )

    if not any([docx_files, bbl_files, pdf_files, zip_files]):
        print("[INFO] No exported submission deliverables (.docx/.bbl/.pdf/.zip) found yet. Skipping.")
        print("=== Result: PASS (failures: 0) ===")
        return 0

    for df in docx_files:
        is_blinded = "blinded" in df.name.lower() or "blinded" in df.parent.name.lower()
        info, iss = check_docx_file(
            df, root, is_blinded, forbid_terms, args.abstract_min, args.abstract_max, args.body_max
        )
        docx_reports.append(info)
        failures.extend(iss)
        wc = info.get("word_counts")
        wc_str = (
            f" | abs={wc['abstract_incl_labels']}({wc['abstract_excl_labels']}) total={wc['total_excl_tables_figs']}"
            if isinstance(wc, dict)
            else ""
        )
        status = "FAIL" if iss else "OK"
        print(f"[{status}] DOCX {info['file']} (omml={info['omml_equations']}{wc_str})")

    for bf in bbl_files:
        rel = bf.relative_to(root).as_posix()
        txt = bf.read_text(encoding="utf-8", errors="replace")
        miss = "[Missing BibTeX entry" in txt
        raw_dl = bool(RAW_DOLLAR_RE.search(txt))
        split_c = bool(SPLIT_CORP_RE.search(txt))
        iss_here = []
        if miss:
            iss_here.append("missing_bibtex_entry")
        if raw_dl:
            iss_here.append("raw_dollar")
        if split_c:
            iss_here.append("split_corporate_author")
        for tag in iss_here:
            failures.append(f"{rel}: {tag}")
        bbl_reports.append({"file": rel, "issues": iss_here})
        print(f"[{'FAIL' if iss_here else 'OK'}] BBL  {rel}" + (f" ({', '.join(iss_here)})" if iss_here else ""))

    for pf in pdf_files:
        rel = pf.relative_to(root).as_posix()
        sz = pf.stat().st_size
        hdr = pf.read_bytes()[:5] if sz >= 5 else b""
        ok = (hdr == b"%PDF-") and (sz > 1024)
        if not ok:
            failures.append(f"{rel}: invalid PDF (hdr={hdr!r}, size={sz})")
        pdf_reports.append({"file": rel, "size": sz, "valid_header": hdr == b"%PDF-"})
        print(f"[{'OK' if ok else 'FAIL'}] PDF  {rel} ({sz:,} B)")

    for zf_path in zip_files:
        rel = zf_path.relative_to(root).as_posix()
        try:
            with zipfile.ZipFile(zf_path, "r") as zf:
                n_files = len(zf.namelist())
                bad = zf.testzip()
        except zipfile.BadZipFile as exc:
            n_files, bad = 0, str(exc)
        ok = bad is None
        if not ok:
            failures.append(f"{rel}: corrupt zip entry {bad!r}")
        zip_reports.append({"file": rel, "files": n_files, "testzip": bad})
        print(f"[{'OK' if ok else 'FAIL'}] ZIP  {rel} ({n_files} files, testzip={bad})")

    if failures:
        print(f"\nDetected {len(failures)} post-export QA failure(s):")
        for f in failures:
            print(f"  - {f}")

    report = {
        "root": str(root),
        "docx": docx_reports,
        "bbl": bbl_reports,
        "pdf": pdf_reports,
        "zip": zip_reports,
        "failures": failures,
    }
    if args.json_out:
        out_p = Path(args.json_out)
        if not out_p.is_absolute():
            out_p = root / out_p
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"=== Result: {'FAIL' if failures else 'PASS'} (failures: {len(failures)}) ===")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
