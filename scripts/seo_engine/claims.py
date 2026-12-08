"""Claim extraction and claim-ledger validation (the fact-checking gate).

extract-claims : finds sentences that need verification and writes a ledger
                 skeleton (status UNVERIFIED) — the Fact-Checking Agent then
                 verifies each one against primary sources.
validate-ledger: enforces the rules. It does NOT decide truth; it checks that
                 every check-worthy statement has a verdict backed by evidence,
                 recomputes calculations, detects conflicting statistics, rejects
                 invalid sources and binds the verdict to the exact article text.
"""
from __future__ import annotations

import ast
import operator
import re
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urlparse

from .common import (CONFIGS, EXIT_BLOCKED, EXIT_OK, emit, load_json, load_yaml, meta_block, parse_date,
                     read_text, sha256_file, stems, today, validate_schema, write_json, containment)
from .language import paragraphs, sentences

NUM = r"\d+(?:[.,]\d+)?"
PATTERNS: List[Tuple[str, str]] = [
    ("statistic", rf"{NUM}\s?(%|proc\.|procent)"),
    ("statistic", rf"{NUM}\s?(zł|pln|eur|€|\$|usd|kwh|kw|mwh|km|kg|m2|m²|ms|s\b|godz|dni|lat|mln|mld|tys)"),
    ("date", r"\b(19|20)\d{2}\b"),
    ("date", r"\b\d{1,2}\s(stycznia|lutego|marca|kwietnia|maja|czerwca|lipca|sierpnia|września|października|listopada|grudnia)\b"),
    ("causal", r"\b(powoduje|powodują|prowadzi do|skutkuje|sprawia, że|wpływa na|zwiększa|zmniejsza|obniża|podnosi|dzięki temu|w efekcie|causes|leads to|results in|increases|reduces)\b"),
    ("comparison", r"\b(najlepsz\w*|najwięcej|najmniej|najszybsz\w*|najtańsz\w*|lepsz\w* niż|więcej niż|mniej niż|best|fastest|cheapest|more than|less than)\b"),
    ("general", r"\b(zawsze|nigdy|wszyscy|każdy|gwarantuje|gwarantowan\w*|always|never|guarantee\w*)\b"),
    ("third_party_statement", r"\b(Google|Bing|OpenAI|ChatGPT|Gemini|Perplexity|według|zgodnie z|wg|badani\w+|raport\w*|ustaw\w+|rozporządzeni\w+|dyrektyw\w+)\b"),
    ("advice", r"\b(należy|musisz|trzeba|powinieneś|powinnaś|nie wolno|zalecamy|should|must)\b"),
]
ADVICE_ONLY_WEAK = {"advice"}       # advice alone is flagged, but marked non-material by default


