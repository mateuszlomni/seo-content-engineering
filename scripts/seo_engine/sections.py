"""Modular writing support: per-section quality control and article assembly.

Layout (inside a run):
  05-draft/sections/00-intro.md + 00-intro.meta.json
  05-draft/sections/NN-<h2-id>.md + .meta.json      (H3 children live in their H2 file)
  05-draft/section-qc.jsonl                          (append-only QC log)
  05-draft/article.md                                (assembled)
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional

from .brief import iter_sections
from .common import (EXIT_BLOCKED, EXIT_OK, GateError, append_jsonl, emit, load_json, load_yaml, now_iso,
                     read_text, sha256_file, stems, tokens, validate_schema, containment)
from .language import lint_text, paragraphs
from .state import gate_status, load_state

INTRO_ID = "intro"


def _section_files(run: Path) -> Dict[str, Path]:
    d = run / "05-draft" / "sections"
    out = {}
    for p in sorted(d.glob("*.md")):
        m = re.match(r"^\d{2}-(.+)\.md$", p.name)
        if m:
            out[m.group(1)] = p
    return out


def _shingles(text: str, n: int = 5) -> set:
    w = stems(text, drop_stopwords=False)
    return {" ".join(w[i:i + n]) for i in range(max(len(w) - n + 1, 0))}


def qc_section(run_dir, section_id: str, config_path: Optional[str] = None) -> Dict[str, Any]:
    run = Path(run_dir)
    gs = gate_status(run, "brief_approved")
    if not gs["ok"]:
        raise GateError(f"brief not approved: {gs['reason']}")
    brief = load_json(run / "04-brief" / "brief.json")
    st = load_state(run)
    cfg = load_yaml(config_path or st["config_path"])
    files = _section_files(run)
    if section_id not in files:
        raise GateError(f"section file for '{section_id}' not found in 05-draft/sections/")
    md_path = files[section_id]
    meta_path = md_path.with_suffix(".meta.json")
    md = read_text(md_path)
    issues: List[Dict[str, Any]] = []

    def issue(sev, kind, detail):
        issues.append({"severity": sev, "type": kind, "detail": detail})

    # 1. metadata contract
    if not meta_path.exists():
        issue("block", "missing_meta", f"{meta_path.name} missing")
        meta = {}
    else:
        meta = load_json(meta_path)
        for e in validate_schema(meta, "section-meta.schema.json"):
            issue("block", "meta_schema", e)
        if meta.get("section_id") != section_id:
            issue("block", "meta_mismatch", f"meta.section_id={meta.get('section_id')}")
        if not meta.get("source_ids") and not meta.get("sources_not_required_reason"):
            issue("block", "no_sources", "no source_ids and no sources_not_required_reason")
        brief_src = {s["id"] for s in brief["sources"]}
        unknown = [s for s in meta.get("source_ids", []) if s not in brief_src]
        if unknown:
            issue("block", "unknown_source", f"source ids not in approved brief: {unknown}")
        if meta.get("consistency_check", {}).get("conflicts"):
            issue("block", "consistency_conflict", "; ".join(meta["consistency_check"]["conflicts"]))

    # 2. structure vs brief
    sections = {s["id"]: s for s in iter_sections(brief["outline"])}
    if section_id != INTRO_ID:
        if section_id not in sections:
            issue("block", "not_in_brief", f"section '{section_id}' is not in the approved brief")
        else:
            sec = sections[section_id]
            first = next((l for l in md.splitlines() if l.strip()), "")
            if first.strip() != f"## {sec['heading']}":
                issue("block", "heading_mismatch", f"first line must be '## {sec['heading']}', got '{first[:80]}'")
            for ch in sec.get("children", []) or []:
                if f"### {ch['heading']}" not in md:
                    issue("block", "missing_h3", f"H3 '{ch['heading']}' from brief missing")
            extra_h2 = [l for l in md.splitlines()[1:] if l.startswith("## ")]
            if extra_h2:
                issue("block", "extra_h2", f"unexpected H2 inside section: {extra_h2}")
    else:
        paras = paragraphs(md)
        if not paras:
            issue("block", "empty_intro", "intro has no prose paragraph")
        else:
            p1 = paras[0]
            if len(tokens(p1)) > 80:
                issue("warn", "intro_not_direct", f"first paragraph has {len(tokens(p1))} words; answer the query first, briefly")
            if containment(stems(brief["primary_keyword"]), stems(p1)) < 0.5:
                issue("warn", "intro_off_query", "first paragraph does not mention the main query's terms")
        if re.search(r"^#{1,2} ", md, flags=re.M):
            issue("block", "intro_heading", "intro must not contain H1/H2 (H1 is added on assembly)")

    # 3. language
    lint = lint_text(md, cfg["market"]["language"], cfg.get("voice", {}).get("forbidden_phrases", []),
                     brief["primary_keyword"], cfg.get("quality", {}).get("max_keyword_density", 0.025))
    for f in lint["findings"]:
        issue(f.get("severity", "warn"), f["type"], f.get("detail") or f.get("match"))

    # 4. repetition vs previous sections (information should not be repeated to add length)
    own = _shingles(md)
    order = [INTRO_ID] + [s["id"] for s in brief["outline"]]
    prev_ids = order[: order.index(section_id)] if section_id in order else []
    for pid in prev_ids:
        if pid in files and own:
            other = _shingles(read_text(files[pid]))
            overlap = len(own & other) / len(own)
            if overlap > 0.12:
                issue("warn", "repetition", f"{overlap:.0%} of 5-word sequences repeat section '{pid}'")

    blocking = [i for i in issues if i["severity"] == "block"]
    record = {"at": now_iso(), "section_id": section_id, "file": md_path.name, "sha256": sha256_file(md_path),
              "words": lint["words"], "issues": issues, "passed": not blocking}
    append_jsonl(run / "05-draft" / "section-qc.jsonl", record)
    return record


def latest_qc(run: Path) -> Dict[str, Dict[str, Any]]:
    log = run / "05-draft" / "section-qc.jsonl"
    out: Dict[str, Dict[str, Any]] = {}
    if log.exists():
        import json
        for line in log.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                out[r["section_id"]] = r
    return out


def assemble(run_dir) -> Dict[str, Any]:
    run = Path(run_dir)
    brief = load_json(run / "04-brief" / "brief.json")
    files = _section_files(run)
    qc = latest_qc(run)
    order = [INTRO_ID] + [s["id"] for s in brief["outline"]]
    problems = []
    for sid in order:
        if sid not in files:
            problems.append(f"missing section '{sid}'")
        elif sid not in qc:
            problems.append(f"section '{sid}' has no QC record")
        elif qc[sid]["sha256"] != sha256_file(files[sid]):
            problems.append(f"section '{sid}' changed after its last QC — rerun section-qc")
        elif not qc[sid]["passed"]:
            problems.append(f"section '{sid}' failed QC")
    if problems:
        raise GateError("; ".join(problems))
    parts = [f"# {brief['h1']}\n"] + [read_text(files[sid]).strip() + "\n" for sid in order]
    out = run / "05-draft" / "article.md"
    out.write_text("\n".join(parts), encoding="utf-8")
    return {"article": str(out), "sha256": sha256_file(out), "sections": order}


def cli(args) -> int:
    try:
        if args.cmd == "section-qc":
            rec = qc_section(args.run, args.section, args.config)
            emit(rec)
            return EXIT_OK if rec["passed"] else EXIT_BLOCKED
        res = assemble(args.run)
        emit(res)
        return EXIT_OK
    except GateError as e:
        emit({"ok": False, "blocked": str(e)})
        return EXIT_BLOCKED
