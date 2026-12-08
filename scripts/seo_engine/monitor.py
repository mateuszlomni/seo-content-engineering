"""Post-publication monitoring (7/14/30/60/90 days).

monitor-plan     : writes the checkpoint schedule for a published URL.
monitor-evaluate : compares a snapshot with the baseline and proposes actions.
                   Time passing alone NEVER triggers an update — only signals do.

Snapshot format: schemas/monitoring-snapshot.schema.json. Snapshots come from
GSC/GA4 integrations or CSV exports; missing metrics stay null (not zero).
"""
from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any, Dict, List, Optional

from .common import EXIT_OK, emit, load_json, load_yaml, meta_block, validate_schema, write_json


def plan(url: str, published: str, checkpoints: List[int], baseline_days: int) -> Dict[str, Any]:
    p = dt.date.fromisoformat(published)
    return {
        "url": url, "published": published,
        "baseline_window": {"start": (p - dt.timedelta(days=baseline_days)).isoformat(), "end": (p - dt.timedelta(days=1)).isoformat(),
                            "note": "for a NEW URL the baseline is the site/cluster; for an UPDATE it is the same URL before the change"},
        "checkpoints": [{"day": d, "date": (p + dt.timedelta(days=d)).isoformat(), "status": "scheduled"} for d in checkpoints],
        "metrics": ["indexed", "impressions", "clicks", "ctr", "avg_position", "ranking_queries", "conversions",
                    "engaged_sessions", "organic_sessions", "ai_visibility", "cannibalizing_urls", "content_freshness_flags",
                    "competitor_changes"],
        "note": "GSC data lags ~2-3 days; compare equal-length windows; same weekdays.",
    }


def _pct(a: Optional[float], b: Optional[float]) -> Optional[float]:
    if a is None or b is None or b == 0:
        return None
    return round((a - b) / b, 3)


def evaluate(baseline: Dict[str, Any], current: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
    findings: List[Dict[str, Any]] = []
    m0, m1 = baseline["metrics"], current["metrics"]
    day = current["days_since_publication"]
    deltas = {k: _pct(m1.get(k), m0.get(k)) for k in ("impressions", "clicks", "ctr", "conversions", "organic_sessions")}
    pos0, pos1 = m0.get("avg_position"), m1.get("avg_position")

    def add(kind, severity, detail, action):
        findings.append({"type": kind, "severity": severity, "detail": detail, "proposed_action": action})

    if m1.get("indexed") is False:
        add("not_indexed", "high" if day >= 14 else "info", f"URL not indexed after {day} days",
            "URL Inspection: check canonical, noindex, sitemap, internal links; request indexing once" if day >= 14 else "wait; re-check at next checkpoint")
    if day >= 30 and (m1.get("impressions") or 0) > 500 and m1.get("ctr") is not None and m1["ctr"] < 0.01 and pos1 and pos1 <= 10:
        add("low_ctr", "medium", f"CTR {m1['ctr']:.2%} at avg position {pos1}", "test title/meta description against the query intent shown in GSC")
    if pos0 and pos1 and day >= 30 and pos1 - pos0 >= 5:
        add("position_drop", "medium", f"avg position {pos0} -> {pos1}", "check competitor changes, intent shift, cannibalization before editing")
    if deltas["clicks"] is not None and deltas["clicks"] <= -0.3 and day >= 30:
        add("traffic_drop", "high", f"clicks {deltas['clicks']:.0%} vs baseline", "CONTENT_RECOVERY diagnostics (seasonality, updates, SERP features, tech)")
    if (m1.get("cannibalizing_urls") or []):
        add("cannibalization", "high", f"other URLs rank for the same queries: {m1['cannibalizing_urls'][:3]}", "run CANNIBALIZATION mode")
    new_q = set(m1.get("top_queries") or []) - set(m0.get("top_queries") or [])
    if len(new_q) >= 5:
        add("new_queries", "info", f"{len(new_q)} new queries, e.g. {sorted(new_q)[:5]}", "consider a section answering them if intent matches")
    for f in m1.get("content_freshness_flags") or []:
        add("freshness", "medium", f, "fact-check the affected claims; update only those passages")
    if m1.get("ai_visibility") is None:
        add("ai_visibility_unmeasured", "info", "AI visibility not measured", "only measure with allowed tools; never infer")

    caveats = []
    for k in ("google_updates", "seasonality", "site_changes", "tracking_changes"):
        if context.get(k):
            caveats.append(f"{k}: {context[k]}")
    if caveats and any(f["severity"] == "high" for f in findings):
        for f in findings:
            f["confounders"] = caveats
    actionable = [f for f in findings if f["severity"] in ("high", "medium")]
    return {"checkpoint_day": day, "deltas_vs_baseline": deltas, "position": {"baseline": pos0, "current": pos1},
            "findings": findings, "recommendation": "UPDATE_PROPOSED" if actionable else "NO_ACTION",
            "rule": "no update just because time passed; every proposal is tied to a signal", "caveats": caveats}


def cli(args) -> int:
    if args.cmd == "monitor-plan":
        cfg = load_yaml(args.config)
        res = plan(args.url, args.published, cfg["monitoring"]["checkpoints_days"], cfg["monitoring"].get("baseline_days", 28))
    else:
        b, c = load_json(args.baseline), load_json(args.current)
        for name, snap in (("baseline", b), ("current", c)):
            errs = validate_schema(snap, "monitoring-snapshot.schema.json")
            if errs:
                raise SystemExit(f"{name} snapshot invalid: {errs[:5]}")
        res = evaluate(b, c, load_json(args.context) if args.context else {})
        res["meta"] = meta_block("content-performance-analyst", args.run_id or "adhoc")
    emit(res, args.out)
    return EXIT_OK
