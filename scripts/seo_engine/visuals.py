"""Visual assets validation: required metadata for every visual and numeric
consistency between visuals and the final article text."""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List

from .common import EXIT_BLOCKED, EXIT_OK, emit, load_json, read_text, validate_schema, write_json, meta_block
from .brief import iter_sections

NUM_RE = re.compile(r"\d+(?:[.,]\d+)?")


def _nums(text: str) -> set:
    return {n.replace(",", ".").rstrip("0").rstrip(".") if "." in n.replace(",", ".") else n
            for n in NUM_RE.findall(text or "")}


def validate(visuals: Dict[str, Any], article_md: str, brief: Dict[str, Any], audit_passed: bool) -> Dict[str, Any]:
    blockers: List[str] = []
    warnings: List[str] = []
    errs = validate_schema(visuals, "visuals.schema.json")
    if errs:
        return {"ok": False, "blockers": errs, "warnings": []}
    if not audit_passed and visuals["items"]:
        blockers.append("visuals produced before the content audit passed — regenerate after audit (stage order)")
    section_ids = {s["id"] for s in iter_sections(brief["outline"])} | {"intro"}
    art_nums = _nums(article_md)
    seen_files = set()
    for v in visuals["items"]:
        vid = v["id"]
        if v["placement"]["section_id"] not in section_ids:
            blockers.append(f"{vid}: placement section '{v['placement']['section_id']}' not in brief")
        if v["filename"] in seen_files:
            blockers.append(f"{vid}: duplicate filename {v['filename']}")
        seen_files.add(v["filename"])
        if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*\.(png|jpg|jpeg|webp|avif|svg|gif)", v["filename"]):
            warnings.append(f"{vid}: filename should be descriptive kebab-case with extension")
        if len(v["alt"]) > 150:
            warnings.append(f"{vid}: alt text {len(v['alt'])} chars — make it concise")
        if v["data_source"]["type"] == "invented":
            blockers.append(f"{vid}: data source 'invented' is not allowed")
        # numeric consistency with the final text
        vis_nums = _nums(" ".join([v["caption"], v["alt"]] + [str(x) for row in v.get("data", {}).get("rows", []) for x in row]))
        vis_nums = {n for n in vis_nums if not re.fullmatch(r"(19|20)\d{2}", n) or n in art_nums}
        missing = sorted(n for n in vis_nums if n not in art_nums)
        if missing:
            blockers.append(f"{vid}: values {missing[:8]} appear in the visual but not in the article text")
    return {"ok": not blockers, "blockers": blockers, "warnings": warnings, "count": len(visuals["items"])}


def cli(args) -> int:
    run = Path(args.run)
    from .state import gate_status
    res = validate(load_json(run / "11-visuals" / "visuals.json"), read_text(run / "05-draft" / "article.md"),
                   load_json(run / "04-brief" / "brief.json"), gate_status(run, "audit_passed")["ok"])
    res["meta"] = meta_block("visual-content-agent", run.name, "OK" if res["ok"] else "BLOCKED")
    write_json(run / "11-visuals" / "visuals-validation.json", res)
    emit(res)
    return EXIT_OK if res["ok"] else EXIT_BLOCKED
