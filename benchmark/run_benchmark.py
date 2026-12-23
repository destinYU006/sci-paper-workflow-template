#!/usr/bin/env python3
"""Self-contained regression benchmark suite for sci-paper-workflow-template.

Runs 5 deterministic checks entirely inside temporary directories (never alters
the template repository). Uses Python 3 standard library only.
"""

from __future__ import annotations

import argparse
import json
import struct
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
NUMERIC_AUDIT = REPO_ROOT / ".agents" / "skills" / "numeric-audit" / "scripts" / "numeric_consistency.py"
SUBMISSION_QA = REPO_ROOT / ".agents" / "skills" / "numeric-audit" / "scripts" / "submission_qa.py"
VERIFY_BIB = REPO_ROOT / ".agents" / "skills" / "reference-checking" / "scripts" / "verify_bib_api.py"
GATE_CHECK = REPO_ROOT / ".agents" / "skills" / "red-team-reviewer" / "scripts" / "gate_regression_check.py"
BUILD_PROMPT = REPO_ROOT / ".agents" / "skills" / "scifig-scientific-figure" / "scripts" / "build_figure_prompt.py"
UPGRADE_SCRIPT = REPO_ROOT / "scripts" / "upgrade_template.py"


def _png_chunk(chunk_type: bytes, data: bytes) -> bytes:
    crc = zlib.crc32(chunk_type + data) & 0xFFFFFFFF
    return struct.pack(">I", len(data)) + chunk_type + data + struct.pack(">I", crc)


def make_300dpi_png(path: Path, width: int = 32, height: int = 32) -> None:
    """Create a valid minimal RGB PNG with 300 DPI pHYs metadata (11811 px/m)."""
    raw_rows = b"".join(b"\x00" + (b"\xff\xff\xff" * width) for _ in range(height))
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    phys = struct.pack(">IIB", 11811, 11811, 1)
    idat = zlib.compress(raw_rows)
    png_bytes = (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"pHYs", phys)
        + _png_chunk(b"IDAT", idat)
        + _png_chunk(b"IEND", b"")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png_bytes)


