"""Optional cross-model audit through the Anthropic Messages API (official SDK).

Runs the audit packet (07-audit/packet/) through a separately configured model
with a fresh context and writes 07-audit/audit-report.crossmodel.json in the
same schema as the primary audit. It is a SECOND opinion — `seo.py score`
always scores the primary audit-report.json; the orchestrator compares both
and any disagreement on a critical issue goes to a human.

Setup:  pip install anthropic   and   `ant auth login` (or set ANTHROPIC_API_KEY)
Model:  CROSSMODEL_MODEL env (default claude-opus-5-5). Pick a model different
        from the one that wrote the article when possible.
If the SDK or credentials are missing, the command reports
cross_model.available=false — it never pretends a second model ran.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path
from typing import Any, Dict

from .common import EXIT_OK, emit, load_json, read_text, validate_schema, write_json

PROMPT = """You are a demanding Senior SEO Specialist and subject-matter editor performing an
INDEPENDENT pre-publication audit. Actively look for reasons NOT to publish.
You get: the article, the approved brief, project rules and source material. You do
NOT get the author's self-assessment. Score each dimension with justification and
concrete evidence (quote or locate the passage). Do not inflate scores.

Dimensions and max points: search_intent 15, credibility 20, information_gain 15,
completeness 10, eeat 10, readability 10, semantic_seo 5, internal_linking 5,
technical_seo 5, aeo_geo 5. critical_issues types: factual, legal, technical, safety,
cannibalization. verdict is PASS only if total >= 90 and no critical issue.

Return ONLY one JSON object with keys: scores (each {score, justification, evidence[]}),
critical_issues[], reasons_not_to_publish[], required_fixes[] ({priority, description,
location}), hallucination_suspects[], google_guidelines_notes[], verdict.
"""


def run(run_dir) -> Dict[str, Any]:
    run = Path(run_dir)
    pk = run / "07-audit" / "packet"
    manifest = load_json(run / "07-audit" / "packet-manifest.json")
    try:
        import anthropic  # type: ignore
    except ImportError:
        return {"available": False, "reason": "anthropic SDK not installed (pip install anthropic)"}
    model = os.environ.get("CROSSMODEL_MODEL", "claude-opus-5-5")
    parts = [f"=== {p.relative_to(pk).as_posix()} ===\n{read_text(p)}" for p in sorted(pk.rglob("*")) if p.is_file()]
    try:
        client = anthropic.Anthropic()
        resp = client.beta.messages.create(
            model=model,
            max_tokens=16000,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            output_config={"effort": "high"},
            system=PROMPT,
            messages=[{"role": "user", "content": "\n\n".join(parts)}],
        )
    except anthropic.AuthenticationError as e:
        return {"available": False, "reason": f"no valid Anthropic credentials: {e}"}
    except anthropic.APIStatusError as e:
        return {"available": False, "reason": f"API error {e.status_code}: {e.message}"}
    except anthropic.APIConnectionError as e:
        return {"available": False, "reason": f"connection error: {e}"}
    if resp.stop_reason == "refusal":
        return {"available": False, "reason": "model declined the request (refusal)"}
    text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
    m = re.search(r"\{.*\}", text, flags=re.S)
    if not m:
        return {"available": False, "reason": "model did not return JSON"}
    body = json.loads(m.group(0))
    report = {
        "meta": {"agent": "cross-model-auditor", "run_id": run.name, "status": "OK"},
        "auditor": {"method": "external-model", "model": resp.model, "received_self_assessment": False,
                    "packet_sha256": manifest["packet_sha256"]},
        "article_sha256": manifest["article_sha256"],
        "cross_model": {"available": True, "model": resp.model},
        **body,
    }
    errs = validate_schema(report, "audit-report.schema.json")
    write_json(run / "07-audit" / "audit-report.crossmodel.json", report)
    return {"available": True, "model": resp.model, "verdict": report.get("verdict"), "schema_errors": errs}


def cli(args) -> int:
    emit(run(args.run))
    return EXIT_OK
