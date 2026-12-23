#!/usr/bin/env python3
r"""Lossless upgrade tool for existing sci-paper-workflow-template projects.

Upgrades engine files (.agents/skills/, .agents/third_party_licenses/, GEMINI.md,
README.md, THIRD_PARTY_SKILLS.md, REVIEW/RESPONSE templates, missing submission/
templates, and reviews/locked_decisions.md) from a newer template directory,
.zip bundle, or directly from GitHub — while strictly preserving all user paper
assets (inputs/, extracted/, manuscript/, logs/, custom scripts/, active
submission files, and all review_round_* / response_round_* logs).

Usage examples:
  # 1. Online upgrade from GitHub latest main into an existing paper folder:
  python scripts/upgrade_template.py --target "C:\path\to\my-paper" --from-github

  # 2. Offline upgrade from downloaded sci-paper-workflow-template.zip:
  python scripts/upgrade_template.py --target "C:\path\to\my-paper" --from-zip "C:\path\to\sci-paper-workflow-template.zip"

  # 3. Preview without writing anything:
  python scripts/upgrade_template.py --target "C:\path\to\my-paper" --from-zip "..." --dry-run
"""

from __future__ import annotations

import argparse
import datetime as dt
import io
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

DEFAULT_GITHUB_ZIP = (
    "https://github.com/destinYU006/sci-paper-workflow-template/archive/refs/heads/main.zip"
)

PROTECTED_CUSTOMIZABLE = ("GEMINI.md", "reviews/CROSS_MODEL_PROMPT.md")
ALWAYS_UPDATE_FILES = (
    "README.md",
    "README_en.md",
    "THIRD_PARTY_SKILLS.md",
    "reviews/REVIEW_TEMPLATE.md",
    "reviews/RESPONSE_TEMPLATE.md",
    "scripts/upgrade_template.py",
    "benchmark/README.md",
    "benchmark/run_benchmark.py",
)
ADD_IF_MISSING_FILES = (
    "reviews/locked_decisions.md",
    "extracted/outline_plan.json",
    "inputs/raw_notes/README.md",
)


def is_git_modified(repo_root: Path, rel_path: str) -> bool:
    if not (repo_root / ".git").exists():
        return False
    res = subprocess.run(
        ["git", "-C", str(repo_root), "status", "--porcelain", "--", rel_path],
        capture_output=True,
        text=True,
    )
    return bool(res.stdout.strip())


def resolve_template_root(extract_dir: Path) -> Path:
    if (extract_dir / ".agents" / "skills").is_dir():
        return extract_dir
    for child in extract_dir.iterdir():
        if child.is_dir() and (child / ".agents" / "skills").is_dir():
            return child
    raise FileNotFoundError(f"Could not find .agents/skills inside {extract_dir}")


