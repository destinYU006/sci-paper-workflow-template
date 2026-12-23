#!/usr/bin/env python3
r"""Enhanced deterministic audit for SCI manuscript LaTeX files.

Checks:
1. TODO / TODO_EVIDENCE / TBD / XXX placeholders (hard fail)
2. Missing \cite keys vs inputs/literature/references.bib (hard fail) + unused keys
3. Broken \ref / \eqref / \autoref vs \label (hard fail)
4. Figures & Tables: missing \includegraphics files (hard fail), unused figure files,
   missing \caption or \label in float environments, low-DPI PNG warning
5. Abstract vs Results/Conclusion numeric echo check (catches stale abstract numbers)
6. Key-quantity integers (n=, RPM, cells, °C/K, Pa, L/min, mL/min, mmHg, mg/dL, g/L, %)
   and rounding-aware decimal comparison against extracted/data_ledger.md
7. AI-tell phrases, over-claim verbs, and mixed unit families
8. Citation-in-context extraction (saved to JSON when --json is passed)
"""

from __future__ import annotations

import argparse
import json
import re
import struct
import sys
from pathlib import Path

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

UNREPLACED_TEMPLATE_RE = re.compile(
    r"\[(?:Journal Name|Manuscript Title|Date|Article Type[^\]]*|Paragraph \d[^\]]*|Corresponding Author Name)\]"
)
DRAFT_TODO_RE = re.compile(
    r"(TODO_EVIDENCE|(?<!TODO_USER)\bTODO\b|\bTBD\b|\bXXX\b|omitted from the text extract)",
    re.IGNORECASE,
)
USER_TODO_RE = re.compile(r"(?:%\s*)?TODO_USER\b")
URL_RE = re.compile(r"https?://\S+")
DOI_RE = re.compile(r"\b10\.\d{4,9}/\S+")
ISO_DATE_RE = re.compile(r"\b20\d{2}-\d{2}-\d{2}\b")
ORCID_RE = re.compile(r"\b\d{4}-\d{4}-\d{4}-\d{3}[\dX]\b")
STRUCT_REF_RE = re.compile(
    r"\b(?:Section|Sec\.?|Fig\.?|Figure|Table|Tab\.?|Eq\.?|Equation|Step|Round|Item|Comment|Point|Query|Supplement(?:ary)?)\s+\d+(?:\.\d+)*\b",
    re.IGNORECASE,
)
REVIEW_ID_RE = re.compile(r"\b(?:R\d+-\d+|XM-\d+|D-\d+|P\d+|S-\d+)\b")

MARKDOWN_LEAKS = [
    (r"\*\*[^*\n]+\*\*", "markdown_bold"),
    (r"(?<!`)`([A-Za-z0-9_./*-][^`\n']{0,60}?)(?<!`)`(?!`)", "markdown_backtick"),
]

CORP_AUTHOR_KEYWORDS = (
    r"\b(?:Administration|Organization|Society|Association|Committee|"
    r"Commission|Consortium|Ministry|Federation)\b"
)

UNIT_FAMILIES = {
    "pressure_stress": [r"\bPa\b", r"\bkPa\b", r"\bMPa\b", r"\bmmHg\b", r"dyn/cm", r"dyn\\cdot cm"],
    "flow_rate": [r"\bL/min\b", r"\bmL/min\b", r"\bl/min\b", r"\bml/min\b", r"m\^3/s"],
    "hemoglobin": [r"\bmg/dL\b", r"\bg/L\b", r"\bg/dL\b", r"\bmg/L\b"],
}

KEY_QTY_PATTERNS = [
    (r"\b[nN]\s*=\s*(\d+)\b", "sample_size"),
    (r"\b(\d+(?:,\d{3})+|\d+)\s*(?:cells|elements)\b", "mesh_count"),
    (r"\b(\d+(?:,\d{3})+|\d+)\s*(?:RPM|rpm|rev/min)\b", "rpm"),
    (r"\b(\d+(?:\.\d+)?)\s*(?:°C|\\degree\s*C|\\textdegree\s*C|K)\b", "temperature"),
    (r"\b(\d+(?:\.\d+)?)\s*(?:L/min|mL/min|Pa|kPa|mmHg|mg/dL|g/L|%|\\%)\b", "physical_qty"),
]

IMAGE_EXTS = (".pdf", ".png", ".jpg", ".jpeg", ".eps", ".svg")


def strip_comments_keep_todo(text: str) -> tuple[str, list[tuple[int, str]]]:
    clean_lines: list[str] = []
    todos: list[tuple[int, str]] = []
    for idx, line in enumerate(text.splitlines(), start=1):
        if re.search(r"(TODO_EVIDENCE|\bTODO\b|\bTBD\b|\bXXX\b)", line):
            todos.append((idx, line.strip()))
        stripped = re.sub(r"(?<!\\)%.*$", "", line)
        clean_lines.append(stripped)
    return "\n".join(clean_lines), todos


def parse_bib_keys(bib_path: Path) -> set[str]:
    if not bib_path.exists():
        return set()
    content = bib_path.read_text(encoding="utf-8", errors="replace")
    return set(re.findall(r"@\w+\s*\{\s*([^,\s]+)\s*,", content))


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


