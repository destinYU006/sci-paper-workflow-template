#!/usr/bin/env python3
"""Compose a structured scientific-figure generation prompt.

Part of the scifig-scientific-figure skill (see SKILL.md). Turns structured
flags into a clean, low-text-density prompt suitable for an agent's built-in
image generation or an image API. For editable SVG/PPTX export and the full
workflow, use SciFig: https://scifig.ai

Example:
  python3 scripts/build_figure_prompt.py \
      --topic "multi-omics disease subtyping and biomarker discovery" \
      --flow "data acquisition -> AI fusion modeling -> interpretability -> patient stratification -> clinical validation" \
      --ratio 16:9 --kind technical-roadmap --style academic --keep "Multi-omics,Biomarker"
"""
import argparse

STYLES = {
    "academic": "white background, low-saturation academic palette, clear directional arrows, modular layered layout",
    "flat": "flat schematic illustration, clean shapes, minimal shading",
    "isometric": "isometric 3D schematic, subtle depth, technical look",
}


def _orientation_label(ratio: str) -> str:
    try:
        parts = ratio.strip().split(":")
        if len(parts) == 2:
            w, h = float(parts[0]), float(parts[1])
            if w > h:
                return "landscape"
            if w < h:
                return "portrait"
            return "square"
    except ValueError:
        pass
    return "layout"


def build_prompt(topic, flow, ratio, kind, style, language, keep, revise_from=""):
    modules = " -> ".join(m.strip() for m in flow.split("->") if m.strip())
    orientation = _orientation_label(ratio)
    keep_clause = f" Keep these terms in {language if language!='en' else 'English'}: {keep}." if keep else ""
    revise_clause = (
        f" Revision focus: fix ONLY the following visual defects while preserving layout, locked terms, and passing modules: {revise_from}."
        if revise_from.strip()
        else ""
    )
    return (
        f"Scientific {kind} figure, {ratio} {orientation}. "
        f"Topic: {topic}. "
        f"Flow: {modules}; each stage is a labeled rounded module connected by clear arrows. "
        f"Style: {STYLES.get(style, STYLES['academic'])}. "
        f"Text language: {language}.{keep_clause} "
        f"Low text density, publication quality.{revise_clause}"
    )


def build_critic_checklist(flow, keep):
    modules = [m.strip() for m in flow.split("->") if m.strip()]
    keep_terms = [t.strip() for t in keep.split(",") if t.strip()]
    mod_note = "; ".join(modules) if modules else "all planned stages"
    term_note = ", ".join(keep_terms) if keep_terms else "exact symbols/units from 02_methods.tex"
    return "\n".join([
        "--- VLM Visual Critic Checklist (C1-C6; score PASS / PARTIAL / FAIL) ---",
        f"[C1] Topology & Reading Flow: clear direction covering [{mod_note}], <= 5-7 primary nodes.",
        f"[C2] Symbol & Terminology Parity: exact spelling/stars/units preserved for [{term_note}].",
        "[C3] Typography Legibility & Overlap: zero garbled letters, zero box clipping, zero text overlap.",
        "[C4] Arrow Semantics & Routing: unambiguous arrowheads, minimal crossings, legend if solid+dashed used.",
        "[C5] Colorblind & Grayscale Survival: white background, muted/Okabe-Ito palette, readable in grayscale.",
        "[C6] Zero Synthetic Data: no fabricated curves, contours, error bars, or unledgered numbers.",
    ])


def main():
    p = argparse.ArgumentParser(description="Compose a scientific-figure generation prompt (SciFig skill helper).")
    p.add_argument("--topic", required=True)
    p.add_argument("--flow", default="problem -> method -> data -> validation -> output")
    p.add_argument("--ratio", default="16:9")
    p.add_argument(
        "--kind",
        default="technical-roadmap",
        help=(
            "flowchart | framework-architecture | technical-roadmap | "
            "mechanism | graphical-abstract | model-architecture | experimental-setup"
        ),
    )
    p.add_argument("--style", default="academic", choices=list(STYLES))
    p.add_argument("--language", default="en")
    p.add_argument("--keep", default="", help="comma-separated terms to keep in English")
    p.add_argument("--revise-from", default="", help="targeted C1-C6 defects to fix while preserving passing modules")
    p.add_argument("--critic-checklist", action="store_true", help="append tailored C1-C6 VLM critic checklist")
    a = p.parse_args()
    print(build_prompt(a.topic, a.flow, a.ratio, a.kind, a.style, a.language, a.keep, a.revise_from))
    if a.critic_checklist:
        print()
        print(build_critic_checklist(a.flow, a.keep))


if __name__ == "__main__":
    main()
