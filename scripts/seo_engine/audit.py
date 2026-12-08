"""Independent audit support.

prepare-audit-packet : builds 07-audit/packet/ with ONLY what the auditor may
                       see (article, approved brief, source material, project
                       rules). Author self-assessment (section QC, section meta,
                       editor/AEO notes, ledger verdicts) is excluded by design.
score                : recomputes the Content Quality Score from the auditor's
                       per-dimension scores, applies machine-signal caps, checks
                       evidence, independence and critical issues, and manages
                       the repair-cycle counter (max 3, then human).
"""
from __future__ import annotations

import shutil
from pathlib import Path
from typing import Any, Dict, List

from .common import (CONFIGS, EXIT_BLOCKED, EXIT_NEEDS_HUMAN, EXIT_OK, emit, load_json, load_yaml, meta_block,
                     now_iso, sha256_file, sha256_text, validate_schema, write_json)
from .state import bump_repair, grant_machine_gate, load_state, revoke

EXCLUDED = ["05-draft/section-qc.jsonl", "05-draft/sections/*.meta.json", "08-edit/*", "10-aeo/*",
            "06-factcheck/claim-ledger.json (verdicts)", "07-audit/score*.json (previous scores)"]


def prepare_packet(run_dir) -> Dict[str, Any]:
    run = Path(run_dir)
    st = load_state(run)
    pk = run / "07-audit" / "packet"
    if pk.exists():
        shutil.rmtree(pk)
    (pk / "sources").mkdir(parents=True)
    shutil.copy(run / "05-draft" / "article.md", pk / "article.md")
    shutil.copy(run / "04-brief" / "brief.json", pk / "brief.json")
    cfg = load_yaml(st["config_path"])
    rules = {k: cfg.get(k) for k in ("brand", "market", "audience", "voice", "legal", "content_risk", "publication")}
    write_json(pk / "project-rules.json", rules)
    # source material: research outputs + list of source URLs (no verdicts)
    for name in ("serp.json", "competitors.json", "keywords.json", "intent.json"):
        p = run / "01-research" / name
        if p.exists():
            shutil.copy(p, pk / "sources" / name)
    inv = run / "02-cannibalization" / "inventory.json"
    if inv.exists():
        pages = [{"url": p["url"], "title": p.get("title"), "h1": p.get("h1")} for p in load_json(inv)["pages"]]
        write_json(pk / "sources" / "site-inventory.json", pages)
    urls = sorted({s["url"] for s in load_json(run / "04-brief" / "brief.json")["sources"]})
    ledger = run / "06-factcheck" / "claim-ledger.json"
    if ledger.exists():
        urls = sorted(set(urls) | {s["url"] for c in load_json(ledger)["claims"] for s in c["sources"]})
    write_json(pk / "sources" / "source-urls.json", urls)
    files = sorted(p.relative_to(pk).as_posix() for p in pk.rglob("*") if p.is_file())
    digest = sha256_text("".join(sha256_file(pk / f) for f in files))
    manifest = {"created_at": now_iso(), "files": files, "excluded_by_design": EXCLUDED,
                "article_sha256": sha256_file(pk / "article.md"), "packet_sha256": digest}
    write_json(run / "07-audit" / "packet-manifest.json", manifest)
    return manifest


def _machine_signals(run: Path, cfg: Dict[str, Any]) -> Dict[str, Any]:
    sig: Dict[str, Any] = {}
    lv = run / "06-factcheck" / "ledger-validation.json"
    sig["ledger_ok"] = load_json(lv)["ok"] if lv.exists() else None
    lr = run / "08-edit" / "language-report.json"
    sig["banned_phrases"] = (load_json(lr)["blocking"] > 0) if lr.exists() else None
    tr = run / "12-technical" / "technical-report.json"
    sig["technical_fail"] = (load_json(tr)["summary"]["FAIL"] > 0) if tr.exists() else None
    il = run / "09-linking" / "internal-links.json"
    if il.exists():
        n = len([l for l in load_json(il).get("links", []) if l.get("status") == "inserted"])
        sig["below_min_links"] = n < cfg.get("publication", {}).get("min_internal_links", 0)
    else:
        sig["below_min_links"] = None
    brief = load_json(run / "04-brief" / "brief.json")
    sig["no_ig_elements"] = not any(i["status"] == "available" for i in brief["information_gain"])
    return sig


