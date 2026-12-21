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
    r"\bgame[- ]changing\b",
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
    r"\b(?:novel|landmark|remarkable|dramatic(?:ally)?|striking(?:ly)?|revolutioniz(?:e|es|ed|ing)|unprecedented|innovative)\b",
]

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


def inspect_esm_leftovers(manuscript_dir: Path) -> list[dict[str, object]]:
    """Scan Electronic_Supplementary_Material.md (if present) for draft leftovers."""
    esm_path = manuscript_dir / "Electronic_Supplementary_Material.md"
    if not esm_path.is_file():
        return []
    hits: list[dict[str, object]] = []
    pat = re.compile(r"(TODO_EVIDENCE|\bTODO\b|\bTBD\b|\bXXX\b|omitted from the text extract)", re.IGNORECASE)
    for ln_no, line in enumerate(esm_path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
        m = pat.search(line)
        if m:
            hits.append({"file": esm_path.name, "line": ln_no, "match": m.group(0), "text": line.strip()[:160]})
    return hits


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


def main() -> int:
    parser = argparse.ArgumentParser(description="Enhanced audit for SCI manuscript consistency.")
    parser.add_argument("--root", default=".", help="Project root directory.")
    parser.add_argument("--json", dest="json_out", help="Optional path to write JSON report.")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    manuscript_dir = root / "manuscript"
    figures_dir = manuscript_dir / "figures"
    bib_path = root / "inputs" / "literature" / "references.bib"
    ledger_path = root / "extracted" / "data_ledger.md"

    tex_files = sorted(manuscript_dir.rglob("*.tex")) if manuscript_dir.exists() else []
    bib_keys = parse_bib_keys(bib_path)
    ledger_dec_strs, ledger_dec_vals, ledger_ints = parse_ledger_values(ledger_path)

    cited_keys: dict[str, list[str]] = {}
    citation_contexts: list[dict[str, object]] = []
    labels: set[str] = set()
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
                        citation_contexts.append({
                            "key": k,
                            "file": rel,
                            "line": line_no,
                            "sentence": line.strip(),
                        })

        # Labels & refs
        for match in re.finditer(r"\\label\{([^}]+)\}", clean):
            labels.add(match.group(1).strip())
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
    esm_issues = inspect_esm_leftovers(manuscript_dir)

    report = {
        "files_scanned": [tf.relative_to(root).as_posix() for tf in tex_files],
        "bib_keys_count": len(bib_keys),
        "cited_keys_count": len(cited_keys),
        "missing_citations": missing_cites,
        "unused_bib_keys": unused_bib,
        "bib_hygiene_issues": bib_hygiene_issues,
        "bib_math_fields": bib_math_fields,
        "esm_issues": esm_issues,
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

    if esm_issues:
        hard_failures += len(esm_issues)
        print(f"[FAIL] ESM draft leftovers ({len(esm_issues)}):")
        for item in esm_issues:
            print(f"  - {item['file']}:{item['line']} [{item['match']}] -> {item['text']}")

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