def _run(cmd: list[str], cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def _write_gold_project(root: Path) -> None:
    title = "Uncertainty Quantification of Hemolysis in a Catheter Pump"
    _write(
        root / "extracted" / "data_ledger.md",
        "\n".join([
            "# Data Ledger",
            "| ID | Category | Metric | Value | Uncertainty | Source | Status | Notes |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            "| D-001 | Operating_Condition | Flow rate | 4.20 L/min | +/- 0.10 | inputs/data/loop.csv:2 | verified | Nominal |",
            "| D-002 | Hemolysis_Exp | NIH | 0.042 g/100L | 95% CI 0.038--0.046 | inputs/data/loop.csv:3 | verified | n = 5 |",
            "| D-003 | CFD_Setup | Speed | 1800 RPM | exact | inputs/data/setup.txt:4 | verified | Steady MRF |",
            "| D-004 | Mesh_VV | Cells | 3200000 cells | exact | inputs/data/mesh.log:1 | verified | Fine mesh |",
        ]),
    )
    _write(
        root / "inputs" / "literature" / "references.bib",
        "\n".join([
            "@misc{fda2024guidance,",
            "  author = {{U.S. Food and Drug Administration}},",
            "  title = {Bench Testing Guidance for Catheter Blood Pumps},",
            "  year = {2024},",
            "  doi = {10.1000/fda.2024}",
            "}",
            "",
            "@article{smith2023hemolysis,",
            "  author = {Smith, John and Lee, Alice},",
            "  title = {Shear-Induced Hemolysis Modeling in Axial Pumps},",
            "  journal = {Artificial Organs},",
            "  year = {2023},",
            "  pages = {10--20},",
            "  doi = {10.1000/smith.2023}",
            "}",
        ]),
    )
    make_300dpi_png(root / "manuscript" / "figures" / "fig_flow.png")
    _write(
        root / "manuscript" / "main.tex",
        "\n".join([
            r"\documentclass[11pt]{article}",
            rf"\title{{{title}}}",
            r"\begin{document}",
            r"\maketitle",
            r"\input{sections/00_abstract}",
            r"\input{sections/01_introduction}",
            r"\input{sections/02_methods}",
            r"\input{sections/03_results}",
            r"\input{sections/04_discussion}",
            r"\input{sections/05_conclusion}",
            r"\end{document}",
        ]),
    )
    _write(
        root / "manuscript" / "sections" / "00_abstract.tex",
        "At 4.20 L/min and 1800 RPM, predicted NIH was 0.042 g/100L (n=5). Conditional sensitivity remained bounded.",
    )
    _write(
        root / "manuscript" / "sections" / "01_introduction.tex",
        "This study evaluates CFD hemolysis uncertainty in a catheter blood pump.",
    )
    _write(
        root / "manuscript" / "sections" / "02_methods.tex",
        "\n".join([
            r"Protocol followed regulatory guidance \cite{fda2024guidance} on a 3200000 cells mesh.",
            r"\begin{figure}[htbp]",
            r"\centering",
            r"\includegraphics[width=\linewidth]{figures/fig_flow.png}",
            r"\caption{Workflow diagram.}\label{fig:flow}",
            r"\end{figure}",
            r"\begin{table}[htbp]",
            r"\caption{Operating setup.}\label{tab:setup}",
            r"\begin{tabular}{ll}Q & 4.20 L/min\\\end{tabular}",
            r"\end{table}",
        ]),
    )
    _write(
        root / "manuscript" / "sections" / "03_results.tex",
        r"Consistent with prior modeling \cite{smith2023hemolysis}, at 4.20 L/min and 1800 RPM the mean NIH reached 0.042 g/100L (n=5).",
    )
    _write(
        root / "manuscript" / "sections" / "04_discussion.tex",
        "Dispersion reflects input variability rather than external clinical accuracy.",
    )
    _write(
        root / "manuscript" / "sections" / "05_conclusion.tex",
        "Observed NIH of 0.042 g/100L at 4.20 L/min remained consistent with the bounded uncertainty interval.",
    )
    _write(
        root / "extracted" / "outline_plan.json",
        json.dumps(
            {
                "schema_version": "1.0",
                "status": "active",
                "working_title": title,
                "research_question": "What is the UQ-bounded NIH at nominal flow?",
                "sections": [
                    {
                        "file": "manuscript/sections/02_methods.tex",
                        "goal": "Methods and setup",
                        "required_ledger_ids": ["D-004"],
                        "required_citations": ["fda2024guidance"],
                        "planned_figures": ["fig:flow"],
                        "planned_tables": ["tab:setup"],
                        "writing_constraints": [],
                    },
                    {
                        "file": "manuscript/sections/03_results.tex",
                        "goal": "Main results",
                        "required_ledger_ids": ["D-001", "D-002", "D-003"],
                        "required_citations": ["smith2023hemolysis"],
                        "planned_figures": [],
                        "planned_tables": [],
                        "writing_constraints": [],
                    },
                ],
                "literature_search_directions": [],
                "visual_artifacts": [
                    {
                        "id": "FIG-1",
                        "kind": "flowchart",
                        "file": "manuscript/figures/fig_flow.png",
                        "label": "fig:flow",
                        "target_section": "manuscript/sections/02_methods.tex",
                        "source_data": "conceptual",
                        "uncertainty_basis": "n/a",
                        "skill": "scifig-scientific-figure",
                    }
                ],
            },
            indent=2,
        ),
    )
    _write(
        root / "submission" / "package" / "cover_letter.md",
        f"# Cover Letter\n\nWe submit the manuscript titled \"{title}\". At 4.20 L/min, NIH was 0.042 g/100L; conditional sensitivity remained bounded.\n",
    )
    _write(
        root / "submission" / "package" / "title_page.md",
        f"# Title Page\n\nTitle: {title}\n\nNumber of figures: 1\nNumber of tables: 1\nNumber of references: 2\n",
    )
    _write(
        root / "submission" / "package" / "highlights.md",
        "\n".join([
            "# Highlights",
            "- Evaluated CFD hemolysis uncertainty at 4.20 L/min.",
            "- Mean NIH reached 0.042 g/100L under nominal pump speed.",
            "- Conditional sensitivity remained bounded within reported intervals.",
        ]) + "\n",
    )
    _write(
        root / "submission" / "package" / "declarations.md",
        "# Declarations\n\nNo competing interests are reported by the authors.\n",
    )


def case_pass_gold_manuscript() -> tuple[bool, str]:
    with tempfile.TemporaryDirectory(prefix="sci_bm_gold_") as td:
        root = Path(td)
        _write_gold_project(root)
        r1 = _run([sys.executable, str(NUMERIC_AUDIT), "--root", str(root), "--strict-outline", "--strict-user-todos"])
        r2 = _run([
            sys.executable, str(SUBMISSION_QA), "--root", str(root),
            "--highlights-max-chars", "85", "--strict-user-todos",
        ])
        r3 = _run([
            sys.executable, str(VERIFY_BIB), "--bib", str(root / "inputs" / "literature" / "references.bib"), "--offline",
        ])
        ok = r1.returncode == 0 and r2.returncode == 0 and r3.returncode == 0
        detail = f"numeric={r1.returncode}, submission_qa={r2.returncode}, verify_bib={r3.returncode}"
        if not ok:
            detail += f"\n--- numeric ---\n{r1.stdout}{r1.stderr}\n--- sub_qa ---\n{r2.stdout}{r2.stderr}\n--- bib ---\n{r3.stdout}{r3.stderr}"
        return ok, detail


def case_fail_hallucination_and_drift() -> tuple[bool, str]:
    with tempfile.TemporaryDirectory(prefix="sci_bm_fail_") as td:
        root = Path(td)
        _write_gold_project(root)
        # Inject multiple defects
        _write(
            root / "inputs" / "literature" / "references.bib",
            "\n".join([
                "@misc{fda2024guidance,",
                "  author = {U.S. Food and Drug Administration},",
                "  title = {Bench Testing Guidance for Catheter Blood Pumps},",
                "  year = {2024},",
                "  doi = {10.1000/fda.2024}",
                "}",
            ]),
        )
        _write(
            root / "manuscript" / "sections" / "03_results.tex",
            r"We delve into a novel model that proves 99.2\% accuracy \cite{ghost2026}.",
        )
        _write(
            root / "submission" / "package" / "cover_letter.md",
            "# Cover Letter\n\nWe submit \"Completely Different Stale Title\".\n",
        )
        _write(
            root / "submission" / "package" / "highlights.md",
            "\n".join([
                "- This highlight bullet is intentionally way longer than the strict eighty-five character publisher limit.",
                "- Second short bullet.",
                "- Third short bullet.",
            ]) + "\n",
        )
        plan = json.loads((root / "extracted" / "outline_plan.json").read_text(encoding="utf-8"))
        plan["sections"][1]["planned_figures"] = ["fig:missing_plot"]
        _write(root / "extracted" / "outline_plan.json", json.dumps(plan, indent=2))

        audit_json = root / "audit.json"
        bib_json = root / "bib.json"
        r1 = _run([
            sys.executable, str(NUMERIC_AUDIT), "--root", str(root),
            "--strict-outline", "--json", str(audit_json),
        ])
        r2 = _run([
            sys.executable, str(SUBMISSION_QA), "--root", str(root), "--highlights-max-chars", "85",
        ])
        r3 = _run([
            sys.executable, str(VERIFY_BIB), "--bib", str(root / "inputs" / "literature" / "references.bib"),
            "--offline", "--json", str(bib_json),
        ])

        adata = json.loads(audit_json.read_text(encoding="utf-8"))
        bdata = json.loads(bib_json.read_text(encoding="utf-8"))
        corp_flagged = any(w["kind"] == "corporate_author_unbraced" for w in bdata["hygiene"]["warnings"])
        checks = {
            "numeric_exit_1": r1.returncode == 1,
            "submission_exit_1": r2.returncode == 1,
            "missing_cite": "ghost2026" in adata["missing_citations"],
            "unledgered_99_2": "99.2" in adata["unledgered_decimals"],
            "ai_tell_hit": len(adata["ai_tell_hits"]) >= 1,
            "overclaim_hit": len(adata["overclaim_hits"]) >= 1,
            "title_mismatch": len(adata["submission_audit"]["title_mismatches"]) >= 1,
            "bib_corp_warn_numeric": len(adata["bib_hygiene_issues"]) >= 1,
            "outline_gap": adata["outline_plan_audit"]["total_issues"] >= 1,
            "bib_corp_warn_verifier": corp_flagged,
        }
        ok = all(checks.values())
        return ok, ", ".join(f"{k}={v}" for k, v in checks.items())


def case_gate_regression_scenarios() -> tuple[bool, str]:
    with tempfile.TemporaryDirectory(prefix="sci_bm_gate_") as td:
        root = Path(td)
        rev1 = root / "review_round_1.md"
        rev2_good = root / "review_round_2_good.md"
        rev2_bad = root / "review_round_2_bad.md"

        _write(rev1, "\n".join([
            "# Review 1",
            "- **Simulated Editorial Verdict**: `Major Revision`",
            "| Vector | Audit Dimension | Status | Evidence |",
            "| :--- | :--- | :---: | :--- |",
            "| **P1** | Coupling | `PARTIAL` | ok |",
            "| **P2** | DiD | `PASS` | ok |",
            "| **P3** | Parity | `PASS` | ok |",
            "| **P4** | Multiplicity | `N/A` | n/a |",
            "| ID | Severity | Type | Location | Issue | Fix Type | Plan |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            "| R1-01 | Major | Logic | sec3 | test | edit | fix |",
            "| R1-02 | Minor | Writing | sec4 | test | edit | fix |",
        ]))
        _write(rev2_good, "\n".join([
            "# Review 2 Good",
            "- **Simulated Editorial Verdict**: `Minor Revision`",
            "| Vector | Audit Dimension | Status | Evidence |",
            "| :--- | :--- | :---: | :--- |",
            "| **P1** | Coupling | `PASS` | fixed |",
            "| **P2** | DiD | `PASS` | ok |",
            "| **P3** | Parity | `PASS` | ok |",
            "| **P4** | Multiplicity | `N/A` | n/a |",
            "| ID | Severity | Type | Location | Issue | Fix Type | Plan |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            "| R2-01 | Minor | Writing | sec4 | polish | edit | fix |",
        ]))
        _write(rev2_bad, "\n".join([
            "# Review 2 Regressed",
            "- **Simulated Editorial Verdict**: `Major Revision`",
            "| Vector | Audit Dimension | Status | Evidence |",
            "| :--- | :--- | :---: | :--- |",
            "| **P1** | Coupling | `PASS` | fixed |",
            "| **P2** | DiD | `PASS` | ok |",
            "| **P3** | Parity | `PARTIAL` | dropped caveat |",
            "| **P4** | Multiplicity | `N/A` | n/a |",
            "| ID | Severity | Type | Location | Issue | Fix Type | Plan |",
            "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
            "| R2-01 | Major | Logic | abstract | regression | edit | fix |",
        ]))

        r_good = _run([sys.executable, str(GATE_CHECK), "--prev", str(rev1), "--curr", str(rev2_good)])
        r_bad = _run([sys.executable, str(GATE_CHECK), "--prev", str(rev1), "--curr", str(rev2_bad)])
        ok = (
            r_good.returncode == 0
            and "Decision: KEEP" in r_good.stdout
            and r_bad.returncode == 2
            and "Decision: HALT_AND_REVERT" in r_bad.stdout
            and "P3: PASS -> PARTIAL" in r_bad.stdout
        )
        return ok, f"good_exit={r_good.returncode}, bad_exit={r_bad.returncode}"


def case_scifig_prompt_and_critic() -> tuple[bool, str]:
    r = _run([
        sys.executable,
        str(BUILD_PROMPT),
        "--topic", "CFD-UQ hemolysis V&V framework",
        "--flow", "Geometry -> Mesh GCI -> CFD+UQ -> V&V 20",
        "--keep", "GCI,ASME V&V 20,LSA*",
        "--revise-from", "fix overlapping dashed arrows in module 3",
        "--critic-checklist",
    ])
    out = r.stdout
    required = [
        "GCI,ASME V&V 20,LSA*",
        "Revision focus:",
        "fix overlapping dashed arrows in module 3",
        "[C1]", "[C2]", "[C3]", "[C4]", "[C5]", "[C6]",
    ]
    missing = [tok for tok in required if tok not in out]
    ok = r.returncode == 0 and not missing
    return ok, f"exit={r.returncode}, missing={missing}"


def case_lossless_upgrade_safety() -> tuple[bool, str]:
    with tempfile.TemporaryDirectory(prefix="sci_bm_upg_") as td:
        old = Path(td)
        _write(old / "GEMINI.md", "# Old GEMINI\n")
        _write(old / ".agents" / "skills" / "dummy" / "SKILL.md", "old skill\n")
        _write(old / "inputs" / "data" / "exp.csv", "case,nih\n1,0.042\n")
        _write(old / "extracted" / "data_ledger.md", "# User Ledger\nD-001 = 0.042\n")
        _write(old / "manuscript" / "sections" / "03_results.tex", "User results text 0.042.\n")
        _write(old / "logs" / "writing_log.md", "2026-01-01 initial entry\n")
        _write(old / "reviews" / "review_round_1.md", "# Old review round 1\n")

        _run(["git", "init"], cwd=old)
        _run(["git", "config", "user.email", "bench@example.com"], cwd=old)
        _run(["git", "config", "user.name", "Benchmark"], cwd=old)
        _run(["git", "add", "-A"], cwd=old)
        _run(["git", "commit", "-m", "baseline"], cwd=old)

        # Locally customize GEMINI.md after commit so upgrade must keep it and write GEMINI.new.md
        custom_gemini = "# Old GEMINI\nCustom local rule: keep me!\n"
        _write(old / "GEMINI.md", custom_gemini)

        res = _run([
            sys.executable, str(UPGRADE_SCRIPT),
            "--from-dir", str(REPO_ROOT),
            "--target", str(old),
            "--no-audit",
        ])

        checks = {
            "exit_0": res.returncode == 0,
            "exp_csv_preserved": (old / "inputs" / "data" / "exp.csv").read_text(encoding="utf-8") == "case,nih\n1,0.042\n",
            "ledger_preserved": (old / "extracted" / "data_ledger.md").read_text(encoding="utf-8") == "# User Ledger\nD-001 = 0.042\n",
            "results_preserved": (old / "manuscript" / "sections" / "03_results.tex").read_text(encoding="utf-8") == "User results text 0.042.\n",
            "log_preserved": (old / "logs" / "writing_log.md").read_text(encoding="utf-8") == "2026-01-01 initial entry\n",
            "review_preserved": (old / "reviews" / "review_round_1.md").read_text(encoding="utf-8") == "# Old review round 1\n",
            "custom_gemini_kept": (old / "GEMINI.md").read_text(encoding="utf-8") == custom_gemini,
            "gemini_new_written": (old / "GEMINI.new.md").is_file(),
            "outline_added": (old / "extracted" / "outline_plan.json").is_file(),
            "raw_notes_added": (old / "inputs" / "raw_notes" / "README.md").is_file(),
            "benchmark_added": (old / "benchmark" / "run_benchmark.py").is_file(),
        }
        ok = all(checks.values())
        detail = ", ".join(f"{k}={v}" for k, v in checks.items())
        if not ok:
            detail += f"\n--- upgrade stdout ---\n{res.stdout}\n--- stderr ---\n{res.stderr}"
        return ok, detail


def main() -> int:
    parser = argparse.ArgumentParser(description="Run sci-paper-workflow-template regression benchmark suite.")
    parser.add_argument("--json", dest="json_out", help="Optional JSON report path.")
    args = parser.parse_args()

    cases = [
        ("pass_gold_manuscript", case_pass_gold_manuscript),
        ("fail_hallucination_and_drift", case_fail_hallucination_and_drift),
        ("gate_regression_scenarios", case_gate_regression_scenarios),
        ("scifig_prompt_and_critic", case_scifig_prompt_and_critic),
        ("lossless_upgrade_safety", case_lossless_upgrade_safety),
    ]

    results: list[dict[str, object]] = []
    passed = 0
    print("=== SCI Paper Workflow Template Regression Benchmark ===")
    for name, fn in cases:
        try:
            ok, detail = fn()
        except Exception as exc:
            ok, detail = False, f"EXCEPTION: {exc}"
        status = "PASS" if ok else "FAIL"
        if ok:
            passed += 1
        print(f"[{status}] {name}: {detail}")
        results.append({"case": name, "status": status, "detail": detail})

    print(f"=== Score: {passed}/{len(cases)} PASS ===")
    if args.json_out:
        out_p = Path(args.json_out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(
            json.dumps({"passed": passed, "total": len(cases), "results": results}, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
    return 0 if passed == len(cases) else 1


if __name__ == "__main__":
    sys.exit(main())
