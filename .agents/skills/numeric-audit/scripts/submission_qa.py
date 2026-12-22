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
TODO_RE = re.compile(r"(TODO_EVIDENCE|(?<!TODO_USER)\bTODO\b|\bTBD\b|\bXXX\b|omitted from the text extract)", re.IGNORECASE)
USER_TODO_RE = re.compile(r"(?:%\s*)?TODO_USER\b")
RAW_DOLLAR_RE = re.compile(r"\$(?!\d)")  # Allow currency like "$0 APC" or "$1500"
UNREPLACED_TEMPLATE_RE = re.compile(
    r"\[(?:Journal Name|Manuscript Title|Date|Article Type[^\]]*|Paragraph \d[^\]]*|Corresponding Author Name)\]"
)
AI_TELLS = [
    r"\bdelve\b",
    r"\btapestry\b",
    r"\bpaves the way\b",
    r"\bgroundbreaking\b",
    r"\bgame[- ]chang(?:er|ing)\b",
    r"\bparadigm[- ]shift(?:ing)?\b",
    r"\bseamlessly\b",
    r"\bpivotal\s+role\b",
    r"\bunrivaled\b",
    r"\b(?:thrilled|delighted|honored)\s+to\s+(?:submit|present)\b",
    r"\bwholeheartedly\s+thank\b",
    r"\bit is important to note that\b",
    r"\bit should be emphasized that\b",
    r"\bplays a crucial role\b",
    r"\bunderscores the importance\b",
    r"\bin conclusion,\s+it can be seen\b",
    r"^\s*(?:Furthermore|Moreover|Additionally|Notably|Interestingly),",
    r"—",
]
OVERCLAIM_VERBS = [
    r"\bproves?\b",
    r"\bproved\b",
    r"\bguarantees?\b",
    r"\bguaranteed\b",
    r"\bcompletely eliminates?\b",
    r"\bcompletely removes?\b",
    r"\beliminates?\b",
    r"\beliminated negative\b",
    r"\beradicates?\b",
    r"\bconclusively shows?\b",
    r"\bdefinitely\b",
    r"\bundeniably\b",
    r"\bflawless(ly)?\b",
    r"\bhighly significant\b",
    r"\btrend(?:s|ed|ing)? toward significance\b",
    r"\bp\s*=\s*0\.000\b",
    r"\bmay\s+(?:possibly|perhaps|potentially)\b",
    r"\bconditional precision\b",
    r"\brecovered laminar scaling\b",
    r"\blacked significance solely from\b",
    r"\bsuperior\s+accuracy\b",
    r"\bstate[- ]of[- ]the[- ]art\s+accuracy\b",
    r"\b(?:novel|landmark|remarkable|dramatic(?:ally)?|striking(?:ly)?|revolutioniz(?:e|es|ed|ing)|unprecedented|innovative)\b",
]
URL_RE = re.compile(r"https?://\S+")
DOI_RE = re.compile(r"\b10\.\d{4,9}/\S+")
ISO_DATE_RE = re.compile(r"\b20\d{2}-\d{2}-\d{2}\b")
ORCID_RE = re.compile(r"\b\d{4}-\d{4}-\d{4}-\d{3}[\dX]\b")
STRUCT_REF_RE = re.compile(
    r"\b(?:Section|Sec\.?|Fig\.?|Figure|Table|Tab\.?|Eq\.?|Equation|Step|Round|Item|Comment|Point|Query|Supplement(?:ary)?)\s+\d+(?:\.\d+)*\b",
    re.IGNORECASE,
)
REVIEW_ID_RE = re.compile(r"\b(?:R\d+-\d+|XM-\d+|D-\d+|P\d+|S-\d+)\b")


def _extract_braced_value(text: str, open_idx: int) -> tuple[str, int]:
    depth = 0
    for i in range(open_idx, len(text)):
        if text[i] == "{":
            depth += 1
        elif text[i] == "}":
            depth -= 1
            if depth == 0:
                return text[open_idx + 1 : i], i
    return text[open_idx + 1 :], len(text) - 1


def _strip_tex_comments(text: str) -> str:
    return "\n".join(re.sub(r"(?<!\\)%.*$", "", ln) for ln in text.splitlines())


def _extract_decimals(text: str) -> list[str]:
    return re.findall(r"(?<![A-Za-z0-9_])(\d+\.\d+(?:[eE][+-]?\d+)?)(?![A-Za-z0-9_])", text)


