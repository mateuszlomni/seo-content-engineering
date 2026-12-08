"""Cannibalization analysis.

Signals (each reported separately so the agent can reason about them):
  * text overlap of the target topic with each URL's title / H1 / H2 / slug
    (prefix-stem Jaccard/containment — a heuristic, labelled as such)
  * GSC: URLs already receiving impressions for the target query family
  * page-type / intent mismatch (product/category vs article)
  * multiple existing URLs competing for the same query (merge candidates)

The script RECOMMENDS a decision; the Cannibalization Agent must confirm or
override it with a written justification (validated by `brief.py`).
"""
from __future__ import annotations

import csv
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

from .common import EXIT_OK, containment, emit, jaccard, load_json, meta_block, stems

INTENT_PAGE_TYPES = {
    "informational": {"article", "other"},
    "commercial": {"article", "category", "other"},
    "transactional": {"product", "category", "service"},
    "navigational": {"other", "service"},
    "mixed": {"article", "category", "product", "service", "other"},
}


def _slug_text(url: str) -> str:
    return urlparse(url).path.replace("-", " ").replace("/", " ")


def load_gsc_csv(path: str) -> List[Dict[str, Any]]:
    """Columns: query,page,clicks,impressions,position (GSC export / API dump)."""
    rows = []
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            rows.append({"query": r["query"], "page": r["page"], "clicks": float(r.get("clicks") or 0),
                         "impressions": float(r.get("impressions") or 0), "position": float(r.get("position") or 0)})
    return rows


def analyse(inventory: Dict[str, Any], primary_keyword: str, secondary: List[str], intent: str,
            gsc_rows: Optional[List[Dict[str, Any]]] = None, run_id: str = "adhoc") -> Dict[str, Any]:
    target = stems(primary_keyword)
    family = [target] + [stems(k) for k in secondary]
    all_target = set(s for f in family for s in f)
    candidates = []
    for p in inventory["pages"]:
        title_s = stems(p.get("title") or "")
        h1_s = stems(" ".join(p.get("h1") or []))
        h2_s = stems(" ".join(p.get("h2") or []))
        slug_s = stems(_slug_text(p["url"]))
        sig = {
            "title": round(containment(target, title_s), 2),
            "h1": round(containment(target, h1_s), 2),
            "slug": round(containment(target, slug_s), 2),
            "h2_topic_overlap": round(jaccard(all_target, h2_s), 2) if h2_s else 0.0,
        }
        fetched = p.get("fetched", False)
        score = (0.35 * sig["title"] + 0.30 * sig["h1"] + 0.15 * sig["h2_topic_overlap"] + 0.20 * sig["slug"]) if fetched \
            else sig["slug"] * 0.7          # weaker evidence without page content
        if score >= 0.25:
            candidates.append({"url": p["url"], "page_type": p.get("page_type", "other"), "title": p.get("title"),
                               "h1": p.get("h1"), "text_overlap": round(score, 2), "signals": sig,
                               "evidence_level": "page_content" if fetched else "slug_only"})

    gsc_by_page: Dict[str, Dict[str, float]] = defaultdict(lambda: {"impressions": 0.0, "clicks": 0.0, "queries": 0})
    if gsc_rows:
        for r in gsc_rows:
            qs = stems(r["query"])
            if containment(target, qs) >= 0.75 or any(containment(f, qs) >= 0.9 for f in family[1:] if f):
                g = gsc_by_page[r["page"]]
                g["impressions"] += r["impressions"]
                g["clicks"] += r["clicks"]
                g["queries"] += 1
        known = {c["url"] for c in candidates}
        for page, g in gsc_by_page.items():
            if page not in known:
                candidates.append({"url": page, "page_type": "unknown", "title": None, "h1": None, "text_overlap": 0.0,
                                   "signals": {}, "evidence_level": "gsc_only"})
        for c in candidates:
            c["gsc"] = dict(gsc_by_page.get(c["url"], {"impressions": 0.0, "clicks": 0.0, "queries": 0}))

    for c in candidates:
        c["intent_compatible"] = c["page_type"] in INTENT_PAGE_TYPES.get(intent, set()) or c["page_type"] == "unknown"
        gsc_imp = c.get("gsc", {}).get("impressions", 0)
        c["risk"] = "high" if (c["text_overlap"] >= 0.6 or gsc_imp >= 100) and c["intent_compatible"] else \
                    "medium" if c["text_overlap"] >= 0.4 or gsc_imp > 0 else "low"
    candidates.sort(key=lambda c: (-{"high": 2, "medium": 1, "low": 0}[c["risk"]], -c["text_overlap"]))

    high = [c for c in candidates if c["risk"] == "high"]
    medium = [c for c in candidates if c["risk"] == "medium"]
    mismatched = [c for c in candidates if c["text_overlap"] >= 0.6 and not c["intent_compatible"]]
    if len(high) >= 2:
        rec, why = "MERGE", f"{len(high)} existing URLs already target this query family with compatible intent"
    elif len(high) == 1:
        c = high[0]
        rec = "UPDATE_EXISTING" if c["text_overlap"] >= 0.6 else "EXPAND_EXISTING"
        why = f"{c['url']} already covers the topic (overlap {c['text_overlap']}, GSC impressions {c.get('gsc', {}).get('impressions', 'n/a')})"
    elif mismatched:
        rec, why = "SPLIT", "a URL with a different page type/intent overlaps — create separate content with distinct intent and link both"
    elif medium:
        rec, why = "CREATE_NEW", "partial overlap only — create new content but differentiate angle and link to related URLs"
    else:
        rec, why = "CREATE_NEW", "no overlapping URL found in the analysed inventory"

    gaps = list(inventory.get("meta", {}).get("data_gaps", []))
    if not gsc_rows:
        gaps.append("GSC data unavailable — ranking overlap not measured; decision based on on-page signals only")
    return {
        "meta": meta_block("cannibalization-agent", run_id, data_gaps=gaps),
        "target": {"primary_keyword": primary_keyword, "secondary": secondary, "intent": intent},
        "method": "prefix-stem overlap heuristic (title/H1/H2/slug) + GSC query/page overlap if provided",
        "pages_analysed": len(inventory["pages"]),
        "candidates": candidates[:25],
        "recommended_decision": rec,
        "recommendation_reason": why,
        "decision": None,
        "justification": None,
    }


def cli(args) -> int:
    inv = load_json(args.inventory)
    gsc = load_gsc_csv(args.gsc) if args.gsc else None
    res = analyse(inv, args.keyword, args.secondary or [], args.intent, gsc, args.run_id or "adhoc")
    emit({"recommended_decision": res["recommended_decision"], "recommendation_reason": res["recommendation_reason"],
          "candidates": [(c["url"], c["risk"], c["text_overlap"]) for c in res["candidates"][:10]],
          "data_gaps": res["meta"]["data_gaps"]})
    if args.out:
        from .common import write_json
        write_json(args.out, res)
    return EXIT_OK
