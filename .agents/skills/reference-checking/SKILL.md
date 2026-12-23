---
name: reference-checking
description: >-
  Deterministic three-pass audit for references and supported claims in
  scientific manuscripts: Pass 1 extracts (citation, claim) tuples, Pass 2
  verifies existence, metadata, chimeric detection, preprint supersession, and
  claim support against live scholarly APIs (CrossRef, OpenAlex, PubMed, DBLP,
  arXiv, Zenodo), and Pass 3 inspects the rendered PDF for broken/dropped
  citations and duplicate figure/table numbering. Supports Mode A (cited claims,
  default) and Mode B (full-claim audit). Triggers on "check references",
  "verify citations", "audit my bib", "are these citations real", "do the
  citations support the claims", or Phase 4 Track A review.
---

# Reference Checking (Three-Pass Deterministic Audit)

Verify references and supported claims in scientific manuscripts. Default operation (Mode A) audits citations already inserted by the author. Optional Mode B (full-claim audit) additionally extracts unsourced factual claims and searches for authoritative sources.

**Design principle**: deterministic, three-pass. Extract first (Pass 1), verify against live databases (Pass 2), verify against rendered PDF output (Pass 3). **Never interleave passes.**

## Project File Integration
- Source manuscript: `manuscript/main.tex` and `manuscript/sections/*.tex`
- Bibliography: `inputs/literature/references.bib`
- Local extraction notes: `extracted/lit_matrix.md`
- Rendered PDF: compiled from `manuscript/main.tex` (e.g., via `tectonic main.tex` or `latexmk -pdf main.tex`)
- Rate-limited helper script (stdlib-only): `.agents/skills/reference-checking/scripts/verify_bib_api.py`
  ```powershell
  # Local BibTeX hygiene & consistency check (no network)
  python .agents/skills/reference-checking/scripts/verify_bib_api.py --bib inputs/literature/references.bib --offline

  # Pass 2 live rate-limited verification (CrossRef/OpenAlex/Semantic Scholar/DBLP)
  python .agents/skills/reference-checking/scripts/verify_bib_api.py --bib inputs/literature/references.bib --json reviews/bib_verify.json --md reviews/bib_verify.md

  # Stage 1.5 candidate discovery (NEVER mutates references.bib)
  python .agents/skills/reference-checking/scripts/verify_bib_api.py --from-outline extracted/outline_plan.json --out-md extracted/candidate_refs.md --out-bib extracted/candidate_refs.bib
  ```

## Setup & Fallbacks
Use available web/database lookup skills (`citation-management`, `citation-verification`, `literature-review`, or direct public HTTP APIs):
- **CrossRef** (`https://api.crossref.org/works/<doi>`) — DOI → metadata.
- **OpenAlex** (`https://api.openalex.org/works`) — title lookup, full author list (chimeric detection), `open_access.oa_url`.
- **PubMed / PMC** (NCBI E-utilities) — biomedical refs (PMID → abstract / PMC full text).
- **DBLP** (`https://dblp.org/search/publ/api?q=<title>&format=json`) — canonical for ML/CS conferences (ICML, ICLR, NeurIPS, AAAI, CVPR, PMLR, OpenReview). **Throttle to ≤1 req/3s** (connection resets under heavier load).
- **arXiv API** (`http://export.arxiv.org/api/query?id_list=<id>`) — arXiv DOIs (`10.48550/arXiv.*`) and preprint abstracts.
- **Zenodo API** (`https://zenodo.org/api/records/<id>`) — Zenodo DOIs (`10.5281/zenodo.*`).

If a database/API is unreachable in the current environment, mark affected checks `unverified` and note the degradation in the report — **never fabricate verification results**.

## Two Modes

### Mode A — Indicated-Citation Audit (DEFAULT)
Scope: only sentences carrying an in-text citation.
1. Verify the cited paper exists.
2. Verify author/year/title match across databases (catch `chimeric` and `modified` references).
3. Verify the cited paper actually supports the sentence it backs.

### Mode B — Full-Claim Audit (Opt-In)
Trigger phrases: `"full check"`, `"extract all claims"`, `"find sources for everything"`, `"verify uncited claims too"`.
Adds extraction of unsourced factual claims:

| Type | Pattern | Example |
| :--- | :--- | :--- |
| Statistic | Number with unit/context | "92.3% accuracy", "NIH of 0.042 g/100L" |
| Comparative | X is [comparative] than Y | "3x faster than baseline" |
| Temporal | Time-bound assertion | "In 2024, guidelines updated..." |
| Attribution | Claim tied to source | "According to FDA...", "Smith et al. found..." |
| Causal | X causes/leads to/results in Y | "This reduces shear stress by..." |
| Existence | Asserts something exists/is true | "Supports transient FSI..." |
| Ranking | Position claims | "largest", "first", "top 3" |
| Quote | Direct quotation | Any quoted text attributed to a source |

Do **not** extract: definitions, opinions, hypotheticals, questions, methodology descriptions of the current paper, acknowledgments, unsourced future predictions.

Source-authority hierarchy: primary > government/regulatory/institutional (e.g., FDA, ASME, ASTM, ISO) > peer-reviewed > named industry reports > reputable news citing primary > secondary compilations. Use `unverified` when nothing is found (absence of evidence ≠ evidence of absence).

