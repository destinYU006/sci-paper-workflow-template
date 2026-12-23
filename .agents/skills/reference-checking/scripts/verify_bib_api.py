#!/usr/bin/env python3
"""Rate-limited two-stage BibTeX verifier and candidate paper discovery helper.

Stdlib-only companion for `.agents/skills/reference-checking/SKILL.md`.

Capabilities:
  1. Local hygiene & consistency audit (always runs, including --offline):
     - Corporate author double-bracing check (prevents 'U.S. Food, Drug' splits)
     - Missing required fields (title, author, year)
     - Invalid DOI format, future year, single-token author red flags
     - Duplicate DOIs and duplicate normalized titles
     - Inconsistent pages coverage across journal/inproceedings entries
  2. Pass 2 live rate-limited verification (when not --offline):
     - CrossRef (0.25s interval), OpenAlex (0.5s), Semantic Scholar (1.1s,
       uses S2_API_KEY env var when set), DBLP (3.1s)
     - Automatic retry with exponential backoff on HTTP 429/503 (max 2 retries)
     - Preprint supersession check for arXiv/bioRxiv/medRxiv/openRxiv entries
     - Classification: verified | chimeric | modified | preprint_superseded |
       not_found | suspicious | unverified
  3. Candidate discovery (--discover QUERY ... or --from-outline FILE):
     - Sequential rate-limited queries to OpenAlex & Semantic Scholar
     - Deduplicates by DOI / normalized title
     - Writes candidate Markdown + draft BibTeX to separate output files
       (NEVER modifies inputs/literature/references.bib automatically)
"""

from __future__ import annotations

import argparse
import datetime as dt
import difflib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

CORP_AUTHOR_KEYWORDS = re.compile(
    r"\b(?:Administration|Organization|Society|Association|Committee|"
    r"Commission|Consortium|Ministry|Federation)\b",
    re.IGNORECASE,
)
DOI_VALID_RE = re.compile(r"^10\.\d{4,9}/\S+$")
PREPRINT_HINT_RE = re.compile(
    r"(?:arxiv|biorxiv|medrxiv|openrxiv|10\.48550/arxiv|10\.1101/|10\.64898/)",
    re.IGNORECASE,
)
CS_VENUE_RE = re.compile(
    r"\b(?:neurips|nips|icml|iclr|cvpr|iccv|eccv|aaai|acl|emnlp|pmlr|openreview)\b",
    re.IGNORECASE,
)


class RateLimiter:
    """Enforces minimum wall-clock interval between requests per host key."""

    def __init__(self, intervals: dict[str, float] | None = None) -> None:
        self.intervals = intervals or {
            "crossref": 0.25,
            "openalex": 0.5,
            "s2": 1.1,
            "dblp": 3.1,
        }
        self._last_call: dict[str, float] = {}

    def wait(self, service: str) -> None:
        min_gap = self.intervals.get(service, 0.5)
        now = time.monotonic()
        last = self._last_call.get(service)
        if last is not None:
            elapsed = now - last
            if elapsed < min_gap:
                time.sleep(min_gap - elapsed)
        self._last_call[service] = time.monotonic()


def _extract_braced_value(text: str, open_idx: int) -> tuple[str, int]:
    depth = 0
    for i in range(open_idx, len(text)):
        ch = text[i]
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[open_idx + 1 : i], i
    return text[open_idx + 1 :], len(text) - 1


def _extract_quoted_value(text: str, open_idx: int) -> tuple[str, int]:
    i = open_idx + 1
    while i < len(text):
        if text[i] == '"' and text[i - 1] != "\\":
            return text[open_idx + 1 : i], i
        i += 1
    return text[open_idx + 1 :], len(text) - 1


