#!/usr/bin/env python3
"""Deterministic LaTeX + BibTeX build, source hygiene, figure DPI, and log auditor."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple


MIKTEX_WINDOWS_DIRS = [
    Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "MiKTeX" / "miktex" / "bin" / "x64",
    Path(r"C:\Program Files\MiKTeX\miktex\bin\x64"),
]

GRAPHIC_EXTS = [".pdf", ".png", ".jpg", ".jpeg", ".eps"]


def resolve_tex_binary(name: str) -> Optional[str]:
    found = shutil.which(name)
    if found:
        return found
    for base in MIKTEX_WINDOWS_DIRS:
        candidate = base / f"{name}.exe"
        if candidate.is_file():
            return str(candidate)
    return None


def strip_tex_comment(line: str) -> str:
    """Strip unescaped % comment from a TeX line."""
    escaped = False
    for idx, ch in enumerate(line):
        if ch == "\\" and not escaped:
            escaped = True
            continue
        if ch == "%" and not escaped:
            return line[:idx]
        escaped = False
    return line


def collect_tex_sources(root_tex: Path, visited: Optional[set] = None) -> List[Path]:
    """Recursively gather root_tex and any \\input / \\include files."""
    if visited is None:
        visited = set()
    resolved = root_tex.resolve()
    if resolved in visited or not resolved.is_file():
        return []
    visited.add(resolved)
    files = [resolved]

    text = resolved.read_text(encoding="utf-8", errors="replace")
    base_dir = resolved.parent
    for raw_line in text.splitlines():
        line = strip_tex_comment(raw_line)
        for match in re.finditer(r"\\(?:input|include)\s*\{([^}]+)\}", line):
            rel = match.group(1).strip()
            candidate = base_dir / rel
            if not candidate.suffix:
                candidate = candidate.with_suffix(".tex")
            if not candidate.is_file():
                # Also try relative to original root dir when nested
                alt = root_tex.resolve().parent / rel
                if not alt.suffix:
                    alt = alt.with_suffix(".tex")
                if alt.is_file():
                    candidate = alt
            files.extend(collect_tex_sources(candidate, visited))
    return files


def extract_graphics_paths(tex_files: List[Path], root_dir: Path) -> List[Path]:
    paths = [root_dir]
    for tf in tex_files:
        text = tf.read_text(encoding="utf-8", errors="replace")
        for raw_line in text.splitlines():
            line = strip_tex_comment(raw_line)
            for match in re.finditer(r"\\graphicspath\s*\{((?:\{[^{}]*\}\s*)+)\}", line):
                for pmatch in re.finditer(r"\{([^}]+)\}", match.group(1)):
                    p = (root_dir / pmatch.group(1).strip()).resolve()
                    if p not in paths:
                        paths.append(p)
    return paths


def read_png_dpi(data: bytes) -> Tuple[Optional[int], Optional[int], Optional[float], Optional[float]]:
    if len(data) < 24 or data[:8] != b"\x89PNG\r\n\x1a\n":
        return None, None, None, None
    width, height = struct.unpack(">II", data[16:24])
    dpi_x = dpi_y = None
    pos = 8
    while pos + 8 <= len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        chunk_start = pos + 8
        chunk_end = chunk_start + length
        if chunk_end > len(data):
            break
        if ctype == b"pHYs" and length == 9:
            ppu_x, ppu_y, unit = struct.unpack(">IIB", data[chunk_start:chunk_end])
            if unit == 1:  # meters
                dpi_x = ppu_x * 0.0254
                dpi_y = ppu_y * 0.0254
            break
        pos = chunk_end + 4
    return width, height, dpi_x, dpi_y


def read_jpeg_dpi(data: bytes) -> Tuple[Optional[int], Optional[int], Optional[float], Optional[float]]:
    if len(data) < 4 or data[:2] != b"\xff\xd8":
        return None, None, None, None
    width = height = None
    dpi_x = dpi_y = None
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
        seg_start = pos + 2
        seg_end = pos + seg_len
        if seg_end > len(data):
            break
        if marker == 0xE0 and seg_len >= 16 and data[seg_start : seg_start + 5] == b"JFIF\x00":
            units = data[seg_start + 7]
            xd, yd = struct.unpack(">HH", data[seg_start + 8 : seg_start + 12])
            if units == 1 and xd > 0 and yd > 0:
                dpi_x, dpi_y = float(xd), float(yd)
            elif units == 2 and xd > 0 and yd > 0:
                dpi_x, dpi_y = xd * 2.54, yd * 2.54
        elif marker in (0xC0, 0xC1, 0xC2) and seg_len >= 7:
            height, width = struct.unpack(">HH", data[seg_start + 1 : seg_start + 5])
        pos = seg_end
    return width, height, dpi_x, dpi_y


def inspect_image_dpi(path: Path) -> Dict[str, object]:
    suffix = path.suffix.lower()
    info: Dict[str, object] = {"file": str(path), "format": suffix.lstrip("."), "dpi_min": None}
    if suffix not in (".png", ".jpg", ".jpeg"):
        # Vector formats (PDF/EPS) have infinite effective resolution
        info["vector"] = True
        return info
    data = path.read_bytes()
    if suffix == ".png":
        w, h, dx, dy = read_png_dpi(data)
    else:
        w, h, dx, dy = read_jpeg_dpi(data)
    if (dx is None or dy is None):
        try:
            from PIL import Image  # type: ignore

            with Image.open(path) as img:
                w, h = img.size
                dpi = img.info.get("dpi")
                if dpi and len(dpi) >= 2:
                    dx, dy = float(dpi[0]), float(dpi[1])
        except Exception:
            pass
    info["width_px"] = w
    info["height_px"] = h
    if dx is not None and dy is not None:
        info["dpi_x"] = round(dx, 1)
        info["dpi_y"] = round(dy, 1)
        info["dpi_min"] = round(min(dx, dy), 1)
    return info


def scan_bib_files(bib_files: List[Path]) -> Tuple[List[str], List[str]]:
    """Flag '@' inside % comment lines or stray '@' outside valid BibTeX entries."""
    errors: List[str] = []
    warnings: List[str] = []
    for bib in bib_files:
        if not bib.is_file():
            errors.append(f"Missing bibliography file: {bib}")
            continue
        text = bib.read_text(encoding="utf-8", errors="replace")
        depth = 0
        in_entry = False
        for lineno, line in enumerate(text.splitlines(), start=1):
            stripped = line.lstrip()
            if not in_entry and stripped.startswith("%"):
                if "@" in stripped:
                    errors.append(
                        f"BibTeX '@' inside comment line (BibTeX parses '@' even after '%'): "
                        f"{bib.name}:{lineno}"
                    )
                continue
            if not in_entry:
                # Check for stray '@' before or between entries
                for m in re.finditer(r"@", line):
                    after = line[m.end() :]
                    if not re.match(r"[A-Za-z]+\s*[{(]", after):
                        errors.append(f"Stray '@' outside valid entry: {bib.name}:{lineno}")
                    else:
                        in_entry = True
                        break
            if in_entry:
                depth += line.count("{") - line.count("}")
                if depth <= 0:
                    if depth < 0:
                        errors.append(f"Unbalanced braces in BibTeX file: {bib.name}:{lineno}")
                    depth = 0
                    in_entry = False
        if depth != 0:
            errors.append(f"Unclosed BibTeX entry braces at EOF: {bib.name}")
    return errors, warnings


def find_bib_files(tex_files: List[Path], root_dir: Path) -> List[Path]:
    bibs: List[Path] = []
    seen = set()
    for tf in tex_files:
        text = tf.read_text(encoding="utf-8", errors="replace")
        for raw_line in text.splitlines():
            line = strip_tex_comment(raw_line)
            for m in re.finditer(r"\\bibliography\s*\{([^}]+)\}", line):
                for part in m.group(1).split(","):
                    name = part.strip()
                    if not name:
                        continue
                    cand = (root_dir / name).resolve()
                    if not cand.suffix:
                        cand = cand.with_suffix(".bib")
                    if cand not in seen:
                        seen.add(cand)
                        bibs.append(cand)
            for m in re.finditer(r"\\addbibresource\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}", line):
                name = m.group(1).strip()
                cand = (root_dir / name).resolve()
                if cand not in seen:
                    seen.add(cand)
                    bibs.append(cand)
    return bibs


def resolve_graphic_file(ref: str, search_paths: List[Path]) -> Optional[Path]:
    ref_path = Path(ref.strip())
    cands = [ref_path] if ref_path.suffix else [Path(f"{ref.strip()}{ext}") for ext in GRAPHIC_EXTS]
    for base in search_paths:
        for cand in cands:
            full = (base / cand).resolve()
            if full.is_file():
                return full
    return None


def scan_graphics(
    tex_files: List[Path], root_dir: Path, min_dpi: int
) -> Tuple[List[str], List[str], List[Dict[str, object]]]:
    errors: List[str] = []
    warnings: List[str] = []
    records: List[Dict[str, object]] = []
    search_paths = extract_graphics_paths(tex_files, root_dir)
    seen = set()
    for tf in tex_files:
        text = tf.read_text(encoding="utf-8", errors="replace")
        for raw_line in text.splitlines():
            line = strip_tex_comment(raw_line)
            for m in re.finditer(r"\\includegraphics\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}", line):
                ref = m.group(1).strip()
                resolved = resolve_graphic_file(ref, search_paths)
                if resolved is None:
                    errors.append(f"Missing graphic '{ref}' referenced in {tf.name}")
                    continue
                if resolved in seen:
                    continue
                seen.add(resolved)
                info = inspect_image_dpi(resolved)
                records.append(info)
                dpi_min = info.get("dpi_min")
                if not info.get("vector"):
                    if dpi_min is None:
                        warnings.append(f"No DPI metadata embedded in raster graphic: {resolved.name}")
                    elif float(dpi_min) < min_dpi:
                        errors.append(
                            f"Low-DPI graphic ({dpi_min} DPI < {min_dpi}): {resolved.name}"
                        )
    return errors, warnings, records


def parse_tex_log(log_path: Path, max_overfull_pt: float) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []
    if not log_path.is_file():
        errors.append(f"Missing LaTeX log file: {log_path}")
        return errors, warnings

    text = log_path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    for idx, line in enumerate(lines, start=1):
        if line.startswith("! "):
            errors.append(f"TeX error ({log_path.name}:{idx}): {line}")
        elif "Emergency stop" in line:
            errors.append(f"TeX emergency stop ({log_path.name}:{idx}): {line}")
        elif "Fatal error occurred" in line:
            errors.append(f"TeX fatal error ({log_path.name}:{idx}): {line}")
        elif re.search(r"LaTeX Warning: Reference `[^']*' on page .* undefined", line):
            errors.append(f"Undefined reference ({log_path.name}:{idx}): {line.strip()}")
        elif re.search(r"LaTeX Warning: Citation `[^']*' on page .* undefined", line):
            errors.append(f"Undefined citation ({log_path.name}:{idx}): {line.strip()}")
        elif re.search(r"Package natbib Warning: Citation `[^']*' on page .* undefined", line):
            errors.append(f"Undefined citation ({log_path.name}:{idx}): {line.strip()}")
        elif "There were undefined references" in line:
            errors.append(f"Undefined references summary ({log_path.name}:{idx})")
        elif "There were undefined citations" in line:
            errors.append(f"Undefined citations summary ({log_path.name}:{idx})")
        elif "multiply defined" in line or "multiply-defined" in line:
            errors.append(f"Multiply-defined label ({log_path.name}:{idx}): {line.strip()}")
        elif line.startswith("Missing character: There is no"):
            errors.append(f"Missing font character ({log_path.name}:{idx}): {line.strip()}")
        elif line.startswith("Overfull \\hbox"):
            m = re.search(r"\(([0-9.]+)pt too wide\)", line)
            pt = float(m.group(1)) if m else 999.0
            if pt > max_overfull_pt:
                errors.append(
                    f"Overfull \\hbox {pt:.2f}pt > {max_overfull_pt:.2f}pt "
                    f"({log_path.name}:{idx}): {line.strip()}"
                )
            else:
                warnings.append(
                    f"Minor Overfull \\hbox {pt:.2f}pt ({log_path.name}:{idx}): {line.strip()}"
                )
        elif line.startswith("Overfull \\vbox"):
            errors.append(f"Overfull \\vbox ({log_path.name}:{idx}): {line.strip()}")
    return errors, warnings


def parse_blg_log(blg_path: Path) -> Tuple[List[str], List[str]]:
    errors: List[str] = []
    warnings: List[str] = []
    if not blg_path.is_file():
        return errors, warnings
    text = blg_path.read_text(encoding="utf-8", errors="replace")
    for idx, line in enumerate(text.splitlines(), start=1):
        if line.startswith("Warning--"):
            errors.append(f"BibTeX warning ({blg_path.name}:{idx}): {line.strip()}")
        elif re.search(
            r"(I found no |I couldn't open |Repeated entry|Illegal |---line \d+|You can't pop|error message)",
            line,
            re.IGNORECASE,
        ):
            errors.append(f"BibTeX error ({blg_path.name}:{idx}): {line.strip()}")
    return errors, warnings


def run_cmd(cmd: List[str], cwd: Path) -> Tuple[int, str]:
    proc = subprocess.run(
        cmd,
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return proc.returncode, proc.stdout


def compile_latex_4pass(tex_path: Path, engine: str, has_bib: bool) -> List[str]:
    errors: List[str] = []
    engine_bin = resolve_tex_binary(engine)
    if not engine_bin:
        return [f"LaTeX engine '{engine}' not found on PATH or standard MiKTeX directories."]
    bibtex_bin = resolve_tex_binary("bibtex") if has_bib else None
    if has_bib and not bibtex_bin:
        return ["'bibtex' not found on PATH or standard MiKTeX directories."]

    cwd = tex_path.parent
    stem = tex_path.stem
    steps: List[Tuple[str, List[str]]] = [
        ("pass1", [engine_bin, "-interaction=nonstopmode", "-halt-on-error", tex_path.name])
    ]
    if has_bib and bibtex_bin:
        steps.append(("bibtex", [bibtex_bin, stem]))
    steps.append(("pass2", [engine_bin, "-interaction=nonstopmode", "-halt-on-error", tex_path.name]))
    steps.append(("pass3", [engine_bin, "-interaction=nonstopmode", "-halt-on-error", tex_path.name]))

    for label, cmd in steps:
        rc, out = run_cmd(cmd, cwd)
        if rc != 0:
            tail = "\n".join(out.splitlines()[-25:])
            errors.append(f"Build step '{label}' failed (exit {rc}). Tail:\n{tail}")
            break
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit LaTeX/BibTeX build, logs, and figure DPI.")
    parser.add_argument("tex_file", help="Path to main .tex file")
    parser.add_argument("--compile", action="store_true", help="Run 4-pass compile before auditing")
    parser.add_argument(
        "--engine",
        choices=["pdflatex", "xelatex", "lualatex"],
        default="pdflatex",
        help="TeX engine for --compile",
    )
    parser.add_argument(
        "--max-overfull-pt",
        type=float,
        default=1.0,
        help="Fail on Overfull \\hbox wider than this threshold in pt (default: 1.0)",
    )
    parser.add_argument(
        "--min-dpi",
        type=int,
        default=300,
        help="Minimum allowed DPI for raster figures (default: 300)",
    )
    parser.add_argument("--json", dest="json_out", help="Optional JSON report output path")
    args = parser.parse_args()

    tex_path = Path(args.tex_file).resolve()
    if not tex_path.is_file():
        print(f"[ERROR] .tex file not found: {tex_path}", file=sys.stderr)
        return 1

    root_dir = tex_path.parent
    tex_files = collect_tex_sources(tex_path)
    bib_files = find_bib_files(tex_files, root_dir)

    errors: List[str] = []
    warnings: List[str] = []

    bib_errs, bib_warns = scan_bib_files(bib_files)
    errors.extend(bib_errs)
    warnings.extend(bib_warns)

    gfx_errs, gfx_warns, gfx_records = scan_graphics(tex_files, root_dir, args.min_dpi)
    errors.extend(gfx_errs)
    warnings.extend(gfx_warns)

    if args.compile:
        build_errs = compile_latex_4pass(tex_path, args.engine, has_bib=bool(bib_files))
        errors.extend(build_errs)

    log_path = root_dir / f"{tex_path.stem}.log"
    blg_path = root_dir / f"{tex_path.stem}.blg"
    pdf_path = root_dir / f"{tex_path.stem}.pdf"

    log_errs, log_warns = parse_tex_log(log_path, args.max_overfull_pt)
    errors.extend(log_errs)
    warnings.extend(log_warns)

    if bib_files:
        blg_errs, blg_warns = parse_blg_log(blg_path)
        errors.extend(blg_errs)
        warnings.extend(blg_warns)

    if not pdf_path.is_file():
        errors.append(f"Compiled PDF missing: {pdf_path}")

    status = "PASS" if not errors else "FAIL"
    report = {
        "status": status,
        "tex_file": str(tex_path),
        "pdf_exists": pdf_path.is_file(),
        "pdf_bytes": pdf_path.stat().st_size if pdf_path.is_file() else 0,
        "tex_sources_checked": len(tex_files),
        "bib_files_checked": [str(b) for b in bib_files],
        "graphics_checked": gfx_records,
        "error_count": len(errors),
        "warning_count": len(warnings),
        "errors": errors,
        "warnings": warnings,
    }

    if args.json_out:
        out_path = Path(args.json_out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    print(f"LaTeX QA Status: {status}")
    print(f"  Main TeX     : {tex_path}")
    print(f"  TeX sources  : {len(tex_files)} | Bib files: {len(bib_files)} | Graphics: {len(gfx_records)}")
    print(f"  PDF exists   : {report['pdf_exists']} ({report['pdf_bytes']:,} bytes)")
    print(f"  Errors       : {len(errors)} | Warnings: {len(warnings)}")
    for e in errors:
        print(f"  [FAIL] {e}")
    for w in warnings:
        print(f"  [WARN] {w}")

    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