## Pass 1 — Extraction (No Verification)
Collect every `(citation, supported-sentence)` tuple from source files (`.tex`, `.md`, `.org`, `.docx`). Mode B also extracts unsourced claims.

```text
[E01] | "Smith & Lee, 2023, Table 2" | "NIH decreased 38% over baseline." | p.7, §3.2
```

Present Pass 1 output before proceeding to Pass 2.

## Pass 2 — Live Source Verification (No Re-Extraction)
Do **not** trust local `.bib` or local PDFs alone as ground truth — verify against live databases to catch errors already encoded in the local library.

### Existence & Preprint Supersession Check
1. If DOI claimed: resolve via CrossRef (or arXiv/Zenodo API for their prefixes). Confirm title and author list match.
2. If no DOI: OpenAlex title search + PubMed cross-check for biomedical refs.
3. Verified iff DOI resolves with matching title and ≥1 overlapping author, OR title found in OpenAlex with ≥1 overlapping author and year match (±1).
4. **Preprint supersession check**: For arXiv / bioRxiv / medRxiv / openRxiv preprints, search title + first-author surname (window: preprint year + `[0, 3]`):
   - **DBLP** (required for ML/CS preprints — PMLR/OpenReview are missing from CrossRef/OpenAlex)
   - **CrossRef** (journal articles)
   - **OpenAlex** (secondary cross-check)
   - **PubMed** (required for bioRxiv/medRxiv biomedical preprints)
   If a peer-reviewed version exists, mark `preprint_superseded` and recommend citing the published version.

| Status | Meaning |
| :--- | :--- |
| `verified` | Exists, metadata consistent. |
| `chimeric` | Title matches a real paper, authors disjoint (**highest-risk hallucination**). |
| `modified` | Real paper, year/venue/authors subtly altered. |
| `not_found` | No hit across all databases. Likely fabricated. |
| `preprint_superseded` | Preprint cited when a peer-reviewed version exists. |
| `suspicious` | Single-source hit or inconsistent metadata. Manual check. |

Red flags: invalid DOI prefix (not `10.xxxx/`), generic survey title, future publication year, single-token author name, missing year.

### Bibliography Consistency Check (Full `.bib`)
- **Author-name format**: Same author uses one consistent form across all entries (`Smith, J.` vs `Smith, Joe`).
- **Venue format**: Same venue uses one consistent form (all abbreviated or all full, matching journal rule).
- **Pages field**: Consistent coverage (either all journal/conference entries carry `pages = X--Y` or none).
Report discrepancies as `inconsistent_format` with entry keys and canonical form.

### Claim-Support Check
Priority for fetching text: open-access PDF (`open_access.oa_url`) > PMC full text > arXiv PDF > publisher abstract (CrossRef). Mark `abstract-only` if full text is unreachable.
Classify each tuple:
- Topic absent in source → `Misquoted`
- Topic present & exact/paraphrased → `Verified`
- Topic present, partial or missing context → `Misleading`
- Topic present & contradicts source → `Hallucination`

For numerical claims, direction-of-effect and order-of-magnitude must match; rounding within the source's stated significant figures is acceptable.

## Pass 3 — Rendered PDF Verification
Inspect the exported/rendered PDF (run `tectonic main.tex` or `latexmk -pdf main.tex`, or ask the user for the rendered PDF if compilation is non-trivial). Scan for:
- Unresolved citation keys (`[?]`, `??`, literal `\cite{}`/`\citep{}`, `(citation?)`, `[CITATION]`).
- Broken cross-references (`Figure ??`, `Table ??`, `Section ??`).
- Duplicate or mis-numbered figures/tables.
- Silently dropped citations (present in source, absent from rendered bibliography).
- Bibliography order/style mismatch vs target journal guidelines (`submission/journal_guidelines.md`).

Report each as `rendering_error` with PDF page/section, offending fragment, and source fix.

## Output Format
Always lead with this summary block:

```markdown
## Reference Check Report

**Mode:** Indicated-citation audit | Full-claim audit
**Document:** <filename>
**BibTeX:** <path to .bib>

### Summary
| Metric | Count |
| :--- | :--- |
| Citations checked | N |
| Verified | N |
| Chimeric | N |
| Modified | N |
| Not found | N |
| Preprint superseded | N |
| Suspicious | N |
| Inconsistent format | N |
| Misquoted | N |
| Hallucinations | N |
| Misleading | N |
| Rendering errors (Pass 3) | N |
| Unverified (Mode B / unreachable) | N |

**Verdict:** PASS / FAIL
```

## Indexing Gaps to Remember
- **PMLR (ICML, AISTATS, UAI)** & **OpenReview (ICLR)** → query **DBLP** (not consistently in CrossRef/OpenAlex).
- **arXiv (`10.48550/arXiv.*`)** → arXiv API directly.
- **Zenodo (`10.5281/zenodo.*`)** → Zenodo API directly.
- **openRxiv (`10.64898/*`)** → CrossRef (`type: posted-content`, new bioRxiv prefix assigned 2026).
- **Springer LNCS (MICCAI, ECCV)** → re-resolve via DOI (bibtex exports sometimes mangle author separators).
- **Recent biomedical preprints** → check **PubMed** (picks up published versions months earlier than CrossRef/OpenAlex).

## Attribution
Adapted from the user-provided `reference-checking` workflow (`serenakeyitan/citation-check-skill` & `PHY041/claude-skill-citation-checker` principles).