def _mask_non_scientific_tokens(text: str) -> str:
    masked = URL_RE.sub(" ", text)
    masked = DOI_RE.sub(" ", masked)
    masked = ISO_DATE_RE.sub(" ", masked)
    masked = ORCID_RE.sub(" ", masked)
    masked = STRUCT_REF_RE.sub(" ", masked)
    masked = REVIEW_ID_RE.sub(" ", masked)
    masked = re.sub(r"(\d),(?=\d{3}\b)", r"\1", masked)
    return masked


def _decimal_matches(num_str: str, ref_strs: set[str], ref_vals: list[float]) -> bool:
    if num_str in ref_strs:
        return True
    if "e" in num_str.lower() or "." not in num_str:
        return False
    frac_len = len(num_str.split(".")[1])
    try:
        val = float(num_str)
    except ValueError:
        return False
    tol = 0.5 * (10 ** (-frac_len)) + 1e-12
    return any(abs(lv - val) <= tol and round(lv, frac_len) == round(val, frac_len) for lv in ref_vals)


def _load_manuscript_reference(root: Path) -> dict[str, object]:
    manuscript_dir = root / "manuscript"
    ledger_path = root / "extracted" / "data_ledger.md"
    ledger_strs: set[str] = set()
    ledger_vals: list[float] = []
    if ledger_path.is_file():
        norm_l = re.sub(r"(\d),(?=\d{3}\b)", r"\1", ledger_path.read_text(encoding="utf-8", errors="replace"))
        ledger_strs = set(_extract_decimals(norm_l))
        for s in ledger_strs:
            try:
                ledger_vals.append(float(s))
            except ValueError:
                pass

    ms_strs: set[str] = set()
    ms_vals: list[float] = []
    fig_count = 0
    tbl_count = 0
    cited_keys: set[str] = set()
    main_title: str | None = None

    if manuscript_dir.is_dir():
        for tf in sorted(manuscript_dir.rglob("*.tex")):
            clean = _strip_tex_comments(tf.read_text(encoding="utf-8", errors="replace"))
            fig_count += len(re.findall(r"\\begin\{figure\*?\}", clean))
            tbl_count += len(re.findall(r"\\begin\{table\*?\}", clean))
            for m in re.finditer(r"\\cite[a-zA-Z]*\*?(?:\[[^\]]*\])*\{([^}]+)\}", clean):
                for k in m.group(1).split(","):
                    if k.strip():
                        cited_keys.add(k.strip())
            norm_c = re.sub(r"(\d),(?=\d{3}\b)", r"\1", clean)
            decs = _extract_decimals(norm_c)
            ms_strs.update(decs)
            for s in decs:
                try:
                    ms_vals.append(float(s))
                except ValueError:
                    pass
            if tf.name == "main.tex":
                tm = re.search(r"\\title\s*\{", clean)
                if tm:
                    t_raw, _ = _extract_braced_value(clean, tm.end() - 1)
                    t_norm = re.sub(r"\\[a-zA-Z]+\{([^}]*)\}", r"\1", t_raw)
                    t_norm = re.sub(r"\s+", " ", re.sub(r"[{}]", "", t_norm)).strip()
                    if t_norm and not t_norm.lower().startswith("working title:"):
                        main_title = t_norm

        esm_p = manuscript_dir / "Electronic_Supplementary_Material.md"
        if esm_p.is_file():
            decs = _extract_decimals(_mask_non_scientific_tokens(esm_p.read_text(encoding="utf-8", errors="replace")))
            ms_strs.update(decs)
            for s in decs:
                try:
                    ms_vals.append(float(s))
                except ValueError:
                    pass

    return {
        "ledger_strs": ledger_strs,
        "ledger_vals": ledger_vals,
        "ms_strs": ms_strs,
        "ms_vals": ms_vals,
        "fig_count": fig_count,
        "tbl_count": tbl_count,
        "ref_count": len(cited_keys),
        "main_title": main_title,
    }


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
    warn_only_prose: bool = False,
) -> tuple[dict[str, object], list[str], list[str]]:
    paras, cells, omml, styled = extract_docx(path)
    items = paras + cells
    issues: list[str] = []
    warnings: list[str] = []
    rel = path.relative_to(root).as_posix()
    is_rebuttal = "response" in path.name.lower() or "rebuttal" in path.name.lower()

    bs = [s for s in items if "\\" in s]
    raw_dl = [s for s in items if RAW_DOLLAR_RE.search(s)]
    stars = [s for s in items if "**" in s]
    ticks = [s for s in items if "`" in s]
    todos = [s for s in items if TODO_RE.search(USER_TODO_RE.sub("", s))]
    dropped = [s for s in items if DROPPED_STAR_RE.search(s)]
    split_corp = [s for s in items if SPLIT_CORP_RE.search(s)]

    ai_hits: list[str] = []
    oc_hits: list[str] = []
    for s in paras:
        st = s.strip()
        if not st or (is_rebuttal and st.startswith(">")):
            continue
        for pat in AI_TELLS:
            if re.search(pat, st, flags=re.IGNORECASE):
                ai_hits.append(f"{pat} -> {st[:90]!r}")
                break
        for pat in OVERCLAIM_VERBS:
            if re.search(pat, st, flags=re.IGNORECASE):
                oc_hits.append(f"{pat} -> {st[:90]!r}")
                break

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

    prose_target = warnings if warn_only_prose else issues
    if ai_hits:
        prose_target.append(f"{rel}: ai_tell={len(ai_hits)} (sample: {ai_hits[0]})")
    if oc_hits:
        prose_target.append(f"{rel}: overclaim_verb={len(oc_hits)} (sample: {oc_hits[0]})")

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
        "ai_tell": len(ai_hits),
        "overclaim_verb": len(oc_hits),
    }
    if is_blinded:
        info["blinded_leaks"] = leaks
    if words is not None:
        info["word_counts"] = words
    return info, issues, warnings


