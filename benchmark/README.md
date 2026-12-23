# `benchmark/` — Template Regression Benchmark Suite

A self-contained, stdlib-only automated regression suite (inspired by `PaperWritingBench` / `autoraters/`) that verifies updates to `sci-paper-workflow-template` do not break core guarantees.

All fixtures are generated inside ephemeral `tempfile.TemporaryDirectory()` folders, so running the benchmark **never modifies the repository**.

## Test Cases

1. **`pass_gold_manuscript`** — Clean synthetic CFD/hemolysis micro-manuscript + active `outline_plan.json` + valid 300-DPI PNG + valid double-braced corporate-author BibTeX + aligned `submission/package/*.md`. Expects exit `0` from `numeric_consistency.py --strict-outline --strict-user-todos`, `submission_qa.py --highlights-max-chars 85 --strict-user-todos`, and `verify_bib_api.py --offline`.
2. **`fail_hallucination_and_drift`** — Injects unledgered decimal (`99.2`), banned AI-tell/overclaim wording (`delve`, `proves`, `novel`), missing `\cite{ghost2026}`, unbraced corporate author, Cover Letter title drift, Highlights bullet `> 85` chars, and missing planned figure/citation in `outline_plan.json`. Expects deterministic catches and non-zero exits.
3. **`gate_regression_scenarios`** — Compares `review_round_1.md` against an improved Round 2 (`KEEP`, exit `0`) and a sub-axis regressed Round 2 where `P3` drops `PASS -> PARTIAL` (`HALT_AND_REVERT`, exit `2`).
4. **`scifig_prompt_and_critic`** — Exercises `build_figure_prompt.py --revise-from ... --critic-checklist` and verifies locked terms, revision focus, and `C1`–`C6` critic checklist markers.
5. **`lossless_upgrade_safety`** — Simulates an older Git-tracked paper project with locally edited `GEMINI.md` and user paper assets, runs `scripts/upgrade_template.py --from-dir`, and asserts zero user-data mutation, side-by-side `GEMINI.new.md` creation, and clean addition of new v1.9.0 files.

## Run

```powershell
python benchmark/run_benchmark.py
python benchmark/run_benchmark.py --json benchmark_report.json
```
