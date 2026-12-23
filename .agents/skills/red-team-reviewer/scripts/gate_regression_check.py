#!/usr/bin/env python3
"""Score-gated halt-and-revert regression checker for multi-round reviews.

Compares two `reviews/review_round_N.md` reports (and optionally two
`numeric_consistency.py --json` audit snapshots) across:
  - 10-Point Structural & Statistical Gate Table (P1..P10: PASS=2, PARTIAL=1, FAIL=0, N/A=None)
  - Weakness severity counts (Fatal, Major, Minor)
  - Simulated Editorial Verdict (Reject=0, Major Revision=1, Minor Revision=2, Accept-Ready=3)
  - Optional numeric audit snapshots (hard_failures, AI tells, over-claims, unledgered decimals)

Decision policy:
  - KEEP (exit 0): No sub-axis gate regression, no Fatal/Major increase, no verdict drop,
    no total score drop, and no audit hard-failure increase.
  - HALT_AND_REVERT (exit 2): Any regression condition triggered; prints explicit
    rollback guidance (`git diff pre-round-N` / `reviews/snapshots/round_N-1/`).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

GATE_SCORE = {"PASS": 2, "PARTIAL": 1, "FAIL": 0}
VERDICT_SCORE = {
    "REJECT": 0,
    "MAJOR REVISION": 1,
    "MINOR REVISION": 2,
    "ACCEPT-READY": 3,
}
ROUND_FILE_RE = re.compile(r"^review_round_(\d+)\.md$", re.IGNORECASE)


def parse_review_report(path: Path) -> dict[str, object]:
    text = path.read_text(encoding="utf-8", errors="replace")
    gates: dict[str, str] = {}
    verdict: str | None = None
    severities = {"Fatal": 0, "Major": 0, "Minor": 0}

    # Parse Simulated Editorial Verdict line
    for line in text.splitlines():
        if "Simulated Editorial Verdict" in line:
            cleaned = line.replace("`", "").replace("*", "")
            for label in ("Accept-Ready", "Minor Revision", "Major Revision", "Reject"):
                if re.search(rf"\b{re.escape(label)}\b", cleaned, flags=re.IGNORECASE):
                    verdict = label
                    break
            break

    # Parse markdown table rows for P1..P10 and Weaknesses
    for line in text.splitlines():
        s = line.strip()
        if not s.startswith("|") or not s.endswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 3:
            continue
        first = cells[0].replace("*", "").replace("`", "").strip()

        # P1..P10 gate row
        if re.fullmatch(r"P(?:10|[1-9])", first):
            raw_status = cells[2].replace("*", "").replace("`", "").strip().upper()
            if raw_status in ("PASS", "PARTIAL", "FAIL", "N/A"):
                gates[first] = raw_status
            continue

        # Weakness row: skip header/separator/template placeholder rows
        if re.fullmatch(r"(?:R\d+-\d+|XM-\d+|S-\d+|W-\d+)", first):
            sev_cell = cells[1].replace("*", "").replace("`", "").strip()
            if sev_cell in {"—", "-", ""}:
                continue
            for sev in ("Fatal", "Major", "Minor"):
                if re.fullmatch(sev, sev_cell, flags=re.IGNORECASE):
                    severities[sev] += 1
                    break

    total_score = sum(GATE_SCORE[v] for v in gates.values() if v in GATE_SCORE)
    scored_count = sum(1 for v in gates.values() if v in GATE_SCORE)
    return {
        "file": str(path),
        "gates": gates,
        "total_score": total_score,
        "max_score": scored_count * 2,
        "severities": severities,
        "verdict": verdict,
        "verdict_score": VERDICT_SCORE.get(verdict.upper()) if verdict else None,
    }


def _count_audit_metrics(path: Path) -> dict[str, int]:
    data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    hard = (
        len(data.get("missing_citations") or [])
        + len(data.get("broken_refs") or [])
        + len(data.get("missing_figures") or [])
        + len(data.get("todos") or [])
        + len(data.get("esm_issues") or [])
        + len(data.get("markdown_leaks") or [])
    )
    sub_audit = data.get("submission_audit") or {}
    hard += len(sub_audit.get("submission_placeholders") or [])
    hard += len(sub_audit.get("title_mismatches") or [])
    if (data.get("outline_plan_audit") or {}).get("status") == "parse_error":
        hard += 1
    return {
        "hard_failures": hard,
        "ai_tell_hits": len(data.get("ai_tell_hits") or []),
        "overclaim_hits": len(data.get("overclaim_hits") or []),
        "unledgered_decimals": len(data.get("unledgered_decimals") or {}),
    }


def discover_latest_two_reviews(root: Path) -> tuple[Path, Path]:
    rev_dir = root / "reviews"
    if not rev_dir.is_dir():
        raise FileNotFoundError(f"Reviews directory not found: {rev_dir}")
    numbered: list[tuple[int, Path]] = []
    for p in rev_dir.iterdir():
        m = ROUND_FILE_RE.match(p.name)
        if m and p.is_file():
            numbered.append((int(m.group(1)), p))
    numbered.sort(key=lambda pair: pair[0])
    if len(numbered) < 2:
        raise FileNotFoundError(
            f"Need at least two reviews/review_round_N.md files to compare (found {len(numbered)})."
        )
    return numbered[-2][1], numbered[-1][1]


def main() -> int:
    parser = argparse.ArgumentParser(description="Score-gated halt-and-revert regression check between review rounds.")
    parser.add_argument("--root", default=".", help="Project root (used to auto-discover latest two review_round_N.md).")
    parser.add_argument("--prev", help="Previous review report Markdown path.")
    parser.add_argument("--curr", help="Current review report Markdown path.")
    parser.add_argument("--prev-audit", help="Optional previous numeric_consistency.py JSON report.")
    parser.add_argument("--curr-audit", help="Optional current numeric_consistency.py JSON report.")
    parser.add_argument("--json", dest="json_out", help="Optional JSON output path.")
    args = parser.parse_args()

    if bool(args.prev) != bool(args.curr):
        print("[ERROR] Specify both --prev and --curr, or omit both to auto-discover via --root.")
        return 1

    try:
        if args.prev and args.curr:
            prev_path, curr_path = Path(args.prev), Path(args.curr)
        else:
            prev_path, curr_path = discover_latest_two_reviews(Path(args.root).resolve())
    except FileNotFoundError as exc:
        print(f"[ERROR] {exc}")
        return 1

    if not prev_path.is_file() or not curr_path.is_file():
        print("[ERROR] One or both review report files do not exist.")
        return 1

    prev = parse_review_report(prev_path)
    curr = parse_review_report(curr_path)

    all_vectors = [f"P{i}" for i in range(1, 11)]
    gate_deltas: list[dict[str, object]] = []
    sub_axis_regressions: list[str] = []

    for vec in all_vectors:
        ps = prev["gates"].get(vec, "N/A")
        cs = curr["gates"].get(vec, "N/A")
        p_val = GATE_SCORE.get(ps)
        c_val = GATE_SCORE.get(cs)
        delta_label = "unchanged"
        if p_val is not None and c_val is not None:
            if c_val < p_val:
                delta_label = "REGRESSED"
                sub_axis_regressions.append(f"{vec}: {ps} -> {cs}")
            elif c_val > p_val:
                delta_label = "improved"
        gate_deltas.append({"vector": vec, "prev": ps, "curr": cs, "change": delta_label})

    fatal_increase = curr["severities"]["Fatal"] > prev["severities"]["Fatal"]
    major_increase = curr["severities"]["Major"] > prev["severities"]["Major"]
    verdict_drop = (
        prev["verdict_score"] is not None
        and curr["verdict_score"] is not None
        and curr["verdict_score"] < prev["verdict_score"]
    )
    total_score_drop = curr["total_score"] < prev["total_score"]

    audit_delta = None
    audit_hard_increase = False
    if args.prev_audit and args.curr_audit:
        pa = _count_audit_metrics(Path(args.prev_audit))
        ca = _count_audit_metrics(Path(args.curr_audit))
        audit_hard_increase = ca["hard_failures"] > pa["hard_failures"]
        audit_delta = {"prev": pa, "curr": ca, "hard_failure_increase": audit_hard_increase}
    elif bool(args.prev_audit) != bool(args.curr_audit):
        print("[ERROR] Specify both --prev-audit and --curr-audit together.")
        return 1

    triggers: list[str] = []
    if sub_axis_regressions:
        triggers.append(f"Sub-axis gate regression(s): {', '.join(sub_axis_regressions)}")
    if fatal_increase:
        triggers.append(f"Fatal count increased: {prev['severities']['Fatal']} -> {curr['severities']['Fatal']}")
    if major_increase:
        triggers.append(f"Major count increased: {prev['severities']['Major']} -> {curr['severities']['Major']}")
    if verdict_drop:
        triggers.append(f"Editorial verdict dropped: {prev['verdict']} -> {curr['verdict']}")
    if total_score_drop:
        triggers.append(f"Total gate score dropped: {prev['total_score']} -> {curr['total_score']}")
    if audit_hard_increase:
        triggers.append(
            f"Audit hard_failures increased: {audit_delta['prev']['hard_failures']} -> {audit_delta['curr']['hard_failures']}"
        )

    decision = "HALT_AND_REVERT" if triggers else "KEEP"

    result = {
        "decision": decision,
        "prev": prev,
        "curr": curr,
        "gate_deltas": gate_deltas,
        "sub_axis_regressions": sub_axis_regressions,
        "triggers": triggers,
        "audit_delta": audit_delta,
    }
    if args.json_out:
        out_p = Path(args.json_out)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")

    print("=== Score-Gated Regression Check ===")
    print(f"Prev: {prev_path}")
    print(f"Curr: {curr_path}")
    print(f"Gate Score: {prev['total_score']}/{prev['max_score']} -> {curr['total_score']}/{curr['max_score']}")
    print(
        f"Weaknesses: Fatal {prev['severities']['Fatal']}->{curr['severities']['Fatal']} | "
        f"Major {prev['severities']['Major']}->{curr['severities']['Major']} | "
        f"Minor {prev['severities']['Minor']}->{curr['severities']['Minor']}"
    )
    print(f"Verdict: {prev['verdict'] or 'N/A'} -> {curr['verdict'] or 'N/A'}")
    print("")
    print("Vector | Prev    | Curr    | Change")
    print("-------+---------+---------+-----------")
    for gd in gate_deltas:
        print(f"{gd['vector']:<6} | {gd['prev']:<7} | {gd['curr']:<7} | {gd['change']}")

    if audit_delta:
        print("")
        print(
            f"Audit hard_failures: {audit_delta['prev']['hard_failures']} -> {audit_delta['curr']['hard_failures']} | "
            f"AI tells: {audit_delta['prev']['ai_tell_hits']} -> {audit_delta['curr']['ai_tell_hits']} | "
            f"Over-claims: {audit_delta['prev']['overclaim_hits']} -> {audit_delta['curr']['overclaim_hits']} | "
            f"Unledgered decimals: {audit_delta['prev']['unledgered_decimals']} -> {audit_delta['curr']['unledgered_decimals']}"
        )

    print("")
    print(f"Decision: {decision}")
    if triggers:
        for t in triggers:
            print(f"  [TRIGGER] {t}")
        print("Rollback guidance:")
        print("  1. Inspect changes: git diff pre-round-N -- manuscript/")
        print("  2. Revert offending hunks: git checkout pre-round-N -- <file>")
        print("     (or restore from reviews/snapshots/round_N-1/ if Git is unavailable)")
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