def parse_bibtex_entries(bib_path: Path) -> tuple[list[dict[str, str]], list[str]]:
    """Parse BibTeX entries supporting nested braces and quoted values."""
    if not bib_path.is_file():
        return [], [f"BibTeX file not found: {bib_path}"]
    text = bib_path.read_text(encoding="utf-8", errors="replace")
    entries: list[dict[str, str]] = []
    syntax_errors: list[str] = []

    pos = 0
    while True:
        m = re.search(r"@([A-Za-z]+)\s*\{", text[pos:])
        if not m:
            break
        entry_type = m.group(1).lower()
        brace_idx = pos + m.end() - 1
        body, close_idx = _extract_braced_value(text, brace_idx)
        pos = close_idx + 1
        if entry_type in {"comment", "string", "preamble"}:
            continue
        if "," not in body:
            syntax_errors.append(f"Malformed BibTeX entry @{entry_type} (missing comma after key).")
            continue
        key_part, fields_part = body.split(",", 1)
        key = key_part.strip()
        if not key:
            syntax_errors.append(f"Malformed BibTeX entry @{entry_type} (empty citation key).")
            continue

        entry: dict[str, str] = {"key": key, "entry_type": entry_type}
        fpos = 0
        flen = len(fields_part)
        while fpos < flen:
            fm = re.search(r"([A-Za-z][A-Za-z0-9_-]*)\s*=\s*", fields_part[fpos:])
            if not fm:
                break
            fname = fm.group(1).lower()
            vstart = fpos + fm.end()
            while vstart < flen and fields_part[vstart].isspace():
                vstart += 1
            if vstart >= flen:
                break
            if fields_part[vstart] == "{":
                val, vend = _extract_braced_value(fields_part, vstart)
                fpos = vend + 1
            elif fields_part[vstart] == '"':
                val, vend = _extract_quoted_value(fields_part, vstart)
                fpos = vend + 1
            else:
                bare_m = re.match(r"[^,\n}]+", fields_part[vstart:])
                val = bare_m.group(0).strip() if bare_m else ""
                fpos = vstart + (bare_m.end() if bare_m else 1)
            entry[fname] = re.sub(r"\s+", " ", val).strip()
        entries.append(entry)

    return entries, syntax_errors


