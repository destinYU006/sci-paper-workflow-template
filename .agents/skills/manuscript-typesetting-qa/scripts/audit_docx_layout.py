#!/usr/bin/env python3
"""Static XML/DOM layout, pagination, DPI, math, and leak-token auditor for .docx files."""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from docx import Document


NS = {
    "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    "wp": "http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing",
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "pic": "http://schemas.openxmlformats.org/drawingml/2006/picture",
    "v": "urn:schemas-microsoft-com:vml",
    "m": "http://schemas.openxmlformats.org/officeDocument/2006/math",
    "rel": "http://schemas.openxmlformats.org/package/2006/relationships",
}

LEAK_PATTERNS = [
    (r"\\cite[pt]?\s*\{", "Raw LaTeX \\cite"),
    (r"\\(?:eq)?ref\s*\{", "Raw LaTeX \\ref/\\eqref"),
    (r"\\begin\s*\{", "Raw LaTeX \\begin{"),
    (r"\\section\*?\s*\{", "Raw LaTeX \\section{"),
    (r"\$\$", "Raw Markdown/LaTeX $$"),
    (r"%\s*TODO", "Raw % TODO marker"),
    (r"\bTODO_EVIDENCE\b", "Unresolved TODO_EVIDENCE"),
    (r"\bTODO_USER\b", "Unresolved TODO_USER"),
    (r"Error!\s*Reference source not found", "Broken Word cross-reference field"),
    (r"Error!\s*Bookmark not defined", "Broken Word bookmark field"),
]

FIG_CAP_RE = re.compile(r"^\s*(?:Fig\.|Figure)\s+(\d+)\b", re.IGNORECASE)
TAB_CAP_RE = re.compile(r"^\s*Table\s+(\d+)\b", re.IGNORECASE)


def image_pixel_dims(data: bytes, ext: str) -> Tuple[Optional[int], Optional[int]]:
    ext = ext.lower()
    if ext == ".png" and len(data) >= 24 and data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if ext in (".jpg", ".jpeg") and len(data) >= 4 and data[:2] == b"\xff\xd8":
        pos = 2
        while pos + 4 <= len(data):
            if data[pos] != 0xFF:
                pos += 1
                continue
            while pos < len(data) and data[pos] == 0xFF:
                pos += 1
            if pos >= len(data):
                break
            marker = data[pos]
            pos += 1
            if marker in (0xD8, 0xD9):
                continue
            if pos + 2 > len(data):
                break
            seg_len = struct.unpack(">H", data[pos : pos + 2])[0]
            if marker in (0xC0, 0xC1, 0xC2) and seg_len >= 7 and pos + 7 <= len(data):
                h, w = struct.unpack(">HH", data[pos + 3 : pos + 7])
                return w, h
            pos += seg_len
    try:
        import io
        from PIL import Image  # type: ignore

        with Image.open(io.BytesIO(data)) as im:
            return im.size
    except Exception:
        return None, None


def check_sequential(nums: List[int], label: str) -> List[str]:
    issues: List[str] = []
    if not nums:
        return issues
    expected = list(range(1, len(nums) + 1))
    if nums != expected:
        issues.append(f"Non-sequential {label} caption numbering: found {nums}, expected {expected}")
    return issues


