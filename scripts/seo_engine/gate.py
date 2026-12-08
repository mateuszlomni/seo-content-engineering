"""Publication Validator gate + export (hand-over to CMS, draft by default).

`publication-gate` re-runs every machine check against the CURRENT files (it
never trusts earlier reports blindly) and returns one of:
  BLOCKED                    at least one blocker
  READY_FOR_HUMAN_APPROVAL   all checks pass, waiting for final_approval
  APPROVED                   all checks pass and final_approval matches article
`export` refuses anything but APPROVED.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

from .common import (EXIT_BLOCKED, EXIT_NEEDS_HUMAN, EXIT_OK, emit, load_json, load_yaml, meta_block, read_text, sha256_file,
                     write_json, now_iso)
from .state import gate_status, load_state


def evaluate(run_dir, demo: bool = False) -> Dict[str, Any]:
    run = Path(run_dir)
    st = load_state(run)
    cfg = load_yaml(st["config_path"])
    blockers: List[str] = []
    warnings: List[str] = []
    pending_production: List[str] = []
    art = run / "05-draft" / "article.md"
    if not art.exists():
        return {"status": "BLOCKED", "blockers": ["article.md missing"], "warnings": [], "pending_production": []}
    sha = sha256_file(art)

    def human_gate(name: str):
        g = gate_status(run, name, st)
        if not g["ok"]:
            return g["reason"]
        if g.get("simulated") and not demo:
            return f"{name} is a SIMULATED demo approval — not valid for real publication"
        return None

    b = human_gate("brief_approved")
    if b:
        blockers.append(f"brief: {b}")

    # fact-check (re-run, never trust the stored report)
    from .claims import validate_ledger
    lv = validate_ledger(run, cfg)
    blockers += [f"fact-check: {x}" for x in lv["blockers"]]
    warnings += [f"fact-check: {x}" for x in lv["warnings"][:10]]

    # audit
    sp = run / "07-audit" / "score.json"
    ar = run / "07-audit" / "audit-report.json"
    if not sp.exists() or not ar.exists():
        blockers.append("audit: no score.json / audit-report.json")
    else:
        score, report = load_json(sp), load_json(ar)
        if not score["ok"]:
            blockers.append(f"audit: score {score['total']} not accepted ({'; '.join(score['blockers'][:3])})")
        if report["article_sha256"] != sha:
            blockers.append("audit: article changed after the audit — re-audit the whole document")
        if report["critical_issues"]:
            blockers.append(f"audit: {len(report['critical_issues'])} critical issue(s) open")
        if not gate_status(run, "audit_passed", st)["ok"]:
            blockers.append("audit: audit_passed gate not granted")

    # language
    from .language import lint_text
    brief = load_json(run / "04-brief" / "brief.json")
    lt = lint_text(read_text(art), cfg["market"]["language"], cfg.get("voice", {}).get("forbidden_phrases", []),
                   brief["primary_keyword"], cfg.get("quality", {}).get("max_keyword_density", 0.025))
    if not lt["ok"]:
        blockers.append(f"language: {lt['blocking']} blocking finding(s) (banned phrases / keyword stuffing)")

    # technical (re-run)
    mp = run / "12-technical" / "meta.json"
    if not mp.exists():
        blockers.append("technical: 12-technical/meta.json missing")
    else:
        from .technical import check
        inv_p = run / "02-cannibalization" / "inventory.json"
        tr = check(load_json(mp), read_text(art), cfg, load_json(inv_p) if inv_p.exists() else None, None, brief)
        blockers += [f"technical: {c['check']} — {c['detail']}" for c in tr["checks"] if c["status"] == "FAIL"]
        warnings += [f"technical: {c['check']} — {c['detail']}" for c in tr["checks"] if c["status"] == "WARN"]
        pending_production += [f"{c['check']}: {c.get('how_to_verify', '')}" for c in tr["checks"]
                               if c["status"] == "PENDING_PRODUCTION"]

    # visuals
    vp = run / "11-visuals" / "visuals.json"
    if vp.exists():
        from .visuals import validate as vval
        vr = vval(load_json(vp), read_text(art), brief, gate_status(run, "audit_passed", st)["ok"])
        blockers += [f"visuals: {x}" for x in vr["blockers"]]

    # cannibalization decision
    cd = brief["cannibalization_decision"]["decision"]
    if cd == "DO_NOT_PUBLISH":
        blockers.append("cannibalization: decision is DO_NOT_PUBLISH")

    # risk / legal
    if cfg.get("content_risk", {}).get("require_expert_review") or cfg["content_risk"]["level"] == "ymyl":
        e = human_gate("expert_review")
        if e:
            blockers.append(f"expert review required: {e}")
    if cfg.get("legal", {}).get("requires_legal_review"):
        warnings.append("legal review required by project config — confirm before final approval")

    # unanswered blocking owner questions
    open_q = [q["question"] for q in brief["owner_questions"] if q["blocking"] and not q.get("answer")]
    if open_q:
        blockers.append(f"{len(open_q)} blocking owner question(s) unanswered")

    if blockers:
        status = "BLOCKED"
    else:
        fa = human_gate("final_approval")
        status = "APPROVED" if fa is None else "READY_FOR_HUMAN_APPROVAL"
        if fa and "changed after approval" in fa:
            warnings.append(fa)
    return {"status": status, "article_sha256": sha, "blockers": blockers, "warnings": warnings,
            "pending_production": pending_production, "demo_mode": demo, "checked_at": now_iso()}


def frontmatter(brief: Dict[str, Any], meta: Dict[str, Any], status: str) -> str:
    def q(s):
        return '"' + str(s).replace('"', '\\"') + '"'
    lines = ["---", f"title: {q(meta.get('title', brief['title']))}",
             f"description: {q(meta.get('meta_description', brief['meta_description']))}",
             f"slug: {q(brief['slug'])}", f"canonical: {q(meta.get('canonical', ''))}",
             f"draft: {'true' if status != 'publish' else 'false'}", "---", ""]
    return "\n".join(lines)


def export(run_dir, target: str, out_dir: str, status: str = "draft", demo: bool = False) -> Dict[str, Any]:
    run = Path(run_dir)
    st = load_state(run)
    cfg = load_yaml(st["config_path"])
    ev = evaluate(run, demo)
    if ev["status"] != "APPROVED":
        return {"ok": False, "reason": f"publication status is {ev['status']} — export refused", "blockers": ev["blockers"]}
    if status == "publish" and not cfg["publication"]["allow_auto_publish"]:
        return {"ok": False, "reason": "publication.allow_auto_publish is false — only draft export is allowed"}
    brief = load_json(run / "04-brief" / "brief.json")
    meta = load_json(run / "12-technical" / "meta.json")
    body = re.sub(r"^# .+\n", "", read_text(run / "05-draft" / "article.md"), count=1)
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    if target in ("markdown", "mdx", "nextjs"):
        ext = "md" if target == "markdown" else "mdx"
        p = Path(out_dir) / f"{brief['slug']}.{ext}"
        p.write_text(frontmatter(brief, meta, status) + body, encoding="utf-8")
        return {"ok": True, "written": str(p), "status": status}
    if target == "wordpress":
        from .integrations import wordpress
        return wordpress.create_post(cfg["integrations"]["cms"]["wordpress_url"], meta.get("title", brief["title"]),
                                     body, brief["slug"], brief["meta_description"], status="draft" if status != "publish" else "publish")
    if target == "prestashop":
        from .integrations import prestashop
        p = Path(out_dir) / f"{brief['slug']}.prestashop.xml"
        p.write_text(prestashop.cms_payload(meta.get("title", brief["title"]), body, brief["slug"],
                                            brief["meta_description"], active=(status == "publish")), encoding="utf-8")
        return {"ok": True, "written": str(p), "note": "payload only — push with PrestaShop Webservice per references/integrations.md"}
    return {"ok": False, "reason": f"unknown target {target}"}


def cli(args) -> int:
    if args.cmd == "publication-gate":
        res = evaluate(args.run, args.demo)
        res["meta"] = meta_block("publication-validator", Path(args.run).name, res["status"])
        write_json(Path(args.run) / "13-publication" / "publication-report.json", res)
        emit(res)
        return {"APPROVED": EXIT_OK, "READY_FOR_HUMAN_APPROVAL": EXIT_NEEDS_HUMAN}.get(res["status"], EXIT_BLOCKED)
    res = export(args.run, args.target, args.out_dir, args.status, args.demo)
    emit(res)
    return EXIT_OK if res.get("ok") else EXIT_BLOCKED
