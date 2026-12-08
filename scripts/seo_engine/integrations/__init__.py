"""Integration registry and capability detection.

An integration is USED only when (a) enabled in project.config.yaml AND
(b) its credentials are present in environment variables. Otherwise the
documented fallback is used. A missing paid tool never blocks the workflow
when a reliable alternative exists; the gap is recorded in `data_gaps`.

Endpoints follow the vendors' public API docs (see references/integrations.md).
They were NOT exercised against live accounts while building this system —
run `seo.py integrations status` then a single smoke call before relying on one.
"""
from __future__ import annotations

import os
from typing import Any, Dict

REGISTRY: Dict[str, Dict[str, Any]] = {
    "gsc": {"env": ["GSC_ACCESS_TOKEN"], "paid": False,
            "provides": "queries/pages/clicks/impressions/CTR/position, URL inspection",
            "fallback": "GSC UI export (Performance > Export CSV: query,page,clicks,impressions,position)"},
    "ga4": {"env": ["GA4_ACCESS_TOKEN"], "paid": False, "provides": "organic sessions, engagement, conversions",
            "fallback": "GA4 UI export (Explorations) to CSV"},
    "dataforseo": {"env": ["DATAFORSEO_LOGIN", "DATAFORSEO_PASSWORD"], "paid": True,
                   "provides": "Google SERP TOP10, PAA, AI Overview items, search volume",
                   "fallback": "manual SERP capture CSV (serp.py --manual) + volumes marked unavailable"},
    "semrush": {"env": ["SEMRUSH_API_KEY"], "paid": True, "provides": "keyword volume, KD, CPC",
                "fallback": "DataForSEO, Ahrefs, or volume_status=unavailable"},
    "ahrefs": {"env": ["AHREFS_API_TOKEN"], "paid": True, "provides": "keyword volume, KD, backlinks",
               "fallback": "Semrush/DataForSEO, or volume_status=unavailable"},
    "firecrawl": {"env": ["FIRECRAWL_API_KEY"], "paid": True, "provides": "clean Markdown extraction of competitor pages",
                  "fallback": "built-in fetch + HTML parser (robots.txt respected) or WebFetch tool"},
    "screaming_frog": {"env": [], "paid": True, "provides": "full crawl export (internal_all.csv)",
                       "fallback": "sitemap.xml + page fetch (inventory.py)"},
    "wordpress": {"env": ["WP_USERNAME", "WP_APP_PASSWORD"], "paid": False, "provides": "create DRAFT posts via REST API",
                  "fallback": "Markdown export for manual paste"},
    "prestashop": {"env": ["PRESTASHOP_WS_KEY"], "paid": False, "provides": "CMS page XML payload",
                   "fallback": "Markdown/HTML export"},
    "anthropic_crossmodel": {"env": ["ANTHROPIC_API_KEY"], "paid": True,
                             "provides": "second-model audit via Messages API (different model than the writer)",
                             "fallback": "fresh-context Claude Code subagent; if none — explicit LIMITED independence"},
}


def status(config: Dict[str, Any]) -> Dict[str, Any]:
    integ = config.get("integrations", {})
    out = {}
    for name, spec in REGISTRY.items():
        enabled = bool((integ.get(name) or {}).get("enabled")) if name not in ("wordpress", "prestashop", "anthropic_crossmodel") \
            else (integ.get("cms", {}).get("type") == name if name != "anthropic_crossmodel" else True)
        creds = all(os.environ.get(e) for e in spec["env"]) if spec["env"] else \
            bool(config.get("data_sources", {}).get("screaming_frog_export"))
        usable = enabled and creds
        out[name] = {"enabled_in_config": enabled, "credentials_present": creds, "usable": usable,
                     "paid": spec["paid"], "provides": spec["provides"],
                     "fallback": None if usable else spec["fallback"]}
    return out