def _clean(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


def extract_candidates(md: str) -> List[Dict[str, Any]]:
    out = []
    section = "intro"
    pidx = 0
    for block in re.split(r"\n\s*\n", md):
        b = block.strip()
        if b.startswith("## "):
            section = b[3:].splitlines()[0].strip()
            pidx = 0
            rest = "\n".join(b.splitlines()[1:])
            if not rest.strip():
                continue
            b = rest
        if b.startswith("# "):
            continue
        pidx += 1
        for para in paragraphs(b) or ([b] if b.lstrip().startswith(("-", "*", "|", ">")) else []):
            for s in sentences(para) if not para.lstrip().startswith("|") else para.splitlines():
                s = _clean(re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", s).lstrip("-*> "))
                if len(s) < 15:
                    continue
                kinds = [k for k, pat in PATTERNS if re.search(pat, s, flags=re.I)]
                if not kinds:
                    continue
                kinds = list(dict.fromkeys(kinds))
                out.append({"text": s, "kinds": kinds, "location": {"section": section, "paragraph": pidx},
                            "material_hint": not set(kinds) <= ADVICE_ONLY_WEAK})
    return out


def extract(run_dir, article: Optional[str] = None) -> Dict[str, Any]:
    run = Path(run_dir)
    art = Path(article) if article else run / "05-draft" / "article.md"
    cands = extract_candidates(read_text(art))
    ledger_path = run / "06-factcheck" / "claim-ledger.candidates.json"
    claims = [{
        "id": f"C{i + 1:03d}", "text": c["text"], "location": c["location"], "kind": c["kinds"][0],
        "detected_kinds": c["kinds"], "material": c["material_hint"], "status": "UNVERIFIED", "sources": [],
        "verified_at": today().isoformat(), "justification": "PENDING — not yet verified by Fact-Checking Agent",
    } for i, c in enumerate(cands)]
    write_json(ledger_path, {"article_path": str(art), "article_sha256": sha256_file(art), "claims": claims})
    return {"candidates": len(claims), "written": str(ledger_path)}


# ------------------------------------------------------------------ calc

_OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
        ast.Pow: operator.pow, ast.USub: operator.neg, ast.UAdd: operator.pos, ast.Mod: operator.mod}


def safe_eval(expr: str) -> float:
    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _OPS:
            return _OPS[type(n.op)](ev(n.operand))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in ("round", "min", "max", "abs"):
            return {"round": round, "min": min, "max": max, "abs": abs}[n.func.id](*[ev(a) for a in n.args])
        raise ValueError(f"disallowed expression element: {ast.dump(n)[:60]}")
    return ev(ast.parse(expr.replace(",", ".") if re.fullmatch(r"[\d\s.,+\-*/()]+", expr) else expr, mode="eval"))


# ------------------------------------------------------------------ validation

def _domain(url: str) -> str:
    host = urlparse(url).hostname or ""
    return host[4:] if host.startswith("www.") else host


def _domain_in(host: str, domains: List[str]) -> bool:
    return any(host == d or host.endswith("." + d) for d in domains)


def validate_ledger(run_dir, config: Dict[str, Any], article: Optional[str] = None,
                    check_links: bool = False) -> Dict[str, Any]:
    run = Path(run_dir)
    lp = run / "06-factcheck" / "claim-ledger.json"
    art = Path(article) if article else run / "05-draft" / "article.md"
    blockers: List[str] = []
    warnings: List[str] = []
    if not lp.exists():
        return {"ok": False, "blockers": ["claim-ledger.json missing"], "warnings": []}
    ledger = load_json(lp)
    errs = validate_schema(ledger, "claim-ledger.schema.json")
    if errs:
        return {"ok": False, "blockers": [f"schema: {e}" for e in errs[:20]], "warnings": []}

    policy = load_yaml(CONFIGS / "source-policy.yaml")
    risk = config.get("content_risk", {}).get("level", ledger["risk_level"])
    rules = policy["risk_levels"][risk]
    max_age = config.get("content_risk", {}).get("max_source_age_months", rules["max_source_age_months"])
    blocked_domains = policy["blocked_domains"] + config.get("sources", {}).get("disallowed_domains", [])
    secondary_only = policy["secondary_only_domains"]
    require_primary = config.get("content_risk", {}).get("require_primary_sources", False)

    # 1. binding to the current text + full re-verification after edits
    current_sha = sha256_file(art)
    if ledger["article_sha256"] != current_sha:
        blockers.append("article changed after fact-check (sha256 mismatch) — full re-verification required")
    last = ledger["verification_rounds"][-1]
    if last["scope"] != "full" or last["article_sha256"] != current_sha:
        blockers.append("last verification round is not a FULL check of the current article text")

    md = read_text(art)
    art_stems = stems(md)
    art_sents = [stems(s) for p in paragraphs(md) for s in sentences(p)]

    stats = {"VERIFIED": 0, "PARTIALLY VERIFIED": 0, "UNVERIFIED": 0, "OUTDATED": 0, "CONTRADICTED": 0}
    metrics = defaultdict(list)
    for c in ledger["claims"]:
        cid = c["id"]
        if c.get("removed"):
            continue
        stats[c["status"]] += 1
        st = c["status"]
        if c["material"] and st not in rules["material_requires"]:
            if not (st == "PARTIALLY VERIFIED" and c.get("text_adjusted")):
                blockers.append(f"{cid}: material claim is {st} (risk level '{risk}' requires {rules['material_requires']})")
        if st in ("CONTRADICTED", "OUTDATED") and not c["material"]:
            warnings.append(f"{cid}: non-material claim is {st} — fix or remove the sentence")

        # sources
        valid_sources = []
        for s in c["sources"]:
            host = _domain(s["url"])
            bad = None
            if s["source_type"] in policy["disallowed_source_types"]:
                bad = f"source type '{s['source_type']}' is never valid evidence"
            elif _domain_in(host, blocked_domains):
                bad = f"blocked domain {host}"
            elif s["source_type"] == "internal" and not s.get("owner_confirmation"):
                bad = "internal data without owner_confirmation"
            elif not s["evidence_quote"].strip():
                bad = "no evidence_quote"
            if bad:
                (blockers if c["material"] and st == "VERIFIED" else warnings).append(f"{cid}: invalid source {s['url']} — {bad}")
                continue
            if s.get("published"):
                try:
                    age = (today() - parse_date(s["published"])).days / 30.4
                    if age > max_age:
                        warnings.append(f"{cid}: source {host} is {age:.0f} months old (> {max_age}); confirm still current")
                except ValueError:
                    warnings.append(f"{cid}: unparseable published date '{s['published']}'")
            valid_sources.append(s)
        if st == "VERIFIED":
            full = [s for s in valid_sources if s["supports"] == "full"]
            need = rules["min_sources_material"] if c["material"] else 1
            if len(full) < need:
                (blockers if c["material"] else warnings).append(
                    f"{cid}: VERIFIED needs ≥{need} valid source(s) with supports=full, has {len(full)}")
            if c["material"] and full and all(_domain_in(_domain(s["url"]), secondary_only) for s in full):
                blockers.append(f"{cid}: only secondary-only domains ({', '.join(_domain(s['url']) for s in full)})")
            if c["material"] and require_primary and full and not any(s["source_type"] in ("primary", "internal", "expert") for s in full):
                blockers.append(f"{cid}: project requires a primary source for material claims")
            if any(s["supports"] == "contradicts" for s in c["sources"]):
                blockers.append(f"{cid}: marked VERIFIED but a source contradicts it")

        # calculations — recompute from scratch
        if c.get("calculation"):
            calc = c["calculation"]
            try:
                got = safe_eval(calc["expression"])
                tol = calc.get("tolerance", 0.005 * max(abs(calc["expected"]), 1))
                if abs(got - calc["expected"]) > tol:
                    blockers.append(f"{cid}: calculation '{calc['expression']}' = {got:.4g}, ledger/article says {calc['expected']}")
            except Exception as e:  # noqa: BLE001
                blockers.append(f"{cid}: cannot evaluate calculation: {e}")
        if c.get("metric"):
            m = c["metric"]
            metrics[(m["key"], m.get("scope", ""), m.get("unit", ""))].append((cid, m["value"]))

        # claim still in the text?
        cs = stems(c["text"])
        best = max((containment(cs, s) for s in art_sents), default=0.0)
        if best < 0.6 and containment(cs, art_stems) < 0.8:
            warnings.append(f"{cid}: claim text not found in current article (reworded or removed? mark removed=true)")

    # 2. conflicting statistics across the article
    for (key, scope, unit), vals in metrics.items():
        distinct = {round(v, 6) for _, v in vals}
        if len(distinct) > 1:
            blockers.append(f"CONTRADICTION: metric '{key}'{' [' + scope + ']' if scope else ''} has values "
                            + ", ".join(f"{cid}={v}{unit}" for cid, v in vals))

    # 3. coverage: every check-worthy sentence must be in the ledger
    ledger_stems = [stems(c["text"]) for c in ledger["claims"] if not c.get("removed")]
    uncovered = []
    for cand in extract_candidates(md):
        if not cand["material_hint"]:
            continue
        cs = stems(cand["text"])
        if not any(containment(cs, ls) >= 0.6 or containment(ls, cs) >= 0.8 for ls in ledger_stems):
            uncovered.append(cand["text"][:140])
    if uncovered:
        blockers.append(f"{len(uncovered)} check-worthy sentence(s) not in ledger")

    for x in ledger["cross_section_contradictions"]:
        if not x["resolved"]:
            blockers.append(f"unresolved contradiction: {x['description']}")
    for x in ledger["faq_consistency"]:
        if not x["consistent"]:
            blockers.append(f"FAQ inconsistent with body: {x['question']}")
    for x in ledger["harmful_advice"]:
        if not x["resolved"]:
            blockers.append(f"potentially harmful advice: {x['text'][:100]}")

    link_report = None
    if check_links:
        from .links import check_urls
        urls = sorted({s["url"] for c in ledger["claims"] for s in c["sources"]})
        link_report = check_urls(urls)
        for u, r in link_report.items():
            if not r["ok"]:
                blockers.append(f"source link broken: {u} ({r['status']})")

    return {"ok": not blockers, "risk_level": risk, "status_counts": stats, "blockers": blockers,
            "warnings": warnings, "uncovered_sentences": uncovered[:30], "links": link_report}


def cli(args) -> int:
    if args.cmd == "extract-claims":
        emit(extract(args.run, args.article))
        return EXIT_OK
    from .state import load_state
    cfg_path = args.config or load_state(args.run)["config_path"]
    res = validate_ledger(args.run, load_yaml(cfg_path), args.article, args.check_links)
    res["meta"] = meta_block("validate-ledger", Path(args.run).name, "OK" if res["ok"] else "BLOCKED")
    emit(res, str(Path(args.run) / "06-factcheck" / "ledger-validation.json"))
    return EXIT_OK if res["ok"] else EXIT_BLOCKED