def audit_docx(docx_path: Path, min_dpi: int, strict: bool) -> Dict[str, object]:
    hard_errors: List[str] = []
    warnings: List[str] = []

    with zipfile.ZipFile(docx_path, "r") as zf:
        doc_xml_bytes = zf.read("word/document.xml")
        rels_map: Dict[str, str] = {}
        if "word/_rels/document.xml.rels" in zf.namelist():
            rels_root = ET.fromstring(zf.read("word/_rels/document.xml.rels"))
            for rel in rels_root.findall("rel:Relationship", NS):
                rid = rel.attrib.get("Id")
                target = rel.attrib.get("Target")
                if rid and target:
                    rels_map[rid] = target

        root = ET.fromstring(doc_xml_bytes)

        # Floating elements check (hard fail)
        anchors = root.findall(".//wp:anchor", NS)
        textboxes = root.findall(".//v:textbox", NS)
        if anchors:
            hard_errors.append(f"Found {len(anchors)} floating wp:anchor drawing(s); use wp:inline.")
        if textboxes:
            hard_errors.append(f"Found {len(textboxes)} floating v:textbox shape(s).")

        # Native OMML math count
        omath_inline = len(root.findall(".//m:oMath", NS))
        omath_para = len(root.findall(".//m:oMathPara", NS))

        # Inline images and effective rendered DPI
        inline_count = 0
        for inline in root.findall(".//wp:inline", NS):
            inline_count += 1
            ext_el = inline.find("wp:extent", NS)
            blip = inline.find(".//a:blip", NS)
            if ext_el is None or blip is None:
                continue
            cx = int(ext_el.attrib.get("cx", "0"))
            cy = int(ext_el.attrib.get("cy", "0"))
            rid = blip.attrib.get(f"{{{NS['r']}}}embed")
            if not rid or rid not in rels_map:
                continue
            target = rels_map[rid].lstrip("/")
            media_path = target if target.startswith("word/") else f"word/{target}"
            if media_path not in zf.namelist():
                hard_errors.append(f"Embedded media target missing in archive: {media_path}")
                continue
            suffix = Path(media_path).suffix.lower()
            if suffix in (".emf", ".wmf", ".svg"):
                continue
            data = zf.read(media_path)
            w_px, h_px = image_pixel_dims(data, suffix)
            if w_px and h_px and cx > 0 and cy > 0:
                eff_dpi_x = w_px / (cx / 914400.0)
                eff_dpi_y = h_px / (cy / 914400.0)
                eff_dpi = min(eff_dpi_x, eff_dpi_y)
                if eff_dpi < min_dpi:
                    warnings.append(
                        f"Inline figure {Path(media_path).name} effective DPI {eff_dpi:.1f} < {min_dpi} "
                        f"({w_px}x{h_px} px at {cx/914400.0:.2f}x{cy/914400.0:.2f} in)"
                    )

        # Table XML checks (cantSplit, tblHeader)
        tables_xml = root.findall(".//w:tbl", NS)
        rows_missing_cantsplit = 0
        multirow_missing_header = 0
        for t_idx, tbl in enumerate(tables_xml, start=1):
            trs = tbl.findall("w:tr", NS)
            for tr in trs:
                trpr = tr.find("w:trPr", NS)
                if trpr is None or trpr.find("w:cantSplit", NS) is None:
                    rows_missing_cantsplit += 1
            if len(trs) > 1:
                trpr0 = trs[0].find("w:trPr", NS)
                if trpr0 is None or trpr0.find("w:tblHeader", NS) is None:
                    multirow_missing_header += 1
                    warnings.append(f"Table {t_idx} has {len(trs)} rows but row 0 lacks w:tblHeader.")
        if rows_missing_cantsplit:
            warnings.append(f"{rows_missing_cantsplit} table row(s) lack w:cantSplit.")

    # python-docx semantic checks
    doc = Document(str(docx_path))

    # Uniform section page size + printable width
    page_sizes = set()
    printable_dxa = 9360
    for s_idx, sec in enumerate(doc.sections, start=1):
        pw = int(round(sec.page_width.twips)) if sec.page_width else 0
        ph = int(round(sec.page_height.twips)) if sec.page_height else 0
        lm = int(round(sec.left_margin.twips)) if sec.left_margin else 0
        rm = int(round(sec.right_margin.twips)) if sec.right_margin else 0
        page_sizes.add((round(pw / 10), round(ph / 10)))
        sec_print = pw - lm - rm
        if s_idx == 1 or sec_print < printable_dxa:
            printable_dxa = sec_print
    if len(page_sizes) > 1:
        hard_errors.append(f"Mixed section paper sizes detected (in 10-twip bins): {sorted(page_sizes)}")

    # Table width check (+4 pt = +80 twips tolerance)
    tol_dxa = 80
    for t_idx, tbl in enumerate(doc.tables, start=1):
        tbl_el = tbl._tbl
        tblpr = tbl_el.find(f"{{{NS['w']}}}tblPr")
        width_dxa = None
        if tblpr is not None:
            tblw = tblpr.find(f"{{{NS['w']}}}tblW")
            if tblw is not None and tblw.attrib.get(f"{{{NS['w']}}}type") == "dxa":
                val = tblw.attrib.get(f"{{{NS['w']}}}w", "")
                if val.isdigit():
                    width_dxa = int(val)
        if width_dxa is None:
            tblgrid = tbl_el.find(f"{{{NS['w']}}}tblGrid")
            if tblgrid is not None:
                cols = [
                    int(gc.attrib[f"{{{NS['w']}}}w"])
                    for gc in tblgrid.findall(f"{{{NS['w']}}}gridCol")
                    if gc.attrib.get(f"{{{NS['w']}}}w", "").isdigit()
                ]
                if cols:
                    width_dxa = sum(cols)
        if width_dxa is not None and width_dxa > printable_dxa + tol_dxa:
            hard_errors.append(
                f"Table {t_idx} width ({width_dxa/1440.0:.2f} in) exceeds printable width "
                f"({printable_dxa/1440.0:.2f} in + 4 pt tolerance)."
            )

    # Headings keep_with_next + leak tokens + caption numbering
    fig_nums: List[int] = []
    tab_nums: List[int] = []
    all_texts: List[str] = []

    for p in doc.paragraphs:
        txt = p.text or ""
        all_texts.append(txt)
        style_name = (p.style.name or "").strip() if p.style else ""
        if style_name in ("Heading 1", "Heading 2", "Heading 3") and txt.strip():
            # Check explicit or inherited style keep_with_next
            p_kwn = p.paragraph_format.keep_with_next
            s_kwn = p.style.paragraph_format.keep_with_next if p.style else None
            if not (p_kwn is True or (p_kwn is None and s_kwn is True)):
                warnings.append(f"{style_name} missing keep_with_next: '{txt.strip()[:60]}'")

        mf = FIG_CAP_RE.match(txt)
        if mf:
            fig_nums.append(int(mf.group(1)))
        mt = TAB_CAP_RE.match(txt)
        if mt:
            tab_nums.append(int(mt.group(1)))

    # Also scan table cell text for leaked tokens
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                all_texts.append(cell.text or "")

    full_text = "\n".join(all_texts)
    for pattern, label in LEAK_PATTERNS:
        hits = re.findall(pattern, full_text)
        if hits:
            hard_errors.append(f"{label}: {len(hits)} hit(s) detected.")

    warnings.extend(check_sequential(fig_nums, "Fig."))
    warnings.extend(check_sequential(tab_nums, "Table"))

    failed = bool(hard_errors) or (strict and bool(warnings))
    return {
        "status": "FAIL" if failed else "PASS",
        "strict": strict,
        "docx_file": str(docx_path),
        "paragraph_count": len(doc.paragraphs),
        "table_count": len(doc.tables),
        "inline_figure_count": inline_count,
        "omml_inline_math_count": omath_inline,
        "omml_display_math_count": omath_para,
        "printable_width_in": round(printable_dxa / 1440.0, 3),
        "hard_error_count": len(hard_errors),
        "warning_count": len(warnings),
        "hard_errors": hard_errors,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit .docx XML layout, pagination, DPI, and leak tokens.")
    parser.add_argument("docx_file", help="Path to .docx file")
    parser.add_argument("--strict", action="store_true", help="Promote style/pagination warnings to failures")
    parser.add_argument("--min-dpi", type=int, default=300, help="Minimum effective DPI (default: 300)")
    parser.add_argument("--json", dest="json_out", help="Optional JSON output path")
    args = parser.parse_args()

    path = Path(args.docx_file).resolve()
    if not path.is_file():
        print(f"[ERROR] DOCX file not found: {path}", file=sys.stderr)
        return 1

    report = audit_docx(path, args.min_dpi, args.strict)
    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"DOCX QA Status: {report['status']} (strict={args.strict})")
    print(f"  File         : {path}")
    print(
        f"  Structure    : {report['paragraph_count']} paragraphs | {report['table_count']} tables | "
        f"{report['inline_figure_count']} inline figs | printable {report['printable_width_in']} in"
    )
    print(
        f"  Native OMML  : {report['omml_inline_math_count']} inline m:oMath | "
        f"{report['omml_display_math_count']} display m:oMathPara"
    )
    print(f"  Hard Errors  : {report['hard_error_count']} | Warnings: {report['warning_count']}")
    for e in report["hard_errors"]:  # type: ignore[union-attr]
        print(f"  [FAIL] {e}")
    for w in report["warnings"]:  # type: ignore[union-attr]
        tag = "[FAIL-STRICT]" if args.strict else "[WARN]"
        print(f"  {tag} {w}")

    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