def inspect_bib_hygiene(bib_path: Path) -> tuple[list[dict[str, str]], list[dict[str, str]]]:
    """Check for unbraced corporate authors containing 'and' plus math tokens ($) inside .bib fields."""
    if not bib_path.exists():
        return [], []
    content = bib_path.read_text(encoding="utf-8", errors="replace")
    corp_warnings: list[dict[str, str]] = []
    math_infos: list[dict[str, str]] = []
    for em in re.finditer(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", content):
        key = em.group(2).strip()
        entry_start = em.end()
        next_entry = re.search(r"\n@", content[entry_start:])
        entry_body = content[entry_start : entry_start + next_entry.start()] if next_entry else content[entry_start:]
        for fm in re.finditer(r"\b(author|title|booktitle|journal)\s*=\s*\{", entry_body, flags=re.IGNORECASE):
            field = fm.group(1).lower()
            val, _ = _extract_braced_value(entry_body, fm.end() - 1)
            stripped = val.strip()
            if field == "author":
                if re.search(CORP_AUTHOR_KEYWORDS, stripped) and " and " in stripped:
                    if not (stripped.startswith("{") and stripped.endswith("}")):
                        corp_warnings.append({
                            "key": key,
                            "field": "author",
                            "value": stripped,
                            "reason": "Corporate author contains 'and' without outer {{...}} double-bracing",
                        })
            if "$" in stripped:
                math_infos.append({"key": key, "field": field, "value": stripped[:140]})
    return corp_warnings, math_infos


def normalize_title(text: str) -> str:
    cleaned = re.sub(r"\\[a-zA-Z]+\{([^}]*)\}", r"\1", text)
    cleaned = re.sub(r"[{}]", "", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def extract_main_tex_title(main_tex: Path) -> str | None:
    if not main_tex.is_file():
        return None
    raw = main_tex.read_text(encoding="utf-8", errors="replace")
    clean, _ = strip_comments_keep_todo(raw)
    m = re.search(r"\\title\s*\{", clean)
    if not m:
        return None
    title_raw, _ = _extract_braced_value(clean, m.end() - 1)
    norm = normalize_title(title_raw)
    if not norm or norm.lower().startswith("working title:"):
        return None
    return norm


def _mask_non_scientific_tokens(line: str) -> str:
    masked = URL_RE.sub(" ", line)
    masked = DOI_RE.sub(" ", masked)
    masked = ISO_DATE_RE.sub(" ", masked)
    masked = ORCID_RE.sub(" ", masked)
    masked = STRUCT_REF_RE.sub(" ", masked)
    masked = REVIEW_ID_RE.sub(" ", masked)
    masked = re.sub(r"(\d),(?=\d{3}\b)", r"\1", masked)
    return masked


def inspect_markdown_deliverables(
    root: Path,
    manuscript_dir: Path,
    ledger_dec_strs: set[str],
    ledger_dec_vals: list[float],
    ms_dec_strs: set[str],
    ms_dec_vals: list[float],
    main_title: str | None,
) -> dict[str, object]:
    """Audit Electronic_Supplementary_Material.md and submission/package/*.md."""
    esm_path = manuscript_dir / "Electronic_Supplementary_Material.md"
    pkg_dir = root / "submission" / "package"
    targets: list[Path] = []
    if esm_path.is_file():
        targets.append(esm_path)
    if pkg_dir.is_dir():
        targets.extend(sorted(pkg_dir.glob("*.md")))

    esm_issues: list[dict[str, object]] = []
    pkg_placeholders: list[dict[str, object]] = []
    user_todos: list[dict[str, object]] = []
    prose_ai_hits: list[dict[str, object]] = []
    prose_overclaim_hits: list[dict[str, object]] = []
    unledgered_decs: dict[str, list[str]] = {}
    unechoed_decs: dict[str, list[str]] = {}
    title_mismatches: list[dict[str, str]] = []

    numeric_check_names = {
        "cover_letter.md",
        "highlights.md",
        "graphical_abstract_brief.md",
        "Electronic_Supplementary_Material.md",
    }
    echo_check_names = {"cover_letter.md", "highlights.md", "graphical_abstract_brief.md"}

    for md_path in targets:
        rel = md_path.relative_to(root).as_posix()
        name = md_path.name
        is_esm = md_path == esm_path
        is_rebuttal = name.lower().startswith("response_to_reviewers")
        raw_text = md_path.read_text(encoding="utf-8", errors="replace")

        in_fence = False
        prose_lines: list[tuple[int, str]] = []
        for ln_no, line in enumerate(raw_text.splitlines(), start=1):
            stripped = line.strip()
            if stripped.startswith("```"):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            # Check placeholders everywhere outside code fences (except reviewer blockquotes)
            if is_rebuttal and stripped.startswith(">"):
                continue

            if USER_TODO_RE.search(line):
                user_todos.append({"file": rel, "line": ln_no, "text": stripped[:160]})

            line_wo_user_todo = USER_TODO_RE.sub("", line)
            dm = DRAFT_TODO_RE.search(line_wo_user_todo)
            if dm:
                item = {"file": rel, "line": ln_no, "match": dm.group(0), "text": stripped[:160]}
                if is_esm:
                    esm_issues.append(item)
                else:
                    pkg_placeholders.append(item)
            um = UNREPLACED_TEMPLATE_RE.search(line)
            if um and not is_esm:
                pkg_placeholders.append({"file": rel, "line": ln_no, "match": um.group(0), "text": stripped[:160]})

            # Skip markdown headings/HTML comments/blockquotes for prose checks if rebuttal
            if stripped.startswith("<!--") or stripped.startswith(">"):
                continue
            prose_lines.append((ln_no, line))

        for ln_no, line in prose_lines:
            # Skip markdown table separator rows
            if re.match(r"^\s*\|[\s:|-]+\|\s*$", line):
                continue
            for pat in AI_TELLS:
                if re.search(pat, line, flags=re.IGNORECASE):
                    prose_ai_hits.append({"file": rel, "line": ln_no, "pattern": pat, "text": line.strip()[:160]})
            for pat in OVERCLAIM_VERBS:
                if re.search(pat, line, flags=re.IGNORECASE):
                    prose_overclaim_hits.append({"file": rel, "line": ln_no, "pattern": pat, "text": line.strip()[:160]})

            if name in numeric_check_names or is_rebuttal:
                masked = _mask_non_scientific_tokens(line)
                for num in extract_decimals(masked):
                    matched_l, _ = decimal_matches_ledger(num, ledger_dec_strs, ledger_dec_vals)
                    if not matched_l:
                        unledgered_decs.setdefault(num, []).append(rel)
                    if name in echo_check_names:
                        matched_m, _ = decimal_matches_ledger(num, ms_dec_strs, ms_dec_vals)
                        if not matched_m:
                            unechoed_decs.setdefault(num, []).append(rel)

        # Title parity check on cover_letter.md and title_page.md
        if main_title and name in {"cover_letter.md", "title_page.md"}:
            norm_doc = re.sub(r"\s+", " ", raw_text).lower()
            if main_title.lower() not in norm_doc:
                title_mismatches.append({
                    "file": rel,
                    "expected_title": main_title,
                    "reason": "Main manuscript \\title{...} not found verbatim (case-insensitive whitespace-normalized).",
                })

    return {
        "files_scanned": [p.relative_to(root).as_posix() for p in targets],
        "esm_issues": esm_issues,
        "submission_placeholders": pkg_placeholders,
        "user_todos": user_todos,
        "submission_ai_hits": prose_ai_hits,
        "submission_overclaim_hits": prose_overclaim_hits,
        "submission_unledgered_decimals": {k: sorted(set(v)) for k, v in sorted(unledgered_decs.items())},
        "submission_unechoed_decimals": {k: sorted(set(v)) for k, v in sorted(unechoed_decs.items())},
        "title_mismatches": title_mismatches,
    }


def extract_decimals(text: str) -> list[str]:
    return re.findall(r"(?<![A-Za-z0-9_])(\d+\.\d+(?:[eE][+-]?\d+)?)(?![A-Za-z0-9_])", text)


def parse_ledger_values(ledger_path: Path) -> tuple[set[str], list[float], set[str]]:
    if not ledger_path.exists():
        return set(), [], set()
    content = ledger_path.read_text(encoding="utf-8", errors="replace")
    # Strip commas inside numbers like 4,200,000 for normalization
    normalized = re.sub(r"(\d),(?=\d{3}\b)", r"\1", content)
    dec_strs = set(extract_decimals(normalized))
    dec_vals: list[float] = []
    for s in dec_strs:
        try:
            dec_vals.append(float(s))
        except ValueError:
            pass
    all_int_strs = set(re.findall(r"(?<![A-Za-z0-9_.])(\d+)(?![A-Za-z0-9_.])", normalized))
    return dec_strs, dec_vals, all_int_strs


def decimal_matches_ledger(num_str: str, ledger_strs: set[str], ledger_vals: list[float]) -> tuple[bool, str]:
    if num_str in ledger_strs:
        return True, "exact"
    # Rounding-aware check: see if any ledger value rounds to num_str at num_str's decimal precision
    if "e" in num_str.lower() or "." not in num_str:
        return False, "none"
    frac_len = len(num_str.split(".")[1])
    try:
        val = float(num_str)
    except ValueError:
        return False, "none"
    tol = 0.5 * (10 ** (-frac_len)) + 1e-12
    for lv in ledger_vals:
        if abs(lv - val) <= tol and round(lv, frac_len) == round(val, frac_len):
            return True, "rounded"
    return False, "none"


def inspect_png_dpi(path: Path) -> tuple[int | None, int | None, float | None]:
    """Read PNG pixel dimensions and DPI from pHYs chunk without external libraries."""
    try:
        data = path.read_bytes()
        if data[:8] != b"\x89PNG\r\n\x1a\n":
            return None, None, None
        pos = 8
        width = height = None
        dpi_x = None
        while pos + 8 <= len(data):
            length, ctype = struct.unpack(">I4s", data[pos : pos + 8])
            chunk = data[pos + 8 : pos + 8 + length]
            if ctype == b"IHDR" and len(chunk) >= 8:
                width, height = struct.unpack(">II", chunk[:8])
            elif ctype == b"pHYs" and len(chunk) == 9:
                ppu_x, _ppu_y, unit = struct.unpack(">IIB", chunk)
                if unit == 1:  # meters
                    dpi_x = ppu_x * 0.0254
            elif ctype == b"IEND":
                break
            pos += 12 + length
        return width, height, dpi_x
    except OSError:
        return None, None, None


def resolve_figure_path(raw_name: str, tex_file: Path, manuscript_dir: Path) -> Path | None:
    name = raw_name.strip()
    candidates = [tex_file.parent / name, manuscript_dir / name, manuscript_dir / "figures" / name]
    for cand in candidates:
        if cand.is_file():
            return cand
        if not cand.suffix:
            for ext in IMAGE_EXTS:
                with_ext = cand.with_suffix(ext)
                if with_ext.is_file():
                    return with_ext
    return None


def parse_ledger_ids(ledger_path: Path) -> set[str]:
    if not ledger_path.exists():
        return set()
    content = ledger_path.read_text(encoding="utf-8", errors="replace")
    return set(re.findall(r"\b(D-\d+)\b", content))


def inspect_outline_plan(
    root: Path,
    bib_keys: set[str],
    cited_by_file: dict[str, set[str]],
    labels: set[str],
    labels_by_file: dict[str, set[str]],
    fig_targets_by_file: dict[str, set[str]],
    ledger_ids: set[str],
) -> dict[str, object]:
    """Validate extracted/outline_plan.json coverage against manuscript, ledger, and bib."""
    plan_path = root / "extracted" / "outline_plan.json"
    if not plan_path.is_file():
        return {
            "status": "missing",
            "parse_error": None,
            "missing_ledger_ids": [],
            "missing_bib_citations": [],
            "uncited_plan_citations": [],
            "missing_planned_figures": [],
            "missing_planned_tables": [],
            "visual_artifact_issues": [],
            "total_issues": 0,
        }

    try:
        data = json.loads(plan_path.read_text(encoding="utf-8", errors="replace"))
        if not isinstance(data, dict):
            raise ValueError("Top-level outline_plan.json must be a JSON object.")
    except (json.JSONDecodeError, ValueError, OSError) as exc:
        return {
            "status": "parse_error",
            "parse_error": str(exc),
            "missing_ledger_ids": [],
            "missing_bib_citations": [],
            "uncited_plan_citations": [],
            "missing_planned_figures": [],
            "missing_planned_tables": [],
            "visual_artifact_issues": [],
            "total_issues": 1,
        }

    sections = data.get("sections") if isinstance(data.get("sections"), list) else []
    visual_artifacts = data.get("visual_artifacts") if isinstance(data.get("visual_artifacts"), list) else []
    status_raw = str(data.get("status", "template")).strip().lower()

    has_plan_items = bool(visual_artifacts) or any(
        isinstance(sec, dict)
        and (
            bool(sec.get("required_ledger_ids"))
            or bool(sec.get("required_citations"))
            or bool(sec.get("planned_figures"))
            or bool(sec.get("planned_tables"))
        )
        for sec in sections
    )

    if status_raw == "template" and not has_plan_items:
        return {
            "status": "template",
            "parse_error": None,
            "missing_ledger_ids": [],
            "missing_bib_citations": [],
            "uncited_plan_citations": [],
            "missing_planned_figures": [],
            "missing_planned_tables": [],
            "visual_artifact_issues": [],
            "total_issues": 0,
        }

    missing_ledger_ids: list[dict[str, str]] = []
    missing_bib_citations: list[dict[str, str]] = []
    uncited_plan_citations: list[dict[str, str]] = []
    missing_planned_figures: list[dict[str, str]] = []
    missing_planned_tables: list[dict[str, str]] = []
    visual_artifact_issues: list[dict[str, str]] = []

    def _norm_rel(path_str: str) -> str:
        return path_str.replace("\\", "/").lstrip("./")

    for sec in sections:
        if not isinstance(sec, dict):
            continue
        sec_file = _norm_rel(str(sec.get("file", "")).strip())
        sec_cited = cited_by_file.get(sec_file, set())
        sec_labels = labels_by_file.get(sec_file, set())
        sec_figs = fig_targets_by_file.get(sec_file, set())

        for did in sec.get("required_ledger_ids") or []:
            did_s = str(did).strip()
            if did_s and did_s not in ledger_ids:
                missing_ledger_ids.append({"section": sec_file, "ledger_id": did_s})

        for ckey in sec.get("required_citations") or []:
            ckey_s = str(ckey).strip()
            if not ckey_s:
                continue
            if ckey_s not in bib_keys:
                missing_bib_citations.append({"section": sec_file, "key": ckey_s})
            if ckey_s not in sec_cited:
                uncited_plan_citations.append({"section": sec_file, "key": ckey_s})

        for pfig in sec.get("planned_figures") or []:
            pfig_s = str(pfig).strip()
            if not pfig_s:
                continue
            pfig_norm = _norm_rel(pfig_s)
            fig_stem = Path(pfig_norm).stem
            matched = (
                pfig_s in sec_labels
                or pfig_s in labels
                or pfig_norm in sec_figs
                or any(_norm_rel(t) == pfig_norm or Path(_norm_rel(t)).stem == fig_stem for t in sec_figs)
            )
            if not matched:
                missing_planned_figures.append({"section": sec_file, "target": pfig_s})

        for ptab in sec.get("planned_tables") or []:
            ptab_s = str(ptab).strip()
            if not ptab_s:
                continue
            if ptab_s not in sec_labels and ptab_s not in labels:
                missing_planned_tables.append({"section": sec_file, "label": ptab_s})

    for art in visual_artifacts:
        if not isinstance(art, dict):
            continue
        art_id = str(art.get("id", "unknown")).strip()
        art_file = str(art.get("file", "")).strip()
        art_label = str(art.get("label", "")).strip()
        problems: list[str] = []
        if art_file:
            fpath = (root / _norm_rel(art_file)).resolve()
            if not fpath.is_file():
                problems.append(f"file missing: {art_file}")
        if art_label and art_label not in labels:
            problems.append(f"label missing from manuscript: {art_label}")
        if problems:
            visual_artifact_issues.append({"id": art_id, "detail": "; ".join(problems)})

    total_issues = (
        len(missing_ledger_ids)
        + len(missing_bib_citations)
        + len(uncited_plan_citations)
        + len(missing_planned_figures)
        + len(missing_planned_tables)
        + len(visual_artifact_issues)
    )
    return {
        "status": "active",
        "parse_error": None,
        "missing_ledger_ids": missing_ledger_ids,
        "missing_bib_citations": missing_bib_citations,
        "uncited_plan_citations": uncited_plan_citations,
        "missing_planned_figures": missing_planned_figures,
        "missing_planned_tables": missing_planned_tables,
        "visual_artifact_issues": visual_artifact_issues,
        "total_issues": total_issues,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Enhanced audit for SCI manuscript & submission package consistency.")
    parser.add_argument("--root", default=".", help="Project root directory.")
    parser.add_argument("--json", dest="json_out", help="Optional path to write JSON report.")
    parser.add_argument("--strict-user-todos", action="store_true", help="Treat remaining TODO_USER markers as hard failures.")
    parser.add_argument("--strict-outline", action="store_true", help="Treat active outline_plan.json coverage gaps as hard failures.")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    manuscript_dir = root / "manuscript"
    figures_dir = manuscript_dir / "figures"
    bib_path = root / "inputs" / "literature" / "references.bib"
    ledger_path = root / "extracted" / "data_ledger.md"

    tex_files = sorted(manuscript_dir.rglob("*.tex")) if manuscript_dir.exists() else []
    bib_keys = parse_bib_keys(bib_path)
    ledger_dec_strs, ledger_dec_vals, ledger_ints = parse_ledger_values(ledger_path)
    ledger_ids = parse_ledger_ids(ledger_path)

    cited_keys: dict[str, list[str]] = {}
    cited_by_file: dict[str, set[str]] = {}
    citation_contexts: list[dict[str, object]] = []
    labels: set[str] = set()
    labels_by_file: dict[str, set[str]] = {}
    fig_targets_by_file: dict[str, set[str]] = {}
    refs: list[tuple[str, int, str]] = []
    todos: list[dict[str, object]] = []
    ai_hits: list[dict[str, object]] = []
    overclaim_hits: list[dict[str, object]] = []
    markdown_leaks: list[dict[str, object]] = []
    unit_hits: dict[str, set[str]] = {k: set() for k in UNIT_FAMILIES}
    unledgered_decimals: dict[str, list[str]] = {}
    rounded_decimals: dict[str, list[str]] = {}
    unledgered_key_ints: list[dict[str, object]] = []
    missing_figures: list[dict[str, object]] = []
    low_dpi_figures: list[dict[str, object]] = []
    used_figure_files: set[Path] = set()
    float_issues: list[dict[str, object]] = []

    abstract_decimals: set[str] = set()
    results_conclusion_decimals: set[str] = set()
    results_conclusion_vals: list[float] = []
    manuscript_decimals: set[str] = set()
    manuscript_vals: list[float] = []

    for tf in tex_files:
        rel = tf.relative_to(root).as_posix()
        raw = tf.read_text(encoding="utf-8", errors="replace")
        clean, file_todos = strip_comments_keep_todo(raw)
        for line_no, text in file_todos:
            todos.append({"file": rel, "line": line_no, "text": text})

        # Citations & context
        for line_no, line in enumerate(clean.splitlines(), start=1):
            for match in re.finditer(r"\\cite[a-zA-Z]*\*?(?:\[[^\]]*\])*\{([^}]+)\}", line):
                for key in match.group(1).split(","):
                    k = key.strip()
                    if k:
                        cited_keys.setdefault(k, []).append(rel)
                        cited_by_file.setdefault(rel, set()).add(k)
                        citation_contexts.append({
                            "key": k,
                            "file": rel,
                            "line": line_no,
                            "sentence": line.strip(),
                        })

        # Labels & refs
        for match in re.finditer(r"\\label\{([^}]+)\}", clean):
            lbl = match.group(1).strip()
            labels.add(lbl)
            labels_by_file.setdefault(rel, set()).add(lbl)
        for line_no, line in enumerate(clean.splitlines(), start=1):
            for match in re.finditer(r"\\(?:eq|auto|c|C)?ref\{([^}]+)\}", line):
                refs.append((rel, line_no, match.group(1).strip()))

        # Float completeness (\begin{figure}/\begin{table} -> \caption & \label)
        for env in ("figure", "table"):
            pattern = rf"\\begin\{{{env}\*?\}}(.*?)\\end\{{{env}\*?\}}"
            for match in re.finditer(pattern, clean, flags=re.DOTALL):
                body = match.group(1)
                start_line = clean[: match.start()].count("\n") + 1
                missing_parts = []
                if r"\caption" not in body:
                    missing_parts.append("caption")
                if r"\label" not in body:
                    missing_parts.append("label")
                if missing_parts:
                    float_issues.append({
                        "file": rel,
                        "line": start_line,
                        "env": env,
                        "missing": missing_parts,
                    })

        # \includegraphics verification
        for line_no, line in enumerate(clean.splitlines(), start=1):
            for match in re.finditer(r"\\includegraphics\*?(?:\[[^\]]*\])?\{([^}]+)\}", line):
                fig_name = match.group(1).strip()
                fig_targets_by_file.setdefault(rel, set()).add(fig_name)
                resolved = resolve_figure_path(fig_name, tf, manuscript_dir)
                if resolved is None:
                    missing_figures.append({"file": rel, "line": line_no, "target": fig_name})
                else:
                    used_figure_files.add(resolved.resolve())
                    if resolved.suffix.lower() == ".png":
                        w, h, dpi = inspect_png_dpi(resolved)
                        if dpi is not None and dpi < 295:
                            low_dpi_figures.append({
                                "figure": resolved.relative_to(root).as_posix(),
                                "width_px": w,
                                "height_px": h,
                                "dpi": round(dpi, 1),
                            })
                        elif dpi is None and w is not None and w < 900:
                            low_dpi_figures.append({
                                "figure": resolved.relative_to(root).as_posix(),
                                "width_px": w,
                                "height_px": h,
                                "dpi": None,
                            })

        # AI tells & over-claims
        for line_no, line in enumerate(clean.splitlines(), start=1):
            for pat in AI_TELLS:
                if re.search(pat, line, flags=re.IGNORECASE):
                    ai_hits.append({"file": rel, "line": line_no, "pattern": pat, "text": line.strip()})
            for pat in OVERCLAIM_VERBS:
                if re.search(pat, line, flags=re.IGNORECASE):
                    overclaim_hits.append({"file": rel, "line": line_no, "pattern": pat, "text": line.strip()})
            for pat, kind in MARKDOWN_LEAKS:
                if re.search(pat, line):
                    markdown_leaks.append({"file": rel, "line": line_no, "kind": kind, "text": line.strip()})

        # Units
        for family, pats in UNIT_FAMILIES.items():
            for pat in pats:
                if re.search(pat, clean):
                    unit_hits[family].add(pat.replace(r"\b", "").replace("\\", ""))

        # Decimal numbers vs ledger + abstract echo collection
        norm_clean = re.sub(r"(\d),(?=\d{3}\b)", r"\1", clean)
        file_decimals = extract_decimals(norm_clean)
        if "00_abstract" in tf.name:
            abstract_decimals.update(file_decimals)
        if any(tag in tf.name for tag in ("03_results", "05_conclusion", "04_discussion")):
            results_conclusion_decimals.update(file_decimals)
            for s in file_decimals:
                try:
                    results_conclusion_vals.append(float(s))
                except ValueError:
                    pass

        for num in file_decimals:
            manuscript_decimals.add(num)
            try:
                manuscript_vals.append(float(num))
            except ValueError:
                pass
            matched, mode = decimal_matches_ledger(num, ledger_dec_strs, ledger_dec_vals)
            if not matched:
                unledgered_decimals.setdefault(num, []).append(rel)
            elif mode == "rounded":
                rounded_decimals.setdefault(num, []).append(rel)

        # Key-quantity integers vs ledger
        for line_no, line in enumerate(norm_clean.splitlines(), start=1):
            for pat, kind in KEY_QTY_PATTERNS:
                for m in re.finditer(pat, line):
                    val_str = m.group(1)
                    if "." in val_str:
                        continue  # Already checked as decimal
                    if val_str not in ledger_ints:
                        unledgered_key_ints.append({
                            "file": rel,
                            "line": line_no,
                            "kind": kind,
                            "match": m.group(0),
                            "value": val_str,
                        })

    # Abstract numbers missing from Results/Discussion/Conclusion
    abstract_orphans = sorted(
        num
        for num in abstract_decimals
        if not decimal_matches_ledger(num, results_conclusion_decimals, results_conclusion_vals)[0]
    )

    # Unused image files in manuscript/figures/
    unused_figures: list[str] = []
    if figures_dir.exists():
        for img in sorted(figures_dir.rglob("*")):
            if img.is_file() and img.suffix.lower() in IMAGE_EXTS:
                if img.resolve() not in used_figure_files:
                    unused_figures.append(img.relative_to(root).as_posix())

    missing_cites = sorted(k for k in cited_keys if k not in bib_keys)
    unused_bib = sorted(k for k in bib_keys if k not in cited_keys)
    broken_refs = [{"file": f, "line": ln, "ref": r} for f, ln, r in refs if r not in labels]
    mixed_units = {fam: sorted(found) for fam, found in unit_hits.items() if len(found) > 1}
    bib_hygiene_issues, bib_math_fields = inspect_bib_hygiene(bib_path)
    esm_path = manuscript_dir / "Electronic_Supplementary_Material.md"
    if esm_path.is_file():
        esm_decs = extract_decimals(_mask_non_scientific_tokens(esm_path.read_text(encoding="utf-8", errors="replace")))
        manuscript_decimals.update(esm_decs)
        for s in esm_decs:
            try:
                manuscript_vals.append(float(s))
            except ValueError:
                pass
    main_title = extract_main_tex_title(manuscript_dir / "main.tex")
    md_audit = inspect_markdown_deliverables(
        root,
        manuscript_dir,
        ledger_dec_strs,
        ledger_dec_vals,
        manuscript_decimals,
        manuscript_vals,
        main_title,
    )
    esm_issues = md_audit["esm_issues"]

    outline_audit = inspect_outline_plan(
        root,
        bib_keys,
        cited_by_file,
        labels,
        labels_by_file,
        fig_targets_by_file,
        ledger_ids,
    )

    report = {
        "files_scanned": [tf.relative_to(root).as_posix() for tf in tex_files],
        "bib_keys_count": len(bib_keys),
        "cited_keys_count": len(cited_keys),
        "missing_citations": missing_cites,
        "unused_bib_keys": unused_bib,
        "bib_hygiene_issues": bib_hygiene_issues,
        "bib_math_fields": bib_math_fields,
        "esm_issues": esm_issues,
        "submission_audit": md_audit,
        "outline_plan_audit": outline_audit,
        "citation_contexts": citation_contexts,
        "broken_refs": broken_refs,
        "missing_figures": missing_figures,
        "unused_figures": unused_figures,
        "low_dpi_figures": low_dpi_figures,
        "float_issues": float_issues,
        "todos": todos,
        "markdown_leaks": markdown_leaks,
        "ai_tell_hits": ai_hits,
        "overclaim_hits": overclaim_hits,
        "mixed_units": mixed_units,
        "abstract_orphan_decimals": abstract_orphans,
        "rounded_ledger_matches": {k: sorted(set(v)) for k, v in sorted(rounded_decimals.items())},
        "unledgered_decimals": {k: sorted(set(v)) for k, v in sorted(unledgered_decimals.items())},
        "unledgered_key_ints": unledgered_key_ints,
    }

    if args.json_out:
        out_path = root / args.json_out
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    # Human-readable summary
    print(f"=== Enhanced Numeric, Figure & Citation Audit ({len(tex_files)} .tex files) ===")
    print(f"BibTeX entries: {len(bib_keys)} | Cited unique keys: {len(cited_keys)}")

    hard_failures = 0
    if missing_cites:
        hard_failures += len(missing_cites)
        print(f"[FAIL] Missing citations in references.bib ({len(missing_cites)}): {', '.join(missing_cites)}")
    else:
        print("[OK] All \\cite keys exist in references.bib.")

    if broken_refs:
        hard_failures += len(broken_refs)
        print(f"[FAIL] Broken \\ref/\\eqref targets ({len(broken_refs)}):")
        for item in broken_refs:
            print(f"  - {item['file']}:{item['line']} -> {item['ref']}")
    else:
        print("[OK] All \\ref/\\eqref targets match a \\label.")

    if missing_figures:
        hard_failures += len(missing_figures)
        print(f"[FAIL] Missing \\includegraphics files ({len(missing_figures)}):")
        for item in missing_figures:
            print(f"  - {item['file']}:{item['line']} -> {item['target']}")
    else:
        print("[OK] All \\includegraphics targets exist.")

    if todos:
        hard_failures += len(todos)
        print(f"[FAIL] Unresolved TODO/TODO_EVIDENCE markers ({len(todos)}):")
        for item in todos:
            print(f"  - {item['file']}:{item['line']} -> {item['text']}")
    else:
        print("[OK] No TODO/TODO_EVIDENCE markers remaining.")

    ol_status = outline_audit["status"]
    if ol_status == "parse_error":
        hard_failures += 1
        print(f"[FAIL] extracted/outline_plan.json parse error: {outline_audit['parse_error']}")
    elif ol_status == "active":
        ol_total = int(outline_audit["total_issues"])
        if ol_total == 0:
            print("[OK] Active outline_plan.json coverage verified.")
        else:
            tag = "[FAIL]" if args.strict_outline else "[WARN]"
            if args.strict_outline:
                hard_failures += ol_total
            print(f"{tag} outline_plan.json coverage gaps ({ol_total}):")
            for item in outline_audit["missing_ledger_ids"]:
                print(f"  - {item['section']}: missing ledger ID {item['ledger_id']}")
            for item in outline_audit["missing_bib_citations"]:
                print(f"  - {item['section']}: planned citation missing from references.bib: {item['key']}")
            for item in outline_audit["uncited_plan_citations"]:
                print(f"  - {item['section']}: planned citation not cited in target section: {item['key']}")
            for item in outline_audit["missing_planned_figures"]:
                print(f"  - {item['section']}: planned figure missing: {item['target']}")
            for item in outline_audit["missing_planned_tables"]:
                print(f"  - {item['section']}: planned table label missing: {item['label']}")
            for item in outline_audit["visual_artifact_issues"]:
                print(f"  - visual_artifact {item['id']}: {item['detail']}")
    elif ol_status == "template":
        print("[OK] outline_plan.json is in template mode (skipped).")

    if esm_issues:
        hard_failures += len(esm_issues)
        print(f"[FAIL] ESM draft leftovers ({len(esm_issues)}):")
        for item in esm_issues:
            print(f"  - {item['file']}:{item['line']} [{item['match']}] -> {item['text']}")

    pkg_placeholders = md_audit["submission_placeholders"]
    if pkg_placeholders:
        hard_failures += len(pkg_placeholders)
        print(f"[FAIL] Submission package unresolved placeholders ({len(pkg_placeholders)}):")
        for item in pkg_placeholders:
            print(f"  - {item['file']}:{item['line']} [{item['match']}] -> {item['text']}")

    title_mismatches = md_audit["title_mismatches"]
    if title_mismatches:
        hard_failures += len(title_mismatches)
        print(f"[FAIL] Submission package title mismatch vs main.tex ({len(title_mismatches)}):")
        for item in title_mismatches:
            print(f"  - {item['file']}: expected '{item['expected_title']}'")

    sub_ai = md_audit["submission_ai_hits"]
    if sub_ai:
        print(f"[WARN] Submission/ESM AI-tell phrasing hits ({len(sub_ai)}):")
        for item in sub_ai:
            print(f"  - {item['file']}:{item['line']} -> {item['text']}")

    sub_oc = md_audit["submission_overclaim_hits"]
    if sub_oc:
        print(f"[WARN] Submission/ESM over-claim verb hits ({len(sub_oc)}):")
        for item in sub_oc:
            print(f"  - {item['file']}:{item['line']} -> {item['text']}")

    sub_unled = md_audit["submission_unledgered_decimals"]
    if sub_unled:
        print(f"[WARN] Submission/ESM decimals NOT matching data_ledger.md ({len(sub_unled)}):")
        for num, files in sub_unled.items():
            print(f"  - {num} ({', '.join(files)})")

    sub_unecho = md_audit["submission_unechoed_decimals"]
    if sub_unecho:
        print(f"[WARN] Cover/Highlights/GA decimals NOT echoed in manuscript/ ({len(sub_unecho)}):")
        for num, files in sub_unecho.items():
            print(f"  - {num} ({', '.join(files)})")

    user_todos = md_audit["user_todos"]
    if user_todos:
        if args.strict_user_todos:
            hard_failures += len(user_todos)
            print(f"[FAIL] Remaining TODO_USER markers ({len(user_todos)}):")
        else:
            print(f"[INFO] Remaining TODO_USER markers ({len(user_todos)}; pass --strict-user-todos before final upload):")
        for item in user_todos:
            print(f"  - {item['file']}:{item['line']} -> {item['text']}")

    if markdown_leaks:
        hard_failures += len(markdown_leaks)
        print(f"[FAIL] Raw Markdown syntax leaks inside .tex ({len(markdown_leaks)}):")
        for item in markdown_leaks:
            print(f"  - {item['file']}:{item['line']} [{item['kind']}] -> {item['text']}")

    if bib_hygiene_issues:
        print(f"[WARN] BibTeX corporate-author bracing warnings ({len(bib_hygiene_issues)}):")
        for item in bib_hygiene_issues:
            print(f"  - {item['key']} ({item['field']}): {item['reason']}")
    if bib_math_fields:
        print(f"[INFO] BibTeX fields containing LaTeX math '$' ({len(bib_math_fields)}; ensure .docx/.bbl exporters convert cleanly): {', '.join(i['key'] + ':' + i['field'] for i in bib_math_fields)}")

    if float_issues:
        print(f"[WARN] Float environments missing caption/label ({len(float_issues)}):")
        for item in float_issues:
            print(f"  - {item['file']}:{item['line']} ({item['env']}) missing {item['missing']}")
    if low_dpi_figures:
        print(f"[WARN] Low-DPI / low-width PNG figures ({len(low_dpi_figures)}):")
        for item in low_dpi_figures:
            print(f"  - {item['figure']}: {item['width_px']}x{item['height_px']} px, DPI={item['dpi']}")
    if unused_figures:
        print(f"[INFO] Unused files in manuscript/figures/ ({len(unused_figures)}): {', '.join(unused_figures)}")
    if abstract_orphans:
        print(f"[WARN] Abstract decimals not echoed in Results/Discussion/Conclusion ({len(abstract_orphans)}): {', '.join(abstract_orphans)}")
    if ai_hits:
        print(f"[WARN] AI-tell phrasing hits ({len(ai_hits)}):")
        for item in ai_hits:
            print(f"  - {item['file']}:{item['line']} -> {item['text']}")
    if overclaim_hits:
        print(f"[WARN] Over-claim verb hits ({len(overclaim_hits)}):")
        for item in overclaim_hits:
            print(f"  - {item['file']}:{item['line']} -> {item['text']}")
    if mixed_units:
        print(f"[WARN] Mixed unit families detected: {mixed_units}")
    if rounded_decimals:
        print(f"[INFO] Decimals matching data_ledger.md via rounding ({len(rounded_decimals)}): {', '.join(sorted(rounded_decimals))}")
    if unledgered_decimals:
        print(f"[WARN] Decimal numbers NOT matching data_ledger.md ({len(unledgered_decimals)}):")
        for num, files in sorted(unledgered_decimals.items()):
            print(f"  - {num} ({', '.join(sorted(set(files)))})")
    if unledgered_key_ints:
        print(f"[WARN] Key-quantity integers NOT found in data_ledger.md ({len(unledgered_key_ints)}):")
        for item in unledgered_key_ints:
            print(f"  - {item['file']}:{item['line']} [{item['kind']}] -> {item['match']}")
    if unused_bib:
        print(f"[INFO] Unused BibTeX entries ({len(unused_bib)}): {', '.join(unused_bib)}")

    print(f"=== Result: {'FAIL' if hard_failures else 'PASS'} (hard failures: {hard_failures}) ===")
    return 1 if hard_failures else 0


if __name__ == "__main__":
    sys.exit(main())