def score(run_dir, report_path=None) -> Dict[str, Any]:
    run = Path(run_dir)
    st = load_state(run)
    cfg = load_yaml(st["config_path"])
    sc = load_yaml(CONFIGS / "scoring.yaml")
    rp = Path(report_path) if report_path else run / "07-audit" / "audit-report.json"
    report = load_json(rp)
    blockers: List[str] = []
    warnings: List[str] = []
    errs = validate_schema(report, "audit-report.schema.json")
    if errs:
        return {"ok": False, "blockers": [f"schema: {e}" for e in errs[:15]], "total": None}

    if sum(d["max"] for d in sc["dimensions"].values()) != 100:
        blockers.append("scoring.yaml weights do not sum to 100")

    # independence
    aud = report["auditor"]
    if aud["received_self_assessment"]:
        blockers.append("auditor received the author's self-assessment — audit is not independent, repeat it")
    if aud["method"] == "same-context":
        ack = st["gates"].get("limited_audit_ack")
        if not ack:
            blockers.append("audit ran in the SAME context (no separate agent available) — independence NOT achieved; "
                            "a human must acknowledge this limitation (gate limited_audit_ack) or run a real independent audit")
    man = run / "07-audit" / "packet-manifest.json"
    if man.exists() and load_json(man)["packet_sha256"] != aud["packet_sha256"]:
        warnings.append("packet_sha256 in report differs from current packet manifest")
    if report["article_sha256"] != sha256_file(run / "05-draft" / "article.md"):
        blockers.append("audit refers to a different article version — re-audit the whole current document")

    # scores with caps
    sig = _machine_signals(run, cfg)
    caps = sc["caps"]
    cap_map = {
        "credibility": (sig["ledger_ok"] is False, caps["credibility_if_ledger_blocked"], "ledger validation blocked"),
        "readability": (sig["banned_phrases"] is True, caps["readability_if_banned_phrases"], "banned phrases present"),
        "technical_seo": (sig["technical_fail"] is True, caps["technical_seo_if_technical_fail"], "technical FAIL present"),
        "internal_linking": (sig["below_min_links"] is True, caps["internal_linking_if_below_min_links"], "below min internal links"),
        "information_gain": (sig["no_ig_elements"], caps["information_gain_if_no_ig_elements"], "no available IG element in brief"),
    }
    details = {}
    total = 0.0
    for dim, spec in sc["dimensions"].items():
        d = report["scores"][dim]
        s = float(d["score"])
        if s > spec["max"]:
            blockers.append(f"{dim}: score {s} exceeds max {spec['max']}")
            s = spec["max"]
        applied = None
        if dim in cap_map and cap_map[dim][0] and s > cap_map[dim][1]:
            applied = f"capped {s}->{cap_map[dim][1]} ({cap_map[dim][2]})"
            s = cap_map[dim][1]
        if len(" ".join(d["evidence"])) < 30:
            warnings.append(f"{dim}: evidence is very thin")
        details[dim] = {"score": s, "max": spec["max"], "cap": applied}
        total += s
    if sig["ledger_ok"] is None:
        warnings.append("no ledger-validation.json — credibility not cross-checked against fact-check")
    if all(details[d]["score"] == sc["dimensions"][d]["max"] for d in details):
        warnings.append("perfect score in every dimension — treat with suspicion; verify evidence")

    reported_pass = report["verdict"] == "PASS"
    critical = [c for c in report["critical_issues"] if c["type"] in sc["critical_issue_types"]]
    if critical:
        blockers.append(f"{len(critical)} critical issue(s): " + "; ".join(c["description"][:80] for c in critical))
    threshold = max(sc["threshold"], cfg.get("quality", {}).get("min_score", 90))
    if total < threshold:
        blockers.append(f"Content Quality Score {total:.1f} < {threshold}")
    if reported_pass and blockers:
        warnings.append("auditor verdict PASS overridden by rules")

    passed = not blockers
    result = {"at": now_iso(), "total": round(total, 1), "threshold": threshold, "dimensions": details,
              "machine_signals": sig, "blockers": blockers, "warnings": warnings, "ok": passed,
              "note": "Internal editorial metric — not a Google score."}
    if passed:
        grant_machine_gate(run, "audit_passed", f"score {total:.1f}/{threshold}, article {report['article_sha256'][:12]}")
    else:
        if st["gates"].get("audit_passed"):
            revoke(run, "audit_passed", "new audit failed")
        rc = bump_repair(run, "audit", cfg.get("quality", {}).get("max_repair_cycles", sc["max_repair_cycles"]),
                         key=report.get("article_sha256", ""))
        owner_fixes = [f["description"] for f in report.get("required_fixes", []) if f.get("needs_owner_input")]
        if owner_fixes:
            # automatic repair cannot supply real authors, client data or experience — looping would
            # either fail again or push the writer to fabricate. Hand over to a human now.
            rc["escalate_to_human"] = True
            rc["reason"] = "required fixes need owner input (cannot be produced without fabrication)"
            rc["owner_input_needed"] = owner_fixes
        result["repair_cycle"] = rc
    result["meta"] = meta_block("score", st["run_id"], "OK" if passed else
                                ("NEEDS_HUMAN" if result.get("repair_cycle", {}).get("escalate_to_human") else "BLOCKED"))
    write_json(run / "07-audit" / "score.json", result)
    return result


def cli(args) -> int:
    if args.cmd == "prepare-audit-packet":
        emit(prepare_packet(args.run))
        return EXIT_OK
    res = score(args.run, args.report)
    emit(res)
    if res["ok"]:
        return EXIT_OK
    return EXIT_NEEDS_HUMAN if res.get("repair_cycle", {}).get("escalate_to_human") else EXIT_BLOCKED