def check_submission_markdown(
    path: Path,
    root: Path,
    ref: dict[str, object],
    highlights_min: int,
    highlights_max: int,
    highlights_max_chars: int,
    strict_user_todos: bool,
    warn_only_prose: bool,
) -> tuple[dict[str, object], list[str], list[str]]:
    rel = path.relative_to(root).as_posix()
    name = path.name
    is_rebuttal = name.lower().startswith("response_to_reviewers")
    raw_text = path.read_text(encoding="utf-8", errors="replace")
    issues: list[str] = []
    warnings: list[str] = []

    in_fence = False
    ai_hits: list[str] = []
    oc_hits: list[str] = []
    placeholders: list[str] = []
    user_todos: list[str] = []
    unledgered_decs: list[str] = []
    unechoed_decs: list[str] = []

    numeric_names = {
        "cover_letter.md",
        "highlights.md",
        "graphical_abstract_brief.md",
        "Electronic_Supplementary_Material.md",
    }
    echo_names = {"cover_letter.md", "highlights.md", "graphical_abstract_brief.md"}

    ledger_strs: set[str] = ref["ledger_strs"]  # type: ignore[assignment]
    ledger_vals: list[float] = ref["ledger_vals"]  # type: ignore[assignment]
    ms_strs: set[str] = ref["ms_strs"]  # type: ignore[assignment]
    ms_vals: list[float] = ref["ms_vals"]  # type: ignore[assignment]
    main_title: str | None = ref["main_title"]  # type: ignore[assignment]

    for ln_no, line in enumerate(raw_text.splitlines(), start=1):
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or stripped.startswith("<!--"):
            continue
        if is_rebuttal and stripped.startswith(">"):
            continue

        if USER_TODO_RE.search(line):
            user_todos.append(f"L{ln_no}: {stripped[:80]}")
        wo_user = USER_TODO_RE.sub("", line)
        dm = TODO_RE.search(wo_user)
        if dm:
            placeholders.append(f"L{ln_no} [{dm.group(0)}]: {stripped[:80]}")
        um = UNREPLACED_TEMPLATE_RE.search(line)
        if um and name != "Electronic_Supplementary_Material.md":
            placeholders.append(f"L{ln_no} [{um.group(0)}]: {stripped[:80]}")

        if stripped.startswith(">") or re.match(r"^\s*\|[\s:|-]+\|\s*$", line):
            continue

        for pat in AI_TELLS:
            if re.search(pat, line, flags=re.IGNORECASE):
                ai_hits.append(f"L{ln_no} [{pat}]: {stripped[:80]}")
        for pat in OVERCLAIM_VERBS:
            if re.search(pat, line, flags=re.IGNORECASE):
                oc_hits.append(f"L{ln_no} [{pat}]: {stripped[:80]}")

        if name in numeric_names or is_rebuttal:
            masked = _mask_non_scientific_tokens(line)
            for num in _extract_decimals(masked):
                if not _decimal_matches(num, ledger_strs, ledger_vals):
                    unledgered_decs.append(num)
                if name in echo_names and not _decimal_matches(num, ms_strs, ms_vals):
                    unechoed_decs.append(num)

    if placeholders:
        issues.append(f"{rel}: unresolved_placeholder={len(placeholders)} (sample: {placeholders[0]})")
    if user_todos:
        msg = f"{rel}: TODO_USER={len(user_todos)} (sample: {user_todos[0]})"
        if strict_user_todos:
            issues.append(msg)
        else:
            warnings.append(msg)

    prose_target = warnings if warn_only_prose else issues
    if ai_hits:
        prose_target.append(f"{rel}: ai_tell={len(ai_hits)} (sample: {ai_hits[0]})")
    if oc_hits:
        prose_target.append(f"{rel}: overclaim_verb={len(oc_hits)} (sample: {oc_hits[0]})")

    if unledgered_decs:
        uniq_u = sorted(set(unledgered_decs))
        issues.append(f"{rel}: unledgered_decimals={uniq_u}")
    if unechoed_decs:
        uniq_e = sorted(set(unechoed_decs))
        issues.append(f"{rel}: decimals_not_in_manuscript={uniq_e}")

    # Title parity
    title_ok: bool | None = None
    if main_title and name in {"cover_letter.md", "title_page.md"}:
        norm_doc = re.sub(r"\s+", " ", raw_text).lower()
        title_ok = main_title.lower() in norm_doc
        if not title_ok:
            issues.append(f"{rel}: title_mismatch (expected '{main_title}')")

    # Manuscript metrics parity in title_page.md
    metric_checks: dict[str, str] = {}
    if name == "title_page.md":
        for label, key in [
            ("Number of figures", "fig_count"),
            ("Number of tables", "tbl_count"),
            ("Number of references", "ref_count"),
        ]:
            mm = re.search(rf"{re.escape(label)}\s*:\s*(\d+)\b", raw_text, flags=re.IGNORECASE)
            if mm:
                claimed = int(mm.group(1))
                actual = int(ref[key])  # type: ignore[arg-type]
                metric_checks[key] = f"{claimed} vs actual {actual}"
                if claimed != actual:
                    issues.append(f"{rel}: {key}_mismatch (stated={claimed}, actual_manuscript={actual})")

    # Highlights bullet & character limit audit
    highlights_info: dict[str, object] | None = None
    if name == "highlights.md":
        bullets: list[str] = []
        in_fence = False
        for line in raw_text.splitlines():
            st = line.strip()
            if st.startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence or st.startswith(">") or st.startswith("#"):
                continue
            bm = re.match(r"^[-*•]\s+(.+)$", st)
            if bm:
                bullets.append(bm.group(1).strip())
        char_lens = [len(b) for b in bullets]
        highlights_info = {"bullets": len(bullets), "char_lengths": char_lens}
        if len(bullets) < highlights_min or len(bullets) > highlights_max:
            issues.append(f"{rel}: highlights_bullet_count={len(bullets)} (expected {highlights_min}-{highlights_max})")
        if highlights_max_chars > 0:
            for idx, b in enumerate(bullets, start=1):
                if len(b) > highlights_max_chars:
                    issues.append(
                        f"{rel}: highlights_bullet_{idx}_too_long={len(b)} > {highlights_max_chars} ({b!r})"
                    )

    info: dict[str, object] = {
        "file": rel,
        "placeholders": len(placeholders),
        "user_todos": len(user_todos),
        "ai_tell": len(ai_hits),
        "overclaim_verb": len(oc_hits),
        "unledgered_decimals": sorted(set(unledgered_decs)),
        "unechoed_decimals": sorted(set(unechoed_decs)),
    }
    if title_ok is not None:
        info["title_match"] = title_ok
    if metric_checks:
        info["metric_checks"] = metric_checks
    if highlights_info is not None:
        info["highlights"] = highlights_info
    return info, issues, warnings


