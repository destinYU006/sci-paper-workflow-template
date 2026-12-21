#!/usr/bin/env python3
"""Create a locked academic reference-doc.docx or post-process a .docx for zero-defect layout."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Optional

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor


# Strict OOXML child ordering inside w:tblPr (ECMA-376)
TBLPR_ORDER = [
    "tblStyle",
    "tblpPr",
    "tblOverlap",
    "bidiVisual",
    "tblStyleRowBandSize",
    "tblStyleColBandSize",
    "tblW",
    "jc",
    "tblCellSpacing",
    "tblInd",
    "tblBorders",
    "shd",
    "tblLayout",
    "tblCellMar",
    "tblLook",
    "tblCaption",
    "tblDescription",
]

URL_RE = re.compile(r"https?://[^\s<>\"']+")
FIG_CAPTION_RE = re.compile(r"^\s*(?:Fig\.|Figure)\s+\d+", re.IGNORECASE)
TABLE_CAPTION_RE = re.compile(r"^\s*Table\s+\d+", re.IGNORECASE)


def page_dims_inches(page_size: str) -> tuple[float, float]:
    if page_size.lower() == "a4":
        return 8.2677, 11.6929
    return 8.5, 11.0


def set_rfonts(rpr: OxmlElement, latin_font: str, east_asia_font: str) -> None:
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:ascii"), latin_font)
    rfonts.set(qn("w:hAnsi"), latin_font)
    rfonts.set(qn("w:cs"), latin_font)
    rfonts.set(qn("w:eastAsia"), east_asia_font)


def insert_tblpr_child(tblpr: OxmlElement, child: OxmlElement) -> None:
    tag_local = child.tag.split("}")[-1]
    existing = tblpr.find(qn(f"w:{tag_local}"))
    if existing is not None:
        tblpr.remove(existing)
    if tag_local not in TBLPR_ORDER:
        tblpr.append(child)
        return
    target_idx = TBLPR_ORDER.index(tag_local)
    for pos, el in enumerate(list(tblpr)):
        el_local = el.tag.split("}")[-1]
        if el_local in TBLPR_ORDER and TBLPR_ORDER.index(el_local) > target_idx:
            tblpr.insert(pos, child)
            return
    tblpr.append(child)


def ensure_trpr_flag(tr: OxmlElement, tag_name: str) -> None:
    trpr = tr.find(qn("w:trPr"))
    if trpr is None:
        trpr = OxmlElement("w:trPr")
        tr.insert(0, trpr)
    if trpr.find(qn(f"w:{tag_name}")) is None:
        trpr.append(OxmlElement(f"w:{tag_name}"))


def add_page_number_field(paragraph) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p = paragraph._p
    # Clear existing runs to stay idempotent
    for child in list(p):
        if child.tag != qn("w:pPr"):
            p.remove(child)
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_sep)
    run._r.append(fld_end)


def configure_styles(
    doc: Document,
    latin_font: str,
    east_asia_font: str,
    font_size_pt: float,
    line_spacing: float,
) -> None:
    # Normal style
    normal = doc.styles["Normal"]
    normal.font.name = latin_font
    normal.font.size = Pt(font_size_pt)
    normal.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
    normal.paragraph_format.line_spacing = line_spacing
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.widow_control = True
    set_rfonts(normal.element.get_or_add_rPr(), latin_font, east_asia_font)

    # Headings 1-3 with strict anti-orphan controls
    heading_specs = [
        ("Heading 1", font_size_pt + 2, 12, 6, True),
        ("Heading 2", font_size_pt + 1, 10, 4, True),
        ("Heading 3", font_size_pt, 8, 3, True),
    ]
    for name, size, sb, sa, bold in heading_specs:
        if name not in doc.styles:
            continue
        st = doc.styles[name]
        st.font.name = latin_font
        st.font.size = Pt(size)
        st.font.bold = bold
        st.font.color.rgb = RGBColor(0x00, 0x00, 0x00)
        st.paragraph_format.space_before = Pt(sb)
        st.paragraph_format.space_after = Pt(sa)
        st.paragraph_format.line_spacing = 1.15
        st.paragraph_format.keep_with_next = True
        st.paragraph_format.keep_together = True
        st.paragraph_format.widow_control = True
        set_rfonts(st.element.get_or_add_rPr(), latin_font, east_asia_font)

    if "Caption" in doc.styles:
        cap = doc.styles["Caption"]
        cap.font.name = latin_font
        cap.font.size = Pt(max(font_size_pt - 1.5, 9.5))
        cap.font.italic = False
        cap.font.color.rgb = RGBColor(0x1F, 0x1F, 0x1F)
        cap.paragraph_format.line_spacing = 1.15
        cap.paragraph_format.space_before = Pt(3)
        cap.paragraph_format.space_after = Pt(8)
        cap.paragraph_format.widow_control = True
        set_rfonts(cap.element.get_or_add_rPr(), latin_font, east_asia_font)


def enforce_sections(doc: Document, page_size: str, margin_in: float) -> int:
    """Apply uniform paper size and margins; return printable text width in twips (dxa)."""
    w_in, h_in = page_dims_inches(page_size)
    for sec in doc.sections:
        sec.page_width = Inches(w_in)
        sec.page_height = Inches(h_in)
        sec.left_margin = Inches(margin_in)
        sec.right_margin = Inches(margin_in)
        sec.top_margin = Inches(margin_in)
        sec.bottom_margin = Inches(margin_in)
        sec.footer_distance = Inches(margin_in * 0.5)
        sec.header_distance = Inches(margin_in * 0.5)
        if not sec.footer.paragraphs:
            sec.footer.add_paragraph()
        if not any("PAGE" in (p._p.xml or "") for p in sec.footer.paragraphs):
            add_page_number_field(sec.footer.paragraphs[0])
    printable_in = w_in - 2.0 * margin_in
    return int(round(printable_in * 1440))


def init_reference_doc(
    out_path: Path,
    page_size: str,
    margin_in: float,
    latin_font: str,
    east_asia_font: str,
    font_size_pt: float,
    line_spacing: float,
) -> None:
    doc = Document()
    configure_styles(doc, latin_font, east_asia_font, font_size_pt, line_spacing)
    enforce_sections(doc, page_size, margin_in)

    # Seed brief example paragraphs so Pandoc inherits every named style cleanly
    p_h1 = doc.add_heading("Section Heading Contract", level=1)
    p_h1.paragraph_format.keep_with_next = True
    p_h1.paragraph_format.keep_together = True
    p_h2 = doc.add_heading("Subsection Heading Contract", level=2)
    p_h2.paragraph_format.keep_with_next = True
    p_h2.paragraph_format.keep_together = True
    doc.add_paragraph("Body text style contract paragraph (Normal).")
    if "Caption" in doc.styles:
        doc.add_paragraph("Table 1. Caption style contract.", style="Caption")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    print(f"Created reference-doc contract: {out_path}")


def set_cell_borders_booktabs(cell, bottom_sz: Optional[int] = None) -> None:
    tcpr = cell._tc.get_or_add_tcPr()
    existing = tcpr.find(qn("w:tcBorders"))
    if existing is not None:
        tcpr.remove(existing)
    bottom_xml = (
        f'<w:bottom w:val="single" w:sz="{bottom_sz}" w:space="0" w:color="000000"/>'
        if bottom_sz is not None
        else '<w:bottom w:val="none"/>'
    )
    tc_borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        '<w:top w:val="none"/>'
        '<w:left w:val="none"/>'
        f"{bottom_xml}"
        '<w:right w:val="none"/>'
        '<w:insideH w:val="none"/>'
        '<w:insideV w:val="none"/>'
        "</w:tcBorders>"
    )
    tcpr.append(tc_borders)


def polish_table_booktabs(table, printable_dxa: int) -> None:
    tbl = table._tbl
    tblpr = tbl.find(qn("w:tblPr"))
    if tblpr is None:
        tblpr = OxmlElement("w:tblPr")
        tbl.insert(0, tblpr)

    # Lock total width to printable text width
    tblw = OxmlElement("w:tblW")
    tblw.set(qn("w:w"), str(printable_dxa))
    tblw.set(qn("w:type"), "dxa")
    insert_tblpr_child(tblpr, tblw)

    table.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Academic three-line outer borders (1.5 pt = sz 12) with zero vertical/interior lines
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '<w:top w:val="single" w:sz="12" w:space="0" w:color="000000"/>'
        '<w:left w:val="none"/>'
        '<w:bottom w:val="single" w:sz="12" w:space="0" w:color="000000"/>'
        '<w:right w:val="none"/>'
        '<w:insideH w:val="none"/>'
        '<w:insideV w:val="none"/>'
        "</w:tblBorders>"
    )
    insert_tblpr_child(tblpr, borders)

    layout = OxmlElement("w:tblLayout")
    layout.set(qn("w:type"), "fixed")
    insert_tblpr_child(tblpr, layout)

    # Scale grid columns cleanly to sum to printable_dxa
    tblgrid = tbl.find(qn("w:tblGrid"))
    col_widths: list[int] = []
    if tblgrid is not None:
        gridcols = tblgrid.findall(qn("w:gridCol"))
        raw = []
        for gc in gridcols:
            w_attr = gc.get(qn("w:w"))
            raw.append(int(w_attr) if w_attr and w_attr.isdigit() and int(w_attr) > 0 else 1)
        total = sum(raw) if raw else 1
        col_widths = [int(round(r * printable_dxa / total)) for r in raw]
        if col_widths:
            col_widths[-1] += printable_dxa - sum(col_widths)
        for gc, cw in zip(gridcols, col_widths):
            gc.set(qn("w:w"), str(cw))

    # Row properties: tblHeader on row 0, cantSplit on all rows; 0.75 pt rule under row 0
    rows = table.rows
    for r_idx, row in enumerate(rows):
        ensure_trpr_flag(row._tr, "cantSplit")
        if r_idx == 0 and len(rows) > 1:
            ensure_trpr_flag(row._tr, "tblHeader")

        # Handle merged cells safely via unique XML tc elements in row
        seen_tcs = set()
        col_cursor = 0
        for tc in row._tr.findall(qn("w:tc")):
            if id(tc) in seen_tcs:
                continue
            seen_tcs.add(id(tc))
            tcpr = tc.find(qn("w:tcPr"))
            if tcpr is None:
                tcpr = OxmlElement("w:tcPr")
                tc.insert(0, tcpr)
            gridspan_el = tcpr.find(qn("w:gridSpan"))
            span = int(gridspan_el.get(qn("w:val"), "1")) if gridspan_el is not None else 1
            if col_widths and col_cursor < len(col_widths):
                span_w = sum(col_widths[col_cursor : col_cursor + span])
                tcw = tcpr.find(qn("w:tcW"))
                if tcw is None:
                    tcw = OxmlElement("w:tcW")
                    tcpr.insert(0, tcw)
                tcw.set(qn("w:w"), str(span_w))
                tcw.set(qn("w:type"), "dxa")
            col_cursor += span

            # Borders directly on tcPr
            existing_b = tcpr.find(qn("w:tcBorders"))
            if existing_b is not None:
                tcpr.remove(existing_b)
            bottom_xml = (
                '<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
                if r_idx == 0 and len(rows) > 1
                else '<w:bottom w:val="none"/>'
            )
            tcpr.append(
                parse_xml(
                    f'<w:tcBorders {nsdecls("w")}>'
                    '<w:top w:val="none"/>'
                    '<w:left w:val="none"/>'
                    f"{bottom_xml}"
                    '<w:right w:val="none"/>'
                    '<w:insideH w:val="none"/>'
                    '<w:insideV w:val="none"/>'
                    "</w:tcBorders>"
                )
            )


def insert_zwsp_in_url(url: str) -> str:
    """Insert zero-width space break opportunities after / and - (idempotent)."""
    clean = url.replace("\u200b", "")
    if len(clean) <= 45:
        return url
    return re.sub(r"([/\-])", "\\1\u200b", clean)


def clamp_inline_drawing(p_el: OxmlElement, max_width_emu: int) -> bool:
    """Scale inline drawing proportionally if wider than max_width_emu. Returns True if image found."""
    found = False
    for inline in p_el.findall(f".//{qn('wp:inline')}"):
        found = True
        ext = inline.find(qn("wp:extent"))
        if ext is None:
            continue
        cx = int(ext.get("cx", "0"))
        cy = int(ext.get("cy", "0"))
        if cx > max_width_emu and cx > 0:
            scale = max_width_emu / cx
            new_cx = max_width_emu
            new_cy = int(round(cy * scale))
            ext.set("cx", str(new_cx))
            ext.set("cy", str(new_cy))
            for a_ext in inline.findall(f".//{qn('a:ext')}"):
                a_cx = int(a_ext.get("cx", "0"))
                if a_cx == cx:
                    a_ext.set("cx", str(new_cx))
                    a_ext.set("cy", str(new_cy))
    return found


def polish_existing_docx(
    in_path: Path,
    out_path: Path,
    page_size: str,
    margin_in: float,
    max_fig_width_in: float,
    latin_font: Optional[str],
    east_asia_font: Optional[str],
    font_size_pt: float,
    line_spacing: float,
) -> None:
    doc = Document(str(in_path))
    if latin_font and east_asia_font:
        configure_styles(doc, latin_font, east_asia_font, font_size_pt, line_spacing)
    printable_dxa = enforce_sections(doc, page_size, margin_in)
    printable_in = printable_dxa / 1440.0
    effective_max_fig_in = min(max_fig_width_in, printable_in)
    max_fig_emu = int(round(effective_max_fig_in * 914400))

    # Walk direct body children in document order to bind captions to adjacent tables/figures
    body_children = list(doc.element.body)
    paragraphs_by_el = {p._p: p for p in doc.paragraphs}

    for idx, child in enumerate(body_children):
        if child.tag == qn("w:p"):
            para = paragraphs_by_el.get(child)
            if para is None:
                continue
            style_name = (para.style.name or "").strip() if para.style else ""
            if style_name in ("Heading 1", "Heading 2", "Heading 3", "Title"):
                para.paragraph_format.keep_with_next = True
                para.paragraph_format.keep_together = True
                para.paragraph_format.widow_control = True
            else:
                para.paragraph_format.widow_control = True

            # Bind "Table N" caption directly preceding a w:tbl
            text = para.text or ""
            if TABLE_CAPTION_RE.match(text):
                next_idx = idx + 1
                while next_idx < len(body_children):
                    nxt = body_children[next_idx]
                    if nxt.tag == qn("w:tbl"):
                        para.paragraph_format.keep_with_next = True
                        break
                    if nxt.tag == qn("w:p"):
                        np = paragraphs_by_el.get(nxt)
                        if np is not None and not (np.text or "").strip():
                            next_idx += 1
                            continue
                    break

            # Inline figure centering, clamping, and caption binding
            has_img = clamp_inline_drawing(child, max_fig_emu)
            if has_img:
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                next_idx = idx + 1
                while next_idx < len(body_children):
                    nxt = body_children[next_idx]
                    if nxt.tag == qn("w:p"):
                        np = paragraphs_by_el.get(nxt)
                        if np is not None and not (np.text or "").strip():
                            next_idx += 1
                            continue
                        if np is not None and FIG_CAPTION_RE.match(np.text or ""):
                            para.paragraph_format.keep_with_next = True
                    break

            # Soft-break opportunities in long visible URL text ONLY (never mutate r:id target URIs)
            for t_el in child.findall(f".//{qn('w:t')}"):
                if t_el.text and "http" in t_el.text:
                    new_text = URL_RE.sub(lambda m: insert_zwsp_in_url(m.group(0)), t_el.text)
                    if new_text != t_el.text:
                        t_el.text = new_text

    # Polish all tables as academic 3-line tables locked to printable width
    for tbl in doc.tables:
        polish_table_booktabs(tbl, printable_dxa)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_path))
    print(f"Polished DOCX written to: {out_path} ({len(doc.tables)} tables, printable {printable_in:.2f} in)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Create reference-doc.docx or polish .docx for academic QA.")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--init-reference-doc", dest="init_ref", help="Output path for locked reference-doc.docx")
    mode.add_argument("--input", dest="input_docx", help="Input .docx path to post-process")

    parser.add_argument("--output", dest="output_docx", help="Output .docx path (required with --input)")
    parser.add_argument("--page-size", choices=["letter", "a4"], default="letter")
    parser.add_argument("--margin-in", type=float, default=1.0)
    parser.add_argument("--font", dest="latin_font", default="Arial")
    parser.add_argument("--east-asia-font", dest="east_asia_font", default="Microsoft YaHei")
    parser.add_argument("--font-size", type=float, default=12.0)
    parser.add_argument("--line-spacing", type=float, default=1.5)
    parser.add_argument("--max-fig-width-in", type=float, default=6.3)
    parser.add_argument(
        "--preserve-styles",
        action="store_true",
        help="In --input mode, do not overwrite existing Normal/Heading style fonts",
    )
    args = parser.parse_args()

    if args.init_ref:
        init_reference_doc(
            Path(args.init_ref),
            args.page_size,
            args.margin_in,
            args.latin_font,
            args.east_asia_font,
            args.font_size,
            args.line_spacing,
        )
        return 0

    if not args.output_docx:
        print("[ERROR] --output is required when using --input", file=sys.stderr)
        return 1

    in_path = Path(args.input_docx)
    if not in_path.is_file():
        print(f"[ERROR] Input DOCX not found: {in_path}", file=sys.stderr)
        return 1

    polish_existing_docx(
        in_path,
        Path(args.output_docx),
        args.page_size,
        args.margin_in,
        args.max_fig_width_in,
        None if args.preserve_styles else args.latin_font,
        None if args.preserve_styles else args.east_asia_font,
        args.font_size,
        args.line_spacing,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
