#!/usr/bin/env python3
"""SEO Content Engineering System — single CLI entry point.

Run from the skill root:   python scripts/seo.py <command> [options]
Every command prints JSON; exit codes: 0 ok, 2 blocked by a rule, 3 needs a human,
64 usage error. See references/cli.md for the full command reference.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from seo_engine import (audit, brief, cannibal, claims, crossmodel, gate, inventory, language,  # noqa: E402
                        links, monitor, sections, serp, state, technical, visuals)
from seo_engine.common import EXIT_BLOCKED, EXIT_OK, emit, load_yaml, validate_schema  # noqa: E402


def cmd_validate_config(a) -> int:
    cfg = load_yaml(a.config)
    errs = validate_schema(cfg, "project-config.schema.json")
    warnings = []
    if not errs:
        if cfg["publication"]["allow_auto_publish"]:
            warnings.append("allow_auto_publish=true — make sure the owner decided this in writing")
        if cfg["content_risk"]["level"] in ("high", "ymyl") and not cfg["content_risk"].get("require_expert_review"):
            warnings.append("high/YMYL risk without require_expert_review")
        if not cfg["brand"].get("author_profiles"):
            warnings.append("no author_profiles — E-E-A-T 'Who' cannot be satisfied with real authors")
    emit({"ok": not errs, "errors": errs, "warnings": warnings})
    return EXIT_OK if not errs else EXIT_BLOCKED


def cmd_integrations(a) -> int:
    from seo_engine.integrations import status
    emit(status(load_yaml(a.config)))
    return EXIT_OK


def build() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="seo.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="command", required=True)

    s = sub.add_parser("validate-config", help="validate project.config.yaml")
    s.add_argument("config")
    s.set_defaults(fn=cmd_validate_config)

    s = sub.add_parser("integrations", help="which integrations are usable + fallbacks")
    s.add_argument("--config", required=True)
    s.set_defaults(fn=cmd_integrations)

    s = sub.add_parser("state", help="run state, stages and human gates")
    s.add_argument("action", choices=["init", "status", "require", "approve", "revoke", "stage", "repair"])
    s.add_argument("--run", required=True)
    s.add_argument("--project"); s.add_argument("--mode"); s.add_argument("--topic"); s.add_argument("--config")
    s.add_argument("--gate"); s.add_argument("--by"); s.add_argument("--quote"); s.add_argument("--channel", default="chat")
    s.add_argument("--demo", action="store_true", help="mark approval as SIMULATED (demo only, never valid for publication)")
    s.add_argument("--reason"); s.add_argument("--stage"); s.add_argument("--status"); s.add_argument("--note")
    s.add_argument("--kind", default="audit"); s.add_argument("--max", type=int, default=3)
    s.set_defaults(fn=state.cli)

    s = sub.add_parser("serp", help="normalise SERP data or record that it is unavailable")
    s.add_argument("--keyword", required=True); s.add_argument("--country", required=True); s.add_argument("--language", required=True)
    s.add_argument("--dataforseo"); s.add_argument("--manual"); s.add_argument("--method-note"); s.add_argument("--reason")
    s.add_argument("--run-id", default="adhoc"); s.add_argument("--out")
    s.set_defaults(fn=serp.cli)

    s = sub.add_parser("inventory", help="sitemap.xml -> inventory.json")
    s.add_argument("--sitemap", required=True); s.add_argument("--fetch", action="store_true")
    s.add_argument("--html-dir", help="offline: saved HTML pages"); s.add_argument("--limit", type=int, default=500)
    s.add_argument("--filter"); s.add_argument("--run-id"); s.add_argument("--out")
    s.set_defaults(fn=inventory.cli)

    s = sub.add_parser("cannibalization", help="overlap analysis + recommended decision")
    s.add_argument("--inventory", required=True); s.add_argument("--keyword", required=True)
    s.add_argument("--secondary", nargs="*"); s.add_argument("--intent", default="informational",
                                                             choices=["informational", "commercial", "transactional", "navigational", "mixed"])
    s.add_argument("--gsc", help="CSV query,page,clicks,impressions,position"); s.add_argument("--run-id"); s.add_argument("--out")
    s.set_defaults(fn=cannibal.cli)

    s = sub.add_parser("validate-brief", help="validate brief.json (+ render markdown for approval)")
    s.add_argument("brief"); s.add_argument("--render")
    s.set_defaults(fn=brief.cli)

    for name in ("section-qc", "assemble"):
        s = sub.add_parser(name)
        s.add_argument("--run", required=True); s.add_argument("--section"); s.add_argument("--config")
        s.set_defaults(fn=sections.cli, cmd=name)

    s = sub.add_parser("lint-language", help="banned phrases, rhythm, stuffing")
    s.add_argument("--file", required=True); s.add_argument("--config"); s.add_argument("--lang", default="pl")
    s.add_argument("--keyword"); s.add_argument("--max-density", type=float, default=0.025); s.add_argument("--out")
    s.set_defaults(fn=language.cli)

    for name in ("extract-claims", "validate-ledger"):
        s = sub.add_parser(name)
        s.add_argument("--run", required=True); s.add_argument("--article"); s.add_argument("--config")
        s.add_argument("--check-links", action="store_true")
        s.set_defaults(fn=claims.cli, cmd=name)

    s = sub.add_parser("check-links"); s.add_argument("--file", required=True); s.add_argument("--out")
    s.set_defaults(fn=links.cli)

    s = sub.add_parser("prepare-audit-packet"); s.add_argument("--run", required=True)
    s.set_defaults(fn=audit.cli, cmd="prepare-audit-packet")
    s = sub.add_parser("score", help="Content Quality Score + repair cycles"); s.add_argument("--run", required=True); s.add_argument("--report")
    s.set_defaults(fn=audit.cli, cmd="score")
    s = sub.add_parser("cross-model-audit"); s.add_argument("--run", required=True)
    s.set_defaults(fn=crossmodel.cli)

    s = sub.add_parser("validate-visuals"); s.add_argument("--run", required=True)
    s.set_defaults(fn=visuals.cli)

    s = sub.add_parser("technical-check"); s.add_argument("--run", required=True); s.add_argument("--html"); s.add_argument("--config")
    s.set_defaults(fn=technical.cli)

    s = sub.add_parser("publication-gate"); s.add_argument("--run", required=True); s.add_argument("--demo", action="store_true")
    s.set_defaults(fn=gate.cli, cmd="publication-gate")
    s = sub.add_parser("export", help="hand-over to CMS (draft by default; requires APPROVED)")
    s.add_argument("--run", required=True); s.add_argument("--target", required=True,
                                                           choices=["markdown", "mdx", "nextjs", "wordpress", "prestashop"])
    s.add_argument("--out-dir", default="output"); s.add_argument("--status", default="draft", choices=["draft", "publish"])
    s.add_argument("--demo", action="store_true")
    s.set_defaults(fn=gate.cli, cmd="export")

    s = sub.add_parser("monitor-plan"); s.add_argument("--url", required=True); s.add_argument("--published", required=True)
    s.add_argument("--config", required=True); s.add_argument("--out")
    s.set_defaults(fn=monitor.cli, cmd="monitor-plan")
    s = sub.add_parser("monitor-evaluate"); s.add_argument("--baseline", required=True); s.add_argument("--current", required=True)
    s.add_argument("--context"); s.add_argument("--run-id"); s.add_argument("--out")
    s.set_defaults(fn=monitor.cli, cmd="monitor-evaluate")
    return p


def main(argv=None) -> int:
    args = build().parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