def discover_targets(root: Path) -> tuple[list[Path], list[Path], list[Path], list[Path], list[Path], list[Path]]:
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
    md_files = sorted(root.glob("submission/package/*.md"))
    esm_file = root / "manuscript" / "Electronic_Supplementary_Material.md"
    if md_files and esm_file.is_file():
        md_files.append(esm_file)
    blinded_text_files = sorted(
        list(root.glob("submission/package/manuscript_blinded/**/*.tex"))
        + list(root.glob("submission/package/manuscript_blinded/**/*.md"))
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

    return uniq(docx_files), uniq(bbl_files), uniq(pdf_files), uniq(zip_files), uniq(md_files), uniq(blinded_text_files)


def main() -> int:
    parser = argparse.ArgumentParser(description="Post-export & submission-package QA check.")
    parser.add_argument("--root", default=".", help="Project root directory.")
    parser.add_argument("--forbid-terms", default="", help="Comma-separated author identifiers forbidden in blinded copies.")
    parser.add_argument("--abstract-min", type=int, default=None, help="Minimum Abstract word count (optional).")
    parser.add_argument("--abstract-max", type=int, default=None, help="Maximum Abstract word count (optional).")
    parser.add_argument("--body-max", type=int, default=None, help="Maximum total excl. tables/figures word count (optional).")
    parser.add_argument("--highlights-min-bullets", type=int, default=3, help="Minimum Highlights bullet count.")
    parser.add_argument("--highlights-max-bullets", type=int, default=5, help="Maximum Highlights bullet count.")
    parser.add_argument("--highlights-max-chars", type=int, default=85, help="Max chars per Highlights bullet (0 disables).")
    parser.add_argument("--strict-user-todos", action="store_true", help="Fail if any TODO_USER markers remain.")
    parser.add_argument("--warn-only-prose", action="store_true", help="Treat AI-tell/over-claim hits as warnings instead of failures.")
    parser.add_argument("--json", dest="json_out", default="", help="Optional JSON report path.")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    forbid_terms = [t.strip() for t in args.forbid_terms.split(",") if t.strip()]
    docx_files, bbl_files, pdf_files, zip_files, md_files, blinded_text_files = discover_targets(root)
    ref = _load_manuscript_reference(root)

    failures: list[str] = []
    warnings: list[str] = []
    docx_reports: list[dict[str, object]] = []
    md_reports: list[dict[str, object]] = []
    bbl_reports: list[dict[str, object]] = []
    pdf_reports: list[dict[str, object]] = []
    zip_reports: list[dict[str, object]] = []

    print(
        f"=== Post-Export & Full-Package Submission QA "
        f"(md={len(md_files)}, docx={len(docx_files)}, blinded_txt={len(blinded_text_files)}, "
        f"bbl={len(bbl_files)}, pdf={len(pdf_files)}, zip={len(zip_files)}) ==="
    )

    if not any([docx_files, bbl_files, pdf_files, zip_files, md_files, blinded_text_files]):
        print("[INFO] No submission package files or exported deliverables found yet. Skipping.")
        print("=== Result: PASS (failures: 0) ===")
        return 0

    for mf in md_files:
        info, iss, wrn = check_submission_markdown(
            mf,
            root,
            ref,
            args.highlights_min_bullets,
            args.highlights_max_bullets,
            args.highlights_max_chars,
            args.strict_user_todos,
            args.warn_only_prose,
        )
        md_reports.append(info)
        failures.extend(iss)
        warnings.extend(wrn)
        extra = ""
        if "highlights" in info:
            h = info["highlights"]
            extra = f" | bullets={h['bullets']} lens={h['char_lengths']}"  # type: ignore[index]
        print(f"[{'FAIL' if iss else 'OK'}] MD   {info['file']}{extra}")

    for bt in blinded_text_files:
        rel = bt.relative_to(root).as_posix()
        txt = bt.read_text(encoding="utf-8", errors="replace")
        found = []
        for term in forbid_terms:
            cnt = txt.lower().count(term.lower())
            if cnt > 0:
                found.append(f"{term}={cnt}")
                failures.append(f"{rel}: blinded_leak[{term}]={cnt}")
        print(f"[{'FAIL' if found else 'OK'}] BLND {rel}" + (f" ({', '.join(found)})" if found else ""))

    for df in docx_files:
        is_blinded = "blinded" in df.name.lower() or "blinded" in df.parent.name.lower()
        info, iss, wrn = check_docx_file(
            df,
            root,
            is_blinded,
            forbid_terms,
            args.abstract_min,
            args.abstract_max,
            args.body_max,
            args.warn_only_prose,
        )
        docx_reports.append(info)
        failures.extend(iss)
        warnings.extend(wrn)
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

    if warnings:
        print(f"\nWarnings ({len(warnings)}):")
        for w in warnings:
            print(f"  - [WARN] {w}")

    if failures:
        print(f"\nDetected {len(failures)} submission QA failure(s):")
        for f in failures:
            print(f"  - {f}")

    report = {
        "root": str(root),
        "markdown": md_reports,
        "docx": docx_reports,
        "bbl": bbl_reports,
        "pdf": pdf_reports,
        "zip": zip_reports,
        "warnings": warnings,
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
