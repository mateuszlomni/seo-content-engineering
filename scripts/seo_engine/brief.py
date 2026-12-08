"""Brief validation (schema + editorial rules) and Markdown rendering for the
human approval step."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Iterator, List

from .common import EXIT_BLOCKED, EXIT_OK, emit, load_json, validate_schema


def iter_sections(outline: List[Dict[str, Any]]) -> Iterator[Dict[str, Any]]:
    for s in outline:
        yield s
        for c in s.get("children", []) or []:
            yield from iter_sections([c])


def validate_brief(brief: Dict[str, Any]) -> Dict[str, List[str]]:
    errors = validate_schema(brief, "brief.schema.json")
    warnings: List[str] = []
    if errors:
        return {"errors": errors, "warnings": warnings}

    source_ids = {s["id"] for s in brief["sources"]}
    seen = set()
    for sec in iter_sections(brief["outline"]):
        if sec["id"] in seen:
            errors.append(f"duplicate section id '{sec['id']}'")
        seen.add(sec["id"])
        for c in sec.get("claims", []):
            missing = [sid for sid in c["source_ids"] if sid not in source_ids]
            if missing:
                errors.append(f"section {sec['id']} claim {c['id']}: unknown source ids {missing}")
            if not c["source_ids"] and not c.get("needs_owner_input"):
                errors.append(f"section {sec['id']} claim {c['id']}: no source and not marked needs_owner_input")
        for ch in sec.get("children", []) or []:
            if ch["level"] != 3:
                errors.append(f"section {ch['id']}: children must be H3")
    if any(s["level"] != 2 for s in brief["outline"]):
        errors.append("top-level outline items must be H2")

    for l in brief["internal_links"]:
        if l["section_id"] not in seen:
            errors.append(f"internal link to {l['target_url']} points at unknown section {l['section_id']}")
    for v in brief["visuals_proposed"]:
        if v["section_id"] not in seen:
            errors.append(f"visual {v['id']} points at unknown section {v['section_id']}")

    for kw in brief["supporting_keywords"]:
        if kw.get("volume") is not None and kw["volume_status"] == "unavailable":
            errors.append(f"keyword '{kw['keyword']}' has a volume but volume_status=unavailable (fabricated number?)")
        if kw["volume_status"] == "measured" and kw.get("volume") is None:
            errors.append(f"keyword '{kw['keyword']}' volume_status=measured without a volume")
        if kw["volume_status"] != "unavailable" and kw["source"].lower() in ("", "llm", "model", "estimate", "guess"):
            errors.append(f"keyword '{kw['keyword']}': volume source '{kw['source']}' is not a data tool")

    t = brief["title"]
    if len(t) > 65:
        warnings.append(f"title is {len(t)} chars; Google has no hard limit but truncates to device width (~600px)")
    md = brief["meta_description"]
    if not 70 <= len(md) <= 165:
        warnings.append(f"meta description is {len(md)} chars (no Google limit; ~120–160 shows fully on most devices)")
    if brief["primary_keyword"].lower() not in (t + " " + brief["h1"]).lower():
        warnings.append("primary keyword not literally in title or H1 (fine if a natural variant is used)")
    if brief["structured_data_decision"]["faq_schema"]:
        warnings.append("faq_schema=true: Google deprecated FAQ rich results (May 2026, see references/google-search-central.md); "
                        "markup will not produce a rich result — justify or drop")
    if brief["cannibalization_decision"]["decision"] == "DO_NOT_PUBLISH":
        errors.append("cannibalization decision is DO_NOT_PUBLISH — a brief must not be produced")
    blocking = [q["question"] for q in brief["owner_questions"] if q["blocking"] and not q.get("answer")]
    if blocking:
        warnings.append(f"{len(blocking)} blocking owner question(s) unanswered; affected sections cannot be written")
    if not any(i["status"] == "available" for i in brief["information_gain"]):
        warnings.append("no Information Gain element is currently available — article risks adding nothing new")
    lr = brief["length_rationale"].lower()
    if ("konkurenc" in lr or "competitor" in lr) and not any(w in lr for w in ("intenc", "intent", "pytan", "question")):
        warnings.append("length rationale seems to rely on competitor length only")
    return {"errors": errors, "warnings": warnings}


def validate_brief_file(path) -> Dict[str, List[str]]:
    return validate_brief(load_json(path))


def render_markdown(brief: Dict[str, Any]) -> str:
    L: List[str] = []
    a = L.append
    a(f"# Brief: {brief['h1']}\n")
    a("> **STATUS: CZEKA NA AKCEPTACJĘ.** Pisanie nie rozpocznie się bez jednoznacznej akceptacji tego briefu.\n")
    a(f"**Cel:** {brief['goal']}  ")
    a(f"**Intencja:** {brief['primary_intent']['type']} — {brief['primary_intent']['evidence']}  ")
    a(f"**Persona:** {brief['persona_id']} · **Etap lejka:** {brief['funnel_stage']}  ")
    cd = brief["cannibalization_decision"]
    a(f"**Decyzja kanibalizacyjna:** {cd['decision']} — {cd['justification']}\n")
    a("## Metadane\n")
    a(f"| Pole | Wartość |\n|---|---|\n| Title | {brief['title']} ({len(brief['title'])} zn.) |\n"
      f"| Meta description | {brief['meta_description']} ({len(brief['meta_description'])} zn.) |\n"
      f"| Slug | `{brief['slug']}` |\n| H1 | {brief['h1']} |\n| Fraza główna | {brief['primary_keyword']} |\n")
    a("## Frazy wspierające\n")
    a("| Fraza | Źródło | Wolumen |\n|---|---|---|")
    for k in brief["supporting_keywords"]:
        vol = k["volume"] if k.get("volume") is not None else "niedostępny"
        a(f"| {k['keyword']} | {k['source']} | {vol} ({k['volume_status']}) |")
    a("\n## Encje\n")
    for e in brief["entities"]:
        a(f"- **{e['name']}** ({e['type']}){' — ' + e['why'] if e.get('why') else ''}")
    a("\n## Struktura\n")
    for s in iter_sections(brief["outline"]):
        hashes = "#" * (s["level"] + 1)
        a(f"{hashes} H{s['level']}: {s['heading']}  `{s['id']}`\n")
        a(f"- **Cel:** {s['goal']}")
        a("- **Pytania:** " + " / ".join(s["questions"]))
        for c in s.get("claims", []):
            a(f"- Twierdzenie `{c['id']}`: {c['claim']} → źródła: {', '.join(c['source_ids']) or 'WYMAGA DANYCH WŁAŚCICIELA'}")
        for ig in s.get("information_gain", []):
            a(f"- Information Gain: {ig}")
        a("")
    a("## Information Gain\n")
    for i in brief["information_gain"]:
        a(f"- [{i['status']}] **{i['type']}** — {i['description']}")
    a("\n## Źródła\n")
    for s in brief["sources"]:
        a(f"- `{s['id']}` [{s['title']}]({s['url']}) — {s['type']}{', ' + s['publisher'] if s.get('publisher') else ''}")
    a("\n## Linkowanie wewnętrzne\n")
    for l in brief["internal_links"]:
        a(f"- {l['anchor']} → {l['target_url']} (sekcja `{l['section_id']}`): {l['reason']}")
    a("\n## CTA\n")
    for c in brief["ctas"]:
        a(f"- {c['text']} ({c['type']}, sekcja `{c['section_id']}`)")
    a("\n## Grafiki i tabele (realizacja po audycie)\n")
    for v in brief["visuals_proposed"]:
        a(f"- `{v['id']}` {v['type']}: {v['purpose']} — dane: {v['data_source']}")
    a("\n## FAQ\n")
    for f in brief["faq"]:
        a(f"- **{f['question']}** — źródło pytania: {f['source']} ({f['source_evidence']})")
    sd = brief["structured_data_decision"]
    a(f"\n**Dane strukturalne:** {', '.join(sd['types']) or 'brak'}; FAQPage: {'tak' if sd['faq_schema'] else 'nie'} — {sd['justification']}\n")
    a("## Ryzyka merytoryczne\n")
    for r in brief["risks"]:
        a(f"- {r['risk']} → {r['mitigation']}")
    a("\n## Pytania do właściciela / eksperta\n")
    for q in brief["owner_questions"]:
        a(f"- {'**[BLOKUJĄCE]** ' if q['blocking'] else ''}{q['question']} — {q['why']}"
          f"{' → odpowiedź: ' + q['answer'] if q.get('answer') else ''}")
    a(f"\n## Długość\n\n{brief['length_rationale']}\n")
    if brief.get("data_gaps"):
        a("## Braki danych\n")
        for g in brief["data_gaps"]:
            a(f"- {g}")
    a("\n---\nAby zaakceptować, odpowiedz w czacie jednoznacznie, np. „Akceptuję brief”. Zmiana briefu po akceptacji unieważnia akceptację.")
    return "\n".join(L) + "\n"


def cli(args) -> int:
    res = validate_brief_file(args.brief)
    if args.render and not res["errors"]:
        Path(args.render).write_text(render_markdown(load_json(args.brief)), encoding="utf-8")
        res["rendered"] = args.render
    res["ok"] = not res["errors"]
    emit(res)
    return EXIT_OK if res["ok"] else EXIT_BLOCKED
