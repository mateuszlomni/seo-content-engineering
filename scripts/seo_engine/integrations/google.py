"""Google Search Console API + Google Analytics Data API (GA4).

Auth: OAuth 2.0 access token in env (GSC_ACCESS_TOKEN / GA4_ACCESS_TOKEN), e.g.
  gcloud auth application-default login --scopes=https://www.googleapis.com/auth/webmasters.readonly,https://www.googleapis.com/auth/analytics.readonly
  export GSC_ACCESS_TOKEN=$(gcloud auth application-default print-access-token)
Tokens expire (~1h). Service-account JWT signing is intentionally not
reimplemented here (needs RSA crypto); use gcloud or an MCP server instead.
"""
from __future__ import annotations

import csv
import os
from typing import Any, Dict, List, Optional
from urllib.parse import quote

from ..http import api_json

GSC_BASE = "https://searchconsole.googleapis.com/webmasters/v3"
GSC_INSPECT = "https://searchconsole.googleapis.com/v1/urlInspection/index:inspect"
GA4_BASE = "https://analyticsdata.googleapis.com/v1beta"


def _auth(env: str) -> Dict[str, str]:
    tok = os.environ.get(env)
    if not tok:
        raise RuntimeError(f"{env} not set — see .env.example")
    return {"Authorization": f"Bearer {tok}"}


def gsc_search_analytics(site: str, start: str, end: str, dimensions: List[str],
                         filters: Optional[List[Dict[str, str]]] = None, row_limit: int = 25000) -> List[Dict[str, Any]]:
    body: Dict[str, Any] = {"startDate": start, "endDate": end, "dimensions": dimensions,
                            "rowLimit": row_limit, "dataState": "final"}
    if filters:
        body["dimensionFilterGroups"] = [{"filters": filters}]
    status, data = api_json(f"{GSC_BASE}/sites/{quote(site, safe='')}/searchAnalytics/query", "POST", body,
                            _auth("GSC_ACCESS_TOKEN"))
    if status != 200:
        raise RuntimeError(f"GSC HTTP {status}: {str(data)[:300]}")
    rows = []
    for r in data.get("rows", []):
        rec = dict(zip(dimensions, r["keys"]))
        rec.update({k: r[k] for k in ("clicks", "impressions", "ctr", "position")})
        rows.append(rec)
    return rows


def gsc_to_csv(rows: List[Dict[str, Any]], path: str) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["query", "page", "clicks", "impressions", "ctr", "position"], extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


def gsc_inspect(site: str, url: str, language: str = "pl-PL") -> Dict[str, Any]:
    status, data = api_json(GSC_INSPECT, "POST", {"inspectionUrl": url, "siteUrl": site, "languageCode": language},
                            _auth("GSC_ACCESS_TOKEN"))
    if status != 200:
        raise RuntimeError(f"URL Inspection HTTP {status}: {str(data)[:300]}")
    idx = data.get("inspectionResult", {}).get("indexStatusResult", {})
    return {"verdict": idx.get("verdict"), "coverage": idx.get("coverageState"), "robots": idx.get("robotsTxtState"),
            "indexing": idx.get("indexingState"), "google_canonical": idx.get("googleCanonical"),
            "user_canonical": idx.get("userCanonical"), "last_crawl": idx.get("lastCrawlTime")}


def ga4_report(property_id: str, start: str, end: str, dimensions: List[str], metrics: List[str],
               page_path: Optional[str] = None, organic_only: bool = True) -> List[Dict[str, Any]]:
    body: Dict[str, Any] = {"dateRanges": [{"startDate": start, "endDate": end}],
                            "dimensions": [{"name": d} for d in dimensions], "metrics": [{"name": m} for m in metrics]}
    exprs = []
    if organic_only:
        exprs.append({"filter": {"fieldName": "sessionDefaultChannelGroup", "stringFilter": {"value": "Organic Search"}}})
    if page_path:
        exprs.append({"filter": {"fieldName": "landingPagePlusQueryString", "stringFilter": {"matchType": "BEGINS_WITH", "value": page_path}}})
    if exprs:
        body["dimensionFilter"] = {"andGroup": {"expressions": exprs}}
    status, data = api_json(f"{GA4_BASE}/properties/{property_id}:runReport", "POST", body, _auth("GA4_ACCESS_TOKEN"))
    if status != 200:
        raise RuntimeError(f"GA4 HTTP {status}: {str(data)[:300]}")
    out = []
    for r in data.get("rows", []):
        rec = {d: v["value"] for d, v in zip(dimensions, r.get("dimensionValues", []))}
        rec.update({m: float(v["value"]) for m, v in zip(metrics, r.get("metricValues", []))})
        out.append(rec)
    return out