def load_source(args: argparse.Namespace, temp_dir: Path) -> Path:
    if args.from_dir:
        return resolve_template_root(Path(args.from_dir).resolve())
    if args.from_zip:
        zpath = Path(args.from_zip).resolve()
        with zipfile.ZipFile(zpath, "r") as zf:
            zf.extractall(temp_dir)
        return resolve_template_root(temp_dir)
    if args.from_github:
        print(f"Downloading latest template from {args.github_url} ...")
        req = urllib.request.Request(args.github_url, headers={"User-Agent": "sci-paper-upgrader"})
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = resp.read()
        with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
            zf.extractall(temp_dir)
        return resolve_template_root(temp_dir)
    raise ValueError("Specify one of --from-dir, --from-zip, or --from-github.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Losslessly upgrade an existing SCI paper project.")
    parser.add_argument("--target", default=".", help="Existing paper project directory to upgrade.")
    src_group = parser.add_mutually_exclusive_group(required=True)
    src_group.add_argument("--from-dir", help="Path to newer unpacked template folder.")
    src_group.add_argument("--from-zip", help="Path to newer sci-paper-workflow-template.zip.")
    src_group.add_argument("--from-github", action="store_true", help="Download latest main.zip from GitHub.")
    parser.add_argument("--github-url", default=DEFAULT_GITHUB_ZIP, help="Override GitHub zip URL.")
    parser.add_argument("--dry-run", action="store_true", help="Preview changes without modifying target.")
    parser.add_argument("--force-overwrite-custom", action="store_true", help="Overwrite even locally modified GEMINI.md / CROSS_MODEL_PROMPT.md.")
    parser.add_argument("--no-audit", action="store_true", help="Skip running numeric_consistency.py after upgrade.")
    args = parser.parse_args()

    target = Path(args.target).resolve()
    if not target.is_dir():
        print(f"[ERROR] Target directory does not exist: {target}")
        return 1

    with tempfile.TemporaryDirectory(prefix="sci_tpl_upg_") as td:
        src = load_source(args, Path(td))
        timestamp = dt.datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_dir = target / "reviews" / f"upgrade_backup_{timestamp}"

        actions: list[tuple[str, str]] = []

        # 1. Replace .agents/skills & .agents/third_party_licenses
        for sub in (".agents/skills", ".agents/third_party_licenses"):
            src_sub = src / sub
            dst_sub = target / sub
            if src_sub.is_dir():
                actions.append(("REPLACE_DIR", sub))
                if not args.dry_run:
                    if dst_sub.exists():
                        backup_dir.mkdir(parents=True, exist_ok=True)
                        shutil.copytree(dst_sub, backup_dir / sub, dirs_exist_ok=True)
                        shutil.rmtree(dst_sub)
                    dst_sub.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copytree(src_sub, dst_sub)

        # 2. Always-update engine/doc files
        for rel in ALWAYS_UPDATE_FILES:
            sfile = src / rel
            dfile = target / rel
            if sfile.is_file():
                actions.append(("UPDATE_FILE", rel))
                if not args.dry_run:
                    if dfile.is_file():
                        bfile = backup_dir / rel
                        bfile.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(dfile, bfile)
                    dfile.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(sfile, dfile)

        # 3. Protected customizable files (GEMINI.md, reviews/CROSS_MODEL_PROMPT.md)
        for rel in PROTECTED_CUSTOMIZABLE:
            sfile = src / rel
            dfile = target / rel
            if not sfile.is_file():
                continue
            modified = dfile.is_file() and is_git_modified(target, rel)
            if modified and not args.force_overwrite_custom:
                side_rel = str(Path(rel).with_suffix(".new" + Path(rel).suffix)).replace("\\", "/")
                actions.append(("SIDE_BY_SIDE_CUSTOM", f"{rel} modified locally -> wrote {side_rel}"))
                if not args.dry_run:
                    shutil.copy2(sfile, target / side_rel)
            else:
                actions.append(("UPDATE_FILE", rel))
                if not args.dry_run:
                    if dfile.is_file():
                        bfile = backup_dir / rel
                        bfile.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(dfile, bfile)
                    dfile.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(sfile, dfile)

        # 4. Add-if-missing files (locked_decisions.md + missing submission templates)
        add_candidates = list(ADD_IF_MISSING_FILES)
        sub_dir = src / "submission"
        if sub_dir.is_dir():
            for f in sorted(sub_dir.iterdir()):
                if f.is_file():
                    add_candidates.append(f"submission/{f.name}")

        for rel in add_candidates:
            sfile = src / rel
            dfile = target / rel
            if sfile.is_file():
                if not dfile.exists():
                    actions.append(("ADD_NEW", rel))
                    if not args.dry_run:
                        dfile.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(sfile, dfile)
                else:
                    actions.append(("PRESERVED_EXISTING", rel))

        print(f"=== Lossless Template Upgrade ({'DRY-RUN' if args.dry_run else 'APPLIED'}) ===")
        print(f"Source: {src}")
        print(f"Target: {target}")
        for kind, detail in actions:
            print(f"  [{kind}] {detail}")
        if not args.dry_run and backup_dir.exists():
            print(f"Backup of overwritten engine files saved to: {backup_dir}")
        print("User directories strictly untouched: inputs/, extracted/, manuscript/, logs/, custom scripts/, review_round_*, response_round_*.")

    if not args.dry_run and not args.no_audit:
        audit_script = target / ".agents" / "skills" / "numeric-audit" / "scripts" / "numeric_consistency.py"
        if audit_script.is_file():
            print("\nRunning post-upgrade numeric_consistency.py ...")
            res = subprocess.run([sys.executable, str(audit_script), "--root", str(target)])
            return res.returncode

    return 0


if __name__ == "__main__":
    sys.exit(main())