def normalize_text(text: str) -> str:
    cleaned = re.sub(r"[{}]", "", text)
    cleaned = re.sub(r"\\[a-zA-Z]+\s*", "", cleaned)
    cleaned = re.sub(r"[^a-z0-9\s]", " ", cleaned.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def extract_surnames(author_field: str) -> set[str]:
    if not author_field:
        return set()
    cleaned = author_field.strip()
    if cleaned.startswith("{") and cleaned.endswith("}"):
        # Treat double-braced institutional author as one unit.
        inner = normalize_text(cleaned)
        return {inner} if inner else set()
    parts = re.split(r"\s+and\s+", cleaned, flags=re.IGNORECASE)
    surnames: set[str] = set()
    for p in parts:
        p = re.sub(r"[{}]", "", p).strip()
        if not p:
            continue
        if "," in p:
            surnames.add(normalize_text(p.split(",", 1)[0]))
        else:
            tokens = normalize_text(p).split()
            if tokens:
                surnames.add(tokens[-1])
    return {s for s in surnames if s}


def parse_year(year_str: str) -> int | None:
    m = re.search(r"\b(1[89]\d{2}|20\d{2})\b", year_str or "")
    return int(m.group(1)) if m else None


def clean_doi(doi_raw: str) -> str:
    d = (doi_raw or "").strip()
    d = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", d, flags=re.IGNORECASE)
    return d.strip()


def title_similarity(a: str, b: str) -> float:
    na, nb = normalize_text(a), normalize_text(b)
    if not na or not nb:
        return 0.0
    return difflib.SequenceMatcher(None, na, nb).ratio()


def audit_local_hygiene(entries: list[dict[str, str]]) -> dict[str, object]:
    """Run deterministic local BibTeX hygiene and format-consistency checks."""
    current_year = dt.date.today().year
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []
    seen_dois: dict[str, str] = {}
    seen_titles: dict[str, str] = {}
    journal_conf_entries: list[dict[str, str]] = []

    for e in entries:
        key = e["key"]
        etype = e["entry_type"]
        author = e.get("author", "").strip()
        title = e.get("title", "").strip()
        year_s = e.get("year", "").strip()
        doi = clean_doi(e.get("doi", ""))

        missing = [f for f in ("title", "author", "year") if not e.get(f, "").strip()]
        if missing:
            errors.append({"key": key, "kind": "missing_fields", "detail": f"Missing required field(s): {', '.join(missing)}"})

        if author:
            if CORP_AUTHOR_KEYWORDS.search(author) and " and " in author:
                if not (author.startswith("{") and author.endswith("}")):
                    warnings.append({
                        "key": key,
                        "kind": "corporate_author_unbraced",
                        "detail": "Corporate author contains 'and' without outer {{...}} double-bracing.",
                    })
            if not (author.startswith("{") and author.endswith("}")) and " and " not in author and "," not in author:
                tokens = author.split()
                if len(tokens) == 1:
                    warnings.append({
                        "key": key,
                        "kind": "single_token_author",
                        "detail": f"Single-token author name '{author}' (verify completeness).",
                    })

        if year_s:
            yr = parse_year(year_s)
            if yr is None:
                warnings.append({"key": key, "kind": "invalid_year", "detail": f"Unparseable year '{year_s}'."})
            elif yr > current_year + 1:
                warnings.append({"key": key, "kind": "future_year", "detail": f"Future publication year {yr}."})

        if doi:
            if not DOI_VALID_RE.match(doi):
                errors.append({"key": key, "kind": "invalid_doi", "detail": f"Invalid DOI format '{doi}'."})
            else:
                doi_l = doi.lower()
                if doi_l in seen_dois:
                    errors.append({"key": key, "kind": "duplicate_doi", "detail": f"Duplicate DOI '{doi}' (also in {seen_dois[doi_l]})."})
                else:
                    seen_dois[doi_l] = key

        if title:
            nt = normalize_text(title)
            if nt:
                if nt in seen_titles:
                    warnings.append({"key": key, "kind": "duplicate_title", "detail": f"Duplicate normalized title (also in {seen_titles[nt]})."})
                else:
                    seen_titles[nt] = key

        if etype in {"article", "inproceedings"}:
            journal_conf_entries.append(e)

    if len(journal_conf_entries) >= 2:
        with_pages = [e["key"] for e in journal_conf_entries if e.get("pages", "").strip()]
        without_pages = [e["key"] for e in journal_conf_entries if not e.get("pages", "").strip()]
        if with_pages and without_pages:
            warnings.append({
                "key": ", ".join(without_pages[:5]),
                "kind": "inconsistent_format_pages",
                "detail": (
                    f"Partial 'pages' coverage across article/inproceedings entries "
                    f"({len(with_pages)} with pages, {len(without_pages)} without; note online-first articles may lack pages)."
                ),
            })

    return {"errors": errors, "warnings": warnings}


def http_get_json(
    url: str,
    limiter: RateLimiter,
    service: str,
    timeout: int = 15,
    headers: dict[str, str] | None = None,
    max_retries: int = 2,
) -> tuple[dict | None, int | None, str | None]:
    req_headers = {"User-Agent": "sci-paper-workflow-template/1.9.0 (citation-verifier)"}
    if headers:
        req_headers.update(headers)

    for attempt in range(max_retries + 1):
        limiter.wait(service)
        req = urllib.request.Request(url, headers=req_headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                return json.loads(raw), resp.status, None
        except urllib.error.HTTPError as exc:
            if exc.code in {429, 503} and attempt < max_retries:
                backoff = min(10.0, 1.5 * (2 ** attempt))
                time.sleep(backoff)
                continue
            return None, exc.code, f"HTTP {exc.code}: {exc.reason}"
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            if attempt < max_retries:
                time.sleep(1.0 * (attempt + 1))
                continue
            return None, None, str(exc)
    return None, None, "Exhausted retries"


def _is_preprint(entry: dict[str, str]) -> bool:
    blob = " ".join([
        entry.get("doi", ""),
        entry.get("journal", ""),
        entry.get("booktitle", ""),
        entry.get("archiveprefix", ""),
        entry.get("eprint", ""),
        entry.get("url", ""),
    ])
    return bool(PREPRINT_HINT_RE.search(blob))


def _crossref_meta(item: dict) -> dict[str, object]:
    titles = item.get("title") or []
    title = titles[0] if titles else ""
    authors = item.get("author") or []
    surnames = {normalize_text(a.get("family", "")) for a in authors if a.get("family")}
    year = None
    for dk in ("published-print", "published-online", "issued", "created"):
        parts = ((item.get(dk) or {}).get("date-parts") or [[]])[0]
        if parts and isinstance(parts[0], int):
            year = parts[0]
            break
    container = (item.get("container-title") or [""])[0]
    return {
        "source": "CrossRef",
        "title": title,
        "surnames": {s for s in surnames if s},
        "year": year,
        "doi": item.get("DOI", ""),
        "venue": container,
        "type": item.get("type", ""),
    }


def _openalex_meta(item: dict) -> dict[str, object]:
    authorships = item.get("authorships") or []
    surnames: set[str] = set()
    for a in authorships:
        dname = ((a.get("author") or {}).get("display_name") or "").strip()
        toks = normalize_text(dname).split()
        if toks:
            surnames.add(toks[-1])
    venue = (((item.get("primary_location") or {}).get("source") or {}).get("display_name")) or ""
    return {
        "source": "OpenAlex",
        "title": item.get("display_name") or item.get("title") or "",
        "surnames": {s for s in surnames if s},
        "year": item.get("publication_year"),
        "doi": clean_doi(item.get("doi") or ""),
        "venue": venue,
        "type": item.get("type", ""),
    }


def _s2_meta(item: dict) -> dict[str, object]:
    surnames: set[str] = set()
    for a in item.get("authors") or []:
        toks = normalize_text(a.get("name") or "").split()
        if toks:
            surnames.add(toks[-1])
    ext = item.get("externalIds") or {}
    return {
        "source": "SemanticScholar",
        "title": item.get("title") or "",
        "surnames": {s for s in surnames if s},
        "year": item.get("year"),
        "doi": clean_doi(ext.get("DOI") or ""),
        "venue": item.get("venue") or "",
        "type": "paper",
    }


def _classify_match(entry: dict[str, str], candidate: dict[str, object]) -> tuple[str, float, int]:
    etitle = entry.get("title", "")
    esurnames = extract_surnames(entry.get("author", ""))
    eyear = parse_year(entry.get("year", ""))

    ctitle = str(candidate.get("title") or "")
    csurnames = set(candidate.get("surnames") or set())
    cyear = candidate.get("year") if isinstance(candidate.get("year"), int) else None

    sim = title_similarity(etitle, ctitle)
    overlap = len(esurnames & csurnames) if (esurnames and csurnames) else 0
    if sim >= 0.85:
        if esurnames and csurnames and overlap == 0:
            return "chimeric", sim, overlap
        if eyear is not None and cyear is not None and abs(eyear - cyear) > 1:
            return "modified", sim, overlap
        if overlap >= 1 or not esurnames or not csurnames:
            return "verified", sim, overlap
        return "suspicious", sim, overlap
    if sim >= 0.65 and overlap >= 1:
        return "suspicious", sim, overlap
    return "no_match", sim, overlap


def verify_entry_online(
    entry: dict[str, str],
    limiter: RateLimiter,
    timeout: int,
    mailto: str,
    check_dblp: bool,
) -> dict[str, object]:
    title = entry.get("title", "")
    doi = clean_doi(entry.get("doi", ""))
    year = parse_year(entry.get("year", ""))
    surnames = sorted(extract_surnames(entry.get("author", "")))
    first_surname = surnames[0] if surnames else ""
    s2_headers = {"x-api-key": os.environ["S2_API_KEY"]} if os.environ.get("S2_API_KEY") else {}
    cr_params = f"?mailto={urllib.parse.quote(mailto)}" if mailto else ""

    candidates: list[dict[str, object]] = []
    network_errors: list[str] = []

    # 1. DOI direct lookup via CrossRef
    if doi and not re.match(r"^(?:10\.48550/arXiv|10\.5281/zenodo)\.", doi, flags=re.IGNORECASE):
        url = f"https://api.crossref.org/works/{urllib.parse.quote(doi, safe='')}{cr_params}"
        data, code, err = http_get_json(url, limiter, "crossref", timeout=timeout)
        if data and isinstance(data.get("message"), dict):
            candidates.append(_crossref_meta(data["message"]))
        elif err and code != 404:
            network_errors.append(f"CrossRef: {err}")

    # 2. Fallback / secondary search via OpenAlex & Semantic Scholar
    if not candidates and title:
        oa_url = (
            "https://api.openalex.org/works?search="
            + urllib.parse.quote(title)
            + "&per-page=3"
            + (f"&mailto={urllib.parse.quote(mailto)}" if mailto else "")
        )
        data, _, err = http_get_json(oa_url, limiter, "openalex", timeout=timeout)
        if data and isinstance(data.get("results"), list):
            candidates.extend(_openalex_meta(it) for it in data["results"][:3])
        elif err:
            network_errors.append(f"OpenAlex: {err}")

        s2_url = (
            "https://api.semanticscholar.org/graph/v1/paper/search?query="
            + urllib.parse.quote(title)
            + "&limit=3&fields=title,authors,year,venue,externalIds"
        )
        data, _, err = http_get_json(s2_url, limiter, "s2", timeout=timeout, headers=s2_headers)
        if data and isinstance(data.get("data"), list):
            candidates.extend(_s2_meta(it) for it in data["data"][:3])
        elif err:
            network_errors.append(f"S2: {err}")

    best_status = "not_found"
    best_cand: dict[str, object] | None = None
    best_sim = 0.0
    best_overlap = 0
    rank = {"verified": 5, "modified": 4, "chimeric": 3, "suspicious": 2, "no_match": 1}

    for cand in candidates:
        st, sim, ov = _classify_match(entry, cand)
        if st == "no_match":
            continue
        if best_cand is None or (rank.get(st, 0), sim) > (rank.get(best_status, 0), best_sim):
            best_status, best_cand, best_sim, best_overlap = st, cand, sim, ov

    if best_cand is None:
        if network_errors and not candidates:
            return {
                "key": entry["key"],
                "status": "unverified",
                "source": "none",
                "similarity": 0.0,
                "author_overlap": 0,
                "detail": "; ".join(network_errors),
                "matched_doi": "",
                "matched_venue": "",
                "matched_year": None,
            }
        return {
            "key": entry["key"],
            "status": "not_found",
            "source": "none",
            "similarity": 0.0,
            "author_overlap": 0,
            "detail": "No matching record found across queried scholarly APIs.",
            "matched_doi": "",
            "matched_venue": "",
            "matched_year": None,
        }

    # 3. Preprint supersession check
    superseding_info = ""
    if best_status == "verified" and _is_preprint(entry) and title:
        q = f"{title} {first_surname}".strip()
        oa_sup_url = (
            "https://api.openalex.org/works?search="
            + urllib.parse.quote(q)
            + "&per-page=5"
            + (f"&mailto={urllib.parse.quote(mailto)}" if mailto else "")
        )
        sup_data, _, _ = http_get_json(oa_sup_url, limiter, "openalex", timeout=timeout)
        sup_cands: list[dict[str, object]] = []
        if sup_data and isinstance(sup_data.get("results"), list):
            sup_cands.extend(_openalex_meta(it) for it in sup_data["results"][:5])

        cr_sup_url = (
            "https://api.crossref.org/works?query.bibliographic="
            + urllib.parse.quote(q)
            + "&rows=5"
            + (f"&mailto={urllib.parse.quote(mailto)}" if mailto else "")
        )
        cr_data, _, _ = http_get_json(cr_sup_url, limiter, "crossref", timeout=timeout)
        if cr_data and isinstance((cr_data.get("message") or {}).get("items"), list):
            sup_cands.extend(_crossref_meta(it) for it in cr_data["message"]["items"][:5])

        if check_dblp or CS_VENUE_RE.search(entry.get("booktitle", "") + " " + entry.get("journal", "")):
            dblp_url = "https://dblp.org/search/publ/api?q=" + urllib.parse.quote(title) + "&format=json&h=3"
            dblp_data, _, _ = http_get_json(dblp_url, limiter, "dblp", timeout=timeout)
            hits = ((((dblp_data or {}).get("result") or {}).get("hits") or {}).get("hit")) or []
            for h in hits:
                info = h.get("info") or {}
                au_raw = ((info.get("authors") or {}).get("author")) or []
                if isinstance(au_raw, dict):
                    au_raw = [au_raw]
                au_surnames = {
                    normalize_text(a.get("text") if isinstance(a, dict) else str(a)).split()[-1]
                    for a in au_raw
                    if normalize_text(a.get("text") if isinstance(a, dict) else str(a))
                }
                sup_cands.append({
                    "source": "DBLP",
                    "title": info.get("title", ""),
                    "surnames": au_surnames,
                    "year": parse_year(str(info.get("year", ""))),
                    "doi": clean_doi(info.get("doi", "")),
                    "venue": info.get("venue", ""),
                    "type": info.get("type", ""),
                })

        for sc in sup_cands:
            sim = title_similarity(title, str(sc.get("title", "")))
            sy = sc.get("year") if isinstance(sc.get("year"), int) else None
            ov = len(extract_surnames(entry.get("author", "")) & set(sc.get("surnames") or set()))
            venue_s = str(sc.get("venue") or "")
            if sim >= 0.85 and ov >= 1 and venue_s and not PREPRINT_HINT_RE.search(venue_s + " " + str(sc.get("doi", ""))):
                if year is None or sy is None or (year <= sy <= year + 3):
                    best_status = "preprint_superseded"
                    superseding_info = f"Published version found via {sc['source']}: {venue_s} ({sy}), DOI={sc.get('doi') or 'n/a'}"
                    break

    detail = superseding_info or f"Matched via {best_cand['source']} (title_sim={best_sim:.2f}, author_overlap={best_overlap})."
    return {
        "key": entry["key"],
        "status": best_status,
        "source": str(best_cand["source"]),
        "similarity": round(best_sim, 3),
        "author_overlap": best_overlap,
        "detail": detail,
        "matched_doi": str(best_cand.get("doi") or ""),
        "matched_venue": str(best_cand.get("venue") or ""),
        "matched_year": best_cand.get("year"),
    }


def _slug_bib_key(authors: list[str], year: int | None, title: str) -> str:
    first = "anon"
    if authors:
        toks = normalize_text(authors[0]).split()
        if toks:
            first = toks[-1]
    word = ""
    for w in normalize_text(title).split():
        if len(w) >= 4 and w not in {"with", "from", "that", "this", "based", "using"}:
            word = w
            break
    yr = str(year) if year else "nd"
    return f"{first}{yr}{word}"


def discover_candidates(
    queries: list[dict[str, object]],
    limiter: RateLimiter,
    timeout: int,
    mailto: str,
    year_min: int | None,
    year_max: int | None,
    max_per_query: int,
) -> tuple[list[dict[str, object]], list[str]]:
    seen_dois: set[str] = set()
    seen_titles: set[str] = set()
    candidates: list[dict[str, object]] = []
    errors: list[str] = []
    s2_headers = {"x-api-key": os.environ["S2_API_KEY"]} if os.environ.get("S2_API_KEY") else {}

    for qinfo in queries:
        qtext = str(qinfo.get("query", "")).strip()
        if not qtext:
            continue
        q_ymin = qinfo.get("year_min") if isinstance(qinfo.get("year_min"), int) else year_min
        q_ymax = qinfo.get("year_max") if isinstance(qinfo.get("year_max"), int) else year_max

        # OpenAlex
        oa_url = (
            "https://api.openalex.org/works?search="
            + urllib.parse.quote(qtext)
            + f"&per-page={max_per_query}"
            + (f"&mailto={urllib.parse.quote(mailto)}" if mailto else "")
        )
        oa_data, _, err = http_get_json(oa_url, limiter, "openalex", timeout=timeout)
        if err:
            errors.append(f"OpenAlex '{qtext}': {err}")
        for it in (oa_data or {}).get("results") or []:
            title = (it.get("display_name") or it.get("title") or "").strip()
            yr = it.get("publication_year")
            if not title or (q_ymin and yr and yr < q_ymin) or (q_ymax and yr and yr > q_ymax):
                continue
            doi = clean_doi(it.get("doi") or "")
            nt = normalize_text(title)
            if (doi and doi.lower() in seen_dois) or nt in seen_titles:
                continue
            if doi:
                seen_dois.add(doi.lower())
            seen_titles.add(nt)
            authors = [((a.get("author") or {}).get("display_name") or "").strip() for a in (it.get("authorships") or [])]
            authors = [a for a in authors if a]
            venue = (((it.get("primary_location") or {}).get("source") or {}).get("display_name")) or ""
            candidates.append({
                "source": "OpenAlex",
                "query": qtext,
                "target_section": str(qinfo.get("target_section", "")),
                "title": title,
                "authors": authors,
                "year": yr,
                "venue": venue,
                "doi": doi,
                "bib_key": _slug_bib_key(authors, yr, title),
            })

        # Semantic Scholar
        s2_url = (
            "https://api.semanticscholar.org/graph/v1/paper/search?query="
            + urllib.parse.quote(qtext)
            + f"&limit={max_per_query}&fields=title,authors,year,venue,externalIds"
        )
        s2_data, _, err = http_get_json(s2_url, limiter, "s2", timeout=timeout, headers=s2_headers)
        if err:
            errors.append(f"SemanticScholar '{qtext}': {err}")
        for it in (s2_data or {}).get("data") or []:
            title = (it.get("title") or "").strip()
            yr = it.get("year")
            if not title or (q_ymin and yr and yr < q_ymin) or (q_ymax and yr and yr > q_ymax):
                continue
            doi = clean_doi(((it.get("externalIds") or {}).get("DOI")) or "")
            nt = normalize_text(title)
            if (doi and doi.lower() in seen_dois) or nt in seen_titles:
                continue
            if doi:
                seen_dois.add(doi.lower())
            seen_titles.add(nt)
            authors = [(a.get("name") or "").strip() for a in (it.get("authors") or []) if a.get("name")]
            candidates.append({
                "source": "SemanticScholar",
                "query": qtext,
                "target_section": str(qinfo.get("target_section", "")),
                "title": title,
                "authors": authors,
                "year": yr,
                "venue": (it.get("venue") or "").strip(),
                "doi": doi,
                "bib_key": _slug_bib_key(authors, yr, title),
            })

    return candidates, errors


def _format_candidate_bib(candidates: list[dict[str, object]]) -> str:
    blocks: list[str] = [
        "% Draft candidate BibTeX entries discovered by verify_bib_api.py.",
        "% Review metadata & full text before copying into inputs/literature/references.bib.",
        "",
    ]
    used_keys: set[str] = set()
    for c in candidates:
        base_key = str(c["bib_key"])
        key = base_key
        suffix = 2
        while key in used_keys:
            key = f"{base_key}_{suffix}"
            suffix += 1
        used_keys.add(key)
        authors_str = " and ".join(c["authors"]) if c["authors"] else "Unknown"
        lines = [
            f"@article{{{key},",
            f"  title = {{{c['title']}}},",
            f"  author = {{{authors_str}}},",
            f"  year = {{{c['year'] or ''}}},",
        ]
        if c["venue"]:
            lines.append(f"  journal = {{{c['venue']}}},")
        if c["doi"]:
            lines.append(f"  doi = {{{c['doi']}}},")
        lines.append(f"  note = {{Candidate discovered via {c['source']}; verify before citing}}")
        lines.append("}")
        blocks.append("\n".join(lines))
        blocks.append("")
    return "\n".join(blocks)


def _format_candidate_md(candidates: list[dict[str, object]], errors: list[str]) -> str:
    lines = [
        "# Candidate Literature Discovery Report",
        "",
        "> Generated by `verify_bib_api.py`. Do NOT cite directly; verify full text and manually add selected entries to `inputs/literature/references.bib`.",
        "",
        "| Key | Year | First Author | Title | Venue | DOI | Source | Target Section |",
        "| :--- | :---: | :--- | :--- | :--- | :--- | :---: | :--- |",
    ]
    for c in candidates:
        fa = c["authors"][0] if c["authors"] else "n/a"
        lines.append(
            f"| `{c['bib_key']}` | {c['year'] or 'n/a'} | {fa} | {c['title']} | "
            f"{c['venue'] or 'n/a'} | {c['doi'] or 'n/a'} | {c['source']} | {c['target_section'] or 'n/a'} |"
        )
    if not candidates:
        lines.append("| *(none)* | — | — | — | — | — | — | — |")
    if errors:
        lines.extend(["", "## API Warnings / Unreachable Queries"])
        for e in errors:
            lines.append(f"- {e}")
    lines.append("")
    return "\n".join(lines)


def _format_verify_md(
    bib_path: Path,
    offline: bool,
    syntax_errors: list[str],
    hygiene: dict[str, object],
    online_results: list[dict[str, object]],
) -> str:
    mode = "Offline local hygiene" if offline else "Online Pass 2 rate-limited verification"
    lines = [
        "# Reference Verification Report (`verify_bib_api.py`)",
        "",
        f"- **Mode**: {mode}",
        f"- **BibTeX**: `{bib_path}`",
        f"- **Syntax errors**: {len(syntax_errors)}",
        f"- **Local hygiene errors**: {len(hygiene['errors'])}",
        f"- **Local hygiene warnings**: {len(hygiene['warnings'])}",
        "",
    ]
    if syntax_errors:
        lines.append("## Syntax Errors")
        for se in syntax_errors:
            lines.append(f"- {se}")
        lines.append("")
    if hygiene["errors"] or hygiene["warnings"]:
        lines.append("## Local Hygiene Issues")
        for err in hygiene["errors"]:
            lines.append(f"- [ERROR] `{err['key']}` ({err['kind']}): {err['detail']}")
        for warn in hygiene["warnings"]:
            lines.append(f"- [WARN] `{warn['key']}` ({warn['kind']}): {warn['detail']}")
        lines.append("")
    if online_results:
        lines.extend([
            "## Online Pass 2 Results",
            "",
            "| Key | Status | Source | Title Sim | Author Overlap | Detail |",
            "| :--- | :---: | :---: | :---: | :---: | :--- |",
        ])
        for r in online_results:
            lines.append(
                f"| `{r['key']}` | `{r['status']}` | {r['source']} | {r['similarity']} | {r['author_overlap']} | {r['detail']} |"
            )
        lines.append("")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Rate-limited BibTeX verifier and candidate discovery tool.")
    parser.add_argument("--bib", default="inputs/literature/references.bib", help="Path to BibTeX file.")
    parser.add_argument("--offline", action="store_true", help="Run local hygiene/consistency audit only (no network).")
    parser.add_argument("--discover", nargs="+", help="One or more search queries for candidate discovery.")
    parser.add_argument("--from-outline", help="Read literature_search_directions from extracted/outline_plan.json.")
    parser.add_argument("--year-min", type=int, help="Minimum publication year for discovery.")
    parser.add_argument("--year-max", type=int, help="Maximum publication year for discovery.")
    parser.add_argument("--max-per-query", type=int, default=5, help="Max results per API per query.")
    parser.add_argument("--out-md", help="Output Markdown path for discovery report.")
    parser.add_argument("--out-bib", help="Output draft BibTeX path for discovery results (never mutates references.bib).")
    parser.add_argument("--json", dest="json_out", help="Optional JSON report output path.")
    parser.add_argument("--md", dest="md_out", help="Optional Markdown verification report path.")
    parser.add_argument("--timeout", type=int, default=15, help="HTTP timeout per request in seconds.")
    parser.add_argument("--mailto", default="", help="Optional contact email for CrossRef/OpenAlex polite pool.")
    parser.add_argument("--check-dblp", action="store_true", help="Force DBLP lookup during preprint supersession checks.")
    args = parser.parse_args()

    limiter = RateLimiter()

    # Discovery mode
    if args.discover or args.from_outline:
        queries: list[dict[str, object]] = []
        if args.discover:
            queries.extend({"query": q} for q in args.discover)
        if args.from_outline:
            op = Path(args.from_outline)
            if not op.is_file():
                print(f"[ERROR] Outline plan file not found: {op}")
                return 1
            try:
                odata = json.loads(op.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError) as exc:
                print(f"[ERROR] Could not parse outline plan JSON: {exc}")
                return 1
            for item in odata.get("literature_search_directions") or []:
                if isinstance(item, dict) and item.get("query"):
                    queries.append(item)

        if not queries:
            print("[OK] No discovery queries provided or listed in outline_plan.json.")
            return 0

        candidates, errors = discover_candidates(
            queries, limiter, args.timeout, args.mailto, args.year_min, args.year_max, args.max_per_query
        )
        print(f"=== Candidate Literature Discovery ({len(candidates)} unique candidates) ===")
        for e in errors:
            print(f"[WARN] {e}")

        if args.out_md:
            out_md = Path(args.out_md)
            out_md.parent.mkdir(parents=True, exist_ok=True)
            out_md.write_text(_format_candidate_md(candidates, errors), encoding="utf-8")
            print(f"[OK] Wrote candidate report: {out_md}")
        if args.out_bib:
            out_bib = Path(args.out_bib)
            out_bib.parent.mkdir(parents=True, exist_ok=True)
            out_bib.write_text(_format_candidate_bib(candidates), encoding="utf-8")
            print(f"[OK] Wrote draft candidate BibTeX: {out_bib}")
        if args.json_out:
            jp = Path(args.json_out)
            jp.parent.mkdir(parents=True, exist_ok=True)
            jp.write_text(json.dumps({"candidates": candidates, "errors": errors}, indent=2, ensure_ascii=False), encoding="utf-8")
        print("[INFO] inputs/literature/references.bib was NOT modified.")
        return 0

    # Verification mode
    bib_path = Path(args.bib)
    entries, syntax_errors = parse_bibtex_entries(bib_path)
    hygiene = audit_local_hygiene(entries)
    online_results: list[dict[str, object]] = []

    if not args.offline and entries:
        for entry in entries:
            res = verify_entry_online(entry, limiter, args.timeout, args.mailto, args.check_dblp)
            online_results.append(res)

    counts: dict[str, int] = {}
    for r in online_results:
        st = str(r["status"])
        counts[st] = counts.get(st, 0) + 1

    hard_errors = len(syntax_errors) + len(hygiene["errors"])
    if not args.offline:
        hard_errors += counts.get("chimeric", 0) + counts.get("not_found", 0)

    print(f"=== BibTeX Verification ({'OFFLINE' if args.offline else 'ONLINE'} | {len(entries)} entries) ===")
    for se in syntax_errors:
        print(f"[FAIL] {se}")
    for err in hygiene["errors"]:
        print(f"[FAIL] {err['key']} ({err['kind']}): {err['detail']}")
    for warn in hygiene["warnings"]:
        print(f"[WARN] {warn['key']} ({warn['kind']}): {warn['detail']}")
    for r in online_results:
        tag = "[FAIL]" if r["status"] in {"chimeric", "not_found"} else ("[WARN]" if r["status"] in {"modified", "preprint_superseded", "suspicious", "unverified"} else "[OK]")
        print(f"{tag} {r['key']}: {r['status']} ({r['detail']})")

    report = {
        "mode": "offline" if args.offline else "online",
        "bib_path": str(bib_path),
        "entries_count": len(entries),
        "syntax_errors": syntax_errors,
        "hygiene": hygiene,
        "online_results": online_results,
        "online_counts": counts,
        "hard_errors": hard_errors,
    }
    if args.json_out:
        jp = Path(args.json_out)
        jp.parent.mkdir(parents=True, exist_ok=True)
        jp.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    if args.md_out:
        mp = Path(args.md_out)
        mp.parent.mkdir(parents=True, exist_ok=True)
        mp.write_text(_format_verify_md(bib_path, args.offline, syntax_errors, hygiene, online_results), encoding="utf-8")

    print(f"=== Result: {'FAIL' if hard_errors else 'PASS'} (hard errors: {hard_errors}) ===")
    return 1 if hard_errors else 0


if __name__ == "__main__":
    sys.exit(main())
