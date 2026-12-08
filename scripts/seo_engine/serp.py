"""SERP normalisation. Accepts exactly what is available and labels the rest.

Inputs (pick one):
  --dataforseo <raw.json>   response of /v3/serp/google/organic/live/advanced
  --manual <file.csv>       columns: position,url,title[,snippet][,type]  (manual export
                            from a browser in the target country, incognito, with
                            location set — the method is recorded)
  --none                    no SERP access: writes an explicit UNAVAILABLE record

Never fabricates positions, PAA, AI Overviews or volumes.
"""
from __future__ import annotations

import csv
from typing import Any, Dict, List, Optional

from .common import EXIT_OK, emit, load_json, meta_block, now_iso

ALTERNATIVES = [
    "Connect DataForSEO (DATAFORSEO_LOGIN/PASSWORD) — SERP incl. PAA and AI Overview items",
    "Semrush or Ahrefs API (keyword + SERP features) if the project has a plan with API units",
    "Manual capture: Google in the target country/language (incognito, location set, signed out), "
    "save TOP10 URLs, PAA questions and AI Overview presence/sources to manual CSV — record date, device, location",
    "Google Search Console: queries the site already ranks for (own data, not competitors)",
    "Google autocomplete / related searches captured manually",
]


def unavailable(keyword: str, country: str, language: str, run_id: str, reason: str) -> Dict[str, Any]:
    return {
        "meta": meta_block("serp-intelligence-agent", run_id, status="OK",
                           data_gaps=[f"SERP data unavailable: {reason}"]),
        "keyword": keyword, "country": country, "language": language,
        "availability": "UNAVAILABLE",
        "collected_at": now_iso(), "method": None,
        "organic": [], "people_also_ask": [], "related_searches": [],
        "ai_overview": {"status": "UNKNOWN", "present": None, "cited_sources": []},
        "features": [],
        "alternatives": ALTERNATIVES,
    }


def from_dataforseo(raw: Dict[str, Any], keyword: str, country: str, language: str, run_id: str) -> Dict[str, Any]:
    tasks = raw.get("tasks") or []
    if not tasks or tasks[0].get("status_code") != 20000 or not tasks[0].get("result"):
        msg = tasks[0].get("status_message") if tasks else "empty response"
        return unavailable(keyword, country, language, run_id, f"DataForSEO error: {msg}")
    result = tasks[0]["result"][0]
    organic, paa, related, features = [], [], [], set()
    aio = {"status": "NOT_PRESENT", "present": False, "cited_sources": []}
    for it in result.get("items", []) or []:
        t = it.get("type")
        features.add(t)
        if t == "organic":
            organic.append({"position": it.get("rank_group"), "url": it.get("url"), "title": it.get("title"),
                            "snippet": it.get("description"), "domain": it.get("domain")})
        elif t == "people_also_ask":
            for q in it.get("items", []) or []:
                if q.get("title"):
                    paa.append({"question": q["title"]})
        elif t == "related_searches":
            related += [x for x in it.get("items", []) or [] if isinstance(x, str)]
        elif t == "ai_overview":
            refs = it.get("references") or []
            aio = {"status": "PRESENT", "present": True,
                   "cited_sources": [{"url": r.get("url"), "title": r.get("title"), "domain": r.get("domain")} for r in refs]}
    return {
        "meta": meta_block("serp-intelligence-agent", run_id),
        "keyword": keyword, "country": country, "language": language, "availability": "AVAILABLE",
        "collected_at": result.get("datetime") or now_iso(),
        "method": "DataForSEO SERP API (google organic live advanced)",
        "organic": organic[:10], "people_also_ask": paa, "related_searches": related,
        "ai_overview": aio, "features": sorted(f for f in features if f), "alternatives": [],
    }


def from_manual(path: str, keyword: str, country: str, language: str, run_id: str, method_note: str) -> Dict[str, Any]:
    organic, paa, related = [], [], []
    aio = {"status": "UNKNOWN", "present": None, "cited_sources": []}
    with open(path, encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            t = (r.get("type") or "organic").strip()
            if t == "organic":
                organic.append({"position": int(r["position"]), "url": r["url"], "title": r.get("title"),
                                "snippet": r.get("snippet")})
            elif t == "paa":
                paa.append({"question": r.get("title")})
            elif t == "related":
                related.append(r.get("title"))
            elif t == "ai_overview_source":
                aio["status"], aio["present"] = "PRESENT", True
                aio["cited_sources"].append({"url": r["url"], "title": r.get("title")})
            elif t == "ai_overview_absent":
                aio = {"status": "NOT_PRESENT", "present": False, "cited_sources": []}
    gaps = [] if organic else ["manual SERP file had no organic rows"]
    if aio["status"] == "UNKNOWN":
        gaps.append("AI Overview presence not recorded in manual capture")
    return {
        "meta": meta_block("serp-intelligence-agent", run_id, data_gaps=gaps),
        "keyword": keyword, "country": country, "language": language,
        "availability": "AVAILABLE" if organic else "PARTIAL",
        "collected_at": now_iso(), "method": f"manual capture: {method_note}",
        "organic": sorted(organic, key=lambda x: x["position"])[:10], "people_also_ask": paa,
        "related_searches": related, "ai_overview": aio, "features": [], "alternatives": [] if organic else ALTERNATIVES,
    }


def cli(args) -> int:
    if args.dataforseo:
        res = from_dataforseo(load_json(args.dataforseo), args.keyword, args.country, args.language, args.run_id)
    elif args.manual:
        res = from_manual(args.manual, args.keyword, args.country, args.language, args.run_id,
                          args.method_note or "not described")
    else:
        res = unavailable(args.keyword, args.country, args.language, args.run_id,
                          args.reason or "no SERP integration configured and no manual capture provided")
    from .common import validate_schema
    errs = validate_schema(res, "serp.schema.json")
    if errs:
        raise SystemExit("serp output failed schema: " + "; ".join(errs))
    emit({"availability": res["availability"], "organic": len(res["organic"]), "paa": len(res["people_also_ask"]),
          "ai_overview": res["ai_overview"]["status"], "data_gaps": res["meta"]["data_gaps"]})
    if args.out:
        from .common import write_json
        write_json(args.out, res)
    return EXIT_OK
