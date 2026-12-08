"""DataForSEO, Semrush, Ahrefs and Firecrawl clients (thin, stdlib-only).

Respect vendors' rate limits and terms: these functions make ONE request per
call; batch keywords instead of looping. Costs are billed by the vendor.
"""
from __future__ import annotations

import base64
import csv
import io
import os
from typing import Any, Dict, List
from urllib.parse import urlencode

from ..http import api_json, request

DFS = "https://api.dataforseo.com/v3"


def _dfs_auth() -> Dict[str, str]:
    login, pwd = os.environ.get("DATAFORSEO_LOGIN"), os.environ.get("DATAFORSEO_PASSWORD")
    if not (login and pwd):
        raise RuntimeError("DATAFORSEO_LOGIN / DATAFORSEO_PASSWORD not set")
    return {"Authorization": "Basic " + base64.b64encode(f"{login}:{pwd}".encode()).decode()}


def dataforseo_serp(keyword: str, location_code: int, language_code: str, depth: int = 10) -> Dict[str, Any]:
    """Raw response; normalise with serp.from_dataforseo(). location_code e.g. 2616 = Poland."""
    status, data = api_json(f"{DFS}/serp/google/organic/live/advanced", "POST",
                            [{"keyword": keyword, "location_code": location_code, "language_code": language_code,
                              "depth": depth, "device": "desktop"}], _dfs_auth())
    if status != 200:
        raise RuntimeError(f"DataForSEO HTTP {status}: {str(data)[:300]}")
    return data


def dataforseo_volume(keywords: List[str], location_code: int, language_code: str) -> List[Dict[str, Any]]:
    status, data = api_json(f"{DFS}/keywords_data/google_ads/search_volume/live", "POST",
                            [{"keywords": keywords, "location_code": location_code, "language_code": language_code}],
                            _dfs_auth())
    if status != 200:
        raise RuntimeError(f"DataForSEO HTTP {status}: {str(data)[:300]}")
    res = ((data.get("tasks") or [{}])[0].get("result")) or []
    return [{"keyword": r.get("keyword"), "volume": r.get("search_volume"), "source": "dataforseo/google_ads",
             "volume_status": "measured" if r.get("search_volume") is not None else "unavailable"} for r in res]


def semrush_phrase(phrase: str, database: str) -> Dict[str, Any]:
    key = os.environ.get("SEMRUSH_API_KEY")
    if not key:
        raise RuntimeError("SEMRUSH_API_KEY not set")
    q = urlencode({"type": "phrase_this", "key": key, "phrase": phrase, "database": database,
                   "export_columns": "Ph,Nq,Kd,Cp,Co"})
    status, _, body = request(f"https://api.semrush.com/?{q}", respect_robots=False)
    text = body.decode("utf-8", "replace")
    if status != 200 or text.startswith("ERROR"):
        raise RuntimeError(f"Semrush: {status} {text[:200]}")
    rows = list(csv.reader(io.StringIO(text), delimiter=";"))
    if len(rows) < 2:
        return {"keyword": phrase, "volume": None, "volume_status": "unavailable", "source": "semrush"}
    rec = dict(zip(rows[0], rows[1]))
    return {"keyword": phrase, "volume": int(rec.get("Search Volume") or 0), "kd": rec.get("Keyword Difficulty"),
            "cpc": rec.get("CPC"), "volume_status": "measured", "source": f"semrush/{database}"}


def ahrefs_overview(keywords: List[str], country: str) -> List[Dict[str, Any]]:
    tok = os.environ.get("AHREFS_API_TOKEN")
    if not tok:
        raise RuntimeError("AHREFS_API_TOKEN not set")
    q = urlencode({"select": "keyword,volume,difficulty", "country": country.lower(), "keywords": ",".join(keywords)})
    status, data = api_json(f"https://api.ahrefs.com/v3/keywords-explorer/overview?{q}", "GET", None,
                            {"Authorization": f"Bearer {tok}"})
    if status != 200:
        raise RuntimeError(f"Ahrefs HTTP {status}: {str(data)[:300]}")
    return [{"keyword": k.get("keyword"), "volume": k.get("volume"), "kd": k.get("difficulty"),
             "volume_status": "measured" if k.get("volume") is not None else "unavailable", "source": "ahrefs"}
            for k in data.get("keywords", [])]


def firecrawl_scrape(url: str) -> Dict[str, Any]:
    key = os.environ.get("FIRECRAWL_API_KEY")
    if not key:
        raise RuntimeError("FIRECRAWL_API_KEY not set")
    base = os.environ.get("FIRECRAWL_API_BASE", "https://api.firecrawl.dev/v1")
    status, data = api_json(f"{base}/scrape", "POST", {"url": url, "formats": ["markdown"]},
                            {"Authorization": f"Bearer {key}"})
    if status != 200 or not data.get("success", True):
        raise RuntimeError(f"Firecrawl HTTP {status}: {str(data)[:300]}")
    d = data.get("data", {})
    return {"url": url, "markdown": d.get("markdown"), "metadata": d.get("metadata", {})}
