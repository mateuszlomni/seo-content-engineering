"""Builds a complete, VALID run in a temp directory. Each test then breaks one
thing and asserts that the right gate reacts."""
from __future__ import annotations

import copy
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import yaml  # noqa: E402

from seo_engine import audit, claims, sections, state  # noqa: E402
from seo_engine.common import sha256_file, today, write_json  # noqa: E402

DOMAIN = "https://www.demo-ogrod.example"
KW = "kompostownik ogrodowy"

INTRO = """Kompostownik ogrodowy wybierasz według ilości odpadów i miejsca: na typową działkę wystarczy pojemnik o pojemności 300–400 litrów ustawiony w półcieniu. Poniżej znajdziesz kryteria wyboru i sposób założenia kompostu.

> **Najważniejsze wnioski**
> - Pojemność dobierz do ilości odpadów zielonych.
> - Ustaw pojemnik na gruncie, nie na betonie.
"""

SEC_WYBOR = """## Jak wybrać kompostownik?

Pierwszym kryterium jest pojemność. Instrukcja producenta podaje, że rodzina czteroosobowa wytwarza około 300 litrów odpadów zielonych w sezonie ([instrukcja producenta](https://www.example.org/instrukcja)).

Drugie kryterium to materiał. Pojemniki z tworzywa szybciej się nagrzewają, a drewniane lepiej przepuszczają powietrze.

Trzecie kryterium to klapka u dołu, przez którą łatwo wybrać gotowy kompost.
"""

SEC_ZALOZENIE = """## Jak założyć kompost?

Ustaw pojemnik bezpośrednio na ziemi, aby dżdżownice miały do niego dostęp. Na dno połóż warstwę gałązek o grubości około 10 cm.

Kolejne warstwy układaj naprzemiennie: odpady zielone i brązowe. Więcej o pokrywaniu gleby przeczytasz w [poradniku o ściółkowaniu](https://www.demo-ogrod.example/blog/sciolkowanie/), a gotowe pojemniki znajdziesz w kategorii [kompostowniki](https://www.demo-ogrod.example/kompostowniki/).

Kompost dojrzewa zwykle od 6 do 12 miesięcy.
"""


def make_config(tmp: Path, **overrides) -> Path:
    cfg = yaml.safe_load((ROOT / "configs" / "project.config.template.yaml").read_text(encoding="utf-8"))
    cfg["project_id"] = "demo-ogrod"
    cfg["brand"]["domain"] = DOMAIN
    cfg["brand"]["name"] = "Demo Ogród"
    cfg["brand"]["author_profiles"] = [{"name": "Anna Przykładowa", "role": "Ogrodniczka", "bio_url": f"{DOMAIN}/zespol/anna/"}]
    cfg["publication"]["min_internal_links"] = 2
    cfg["content_risk"]["level"] = "medium"
    for k, v in overrides.items():
        node = cfg
        parts = k.split(".")
        for p in parts[:-1]:
            node = node[p]
        node[parts[-1]] = v
    p = tmp / "project.config.yaml"
    p.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
    return p


def brief_dict(run_id: str) -> dict:
    return {
        "meta": {"agent": "content-brief-agent", "run_id": run_id, "status": "OK"},
        "goal": "Pomóc właścicielowi działki wybrać i założyć kompostownik.",
        "primary_intent": {"type": "informational", "evidence": "SERP niedostępny; modyfikator 'jak' w frazach"},
        "persona_id": "hobbysta",
        "funnel_stage": "consideration",
        "primary_keyword": KW,
        "supporting_keywords": [{"keyword": "jak założyć kompostownik", "source": "gsc", "volume": None, "volume_status": "unavailable"}],
        "entities": [{"name": "kompost", "type": "concept", "why": "produkt końcowy"}],
        "title": "Kompostownik ogrodowy: jak wybrać i założyć",
        "meta_description": "Jak wybrać kompostownik ogrodowy do działki i jak go założyć krok po kroku: pojemność, materiał, warstwy i czas dojrzewania kompostu.",
        "slug": "kompostownik-ogrodowy",
        "h1": "Kompostownik ogrodowy: jak wybrać i założyć",
        "outline": [
            {"id": "wybor", "level": 2, "heading": "Jak wybrać kompostownik?", "goal": "Kryteria wyboru",
             "questions": ["Jaki kompostownik wybrać?"], "claims": [{"id": "B1", "claim": "300 litrów odpadów rocznie", "source_ids": ["S1"]}]},
            {"id": "zalozenie", "level": 2, "heading": "Jak założyć kompost?", "goal": "Instrukcja",
             "questions": ["Jak założyć kompostownik?"]},
        ],
        "sources": [{"id": "S1", "url": "https://www.example.org/instrukcja", "title": "Instrukcja", "type": "primary"}],
        "internal_links": [{"target_url": f"{DOMAIN}/kompostowniki/", "anchor": "kompostowniki", "section_id": "zalozenie", "reason": "produkt"}],
        "ctas": [{"text": "Zobacz kompostowniki", "type": "category_link", "section_id": "zalozenie"}],
        "visuals_proposed": [{"id": "V1", "type": "table", "purpose": "pojemność", "data_source": "S1", "section_id": "wybor"}],
        "information_gain": [{"type": "decision_framework", "description": "dobór pojemności do liczby osób", "status": "available"}],
        "faq": [],
        "structured_data_decision": {"types": ["Article"], "faq_schema": False, "justification": "FAQ rich results wycofane przez Google"},
        "risks": [{"risk": "dane producenta", "mitigation": "źródło pierwotne"}],
        "owner_questions": [],
        "length_rationale": "Intencja informacyjna wymaga dwóch kroków: wyboru i założenia; bez sekcji pobocznych.",
        "cannibalization_decision": {"decision": "CREATE_NEW", "justification": "Brak artykułu o tej intencji; kategoria ma intencję transakcyjną."},
        "data_gaps": ["SERP niedostępny"],
    }


def section_meta(sid: str, sources=("S1",)) -> dict:
    return {"section_id": sid, "goal": "cel sekcji", "user_question": "pytanie użytkownika",
            "answer": "odpowiedź w jednym zdaniu", "justification": "na podstawie instrukcji producenta",
            "source_ids": list(sources), "unique_value": "dobór do liczby osób",
            "consistency_check": {"checked_against": ["intro"], "conflicts": []}}


def ledger_for(run: Path, art: Path) -> dict:
    cands = claims.extract_candidates(art.read_text(encoding="utf-8"))
    sha = sha256_file(art)
    cl = []
    for i, c in enumerate(cands):
        cl.append({"id": f"C{i+1:03d}", "text": c["text"], "kind": c["kinds"][0], "material": c["material_hint"],
                   "status": "VERIFIED", "verified_at": today().isoformat(), "justification": "Potwierdzone w instrukcji producenta.",
                   "sources": [{"url": "https://www.example.org/instrukcja", "title": "Instrukcja", "source_type": "primary",
                                "published": today().isoformat(), "accessed": today().isoformat(),
                                "evidence_quote": "fragment instrukcji", "supports": "full"}]})
    return {"meta": {"agent": "fact-checking-agent", "run_id": run.name, "status": "OK"},
            "article_path": str(art), "article_sha256": sha, "risk_level": "medium",
            "verification_rounds": [{"round": 1, "at": today().isoformat(), "article_sha256": sha, "scope": "full", "by": "fact-checking-agent"}],
            "claims": cl, "cross_section_contradictions": [], "faq_consistency": [], "harmful_advice": []}


def audit_report(run: Path, scores=None, critical=None, method="claude-code-subagent-fresh-context", self_assessment=False) -> dict:
    man = json.loads((run / "07-audit" / "packet-manifest.json").read_text(encoding="utf-8"))
    base = {"search_intent": 14, "credibility": 18, "information_gain": 13, "completeness": 9, "eeat": 9,
            "readability": 9, "semantic_seo": 5, "internal_linking": 5, "technical_seo": 5, "aeo_geo": 5}
    base.update(scores or {})
    return {
        "meta": {"agent": "independent-content-auditor", "run_id": run.name, "status": "OK"},
        "auditor": {"method": method, "received_self_assessment": self_assessment, "packet_sha256": man["packet_sha256"]},
        "article_sha256": man["article_sha256"],
        "scores": {k: {"score": v, "justification": f"Uzasadnienie wymiaru {k} z konkretem.",
                       "evidence": [f"cytat z sekcji dotyczący {k}"]} for k, v in base.items()},
        "critical_issues": critical or [], "reasons_not_to_publish": [], "required_fixes": [],
        "cross_model": {"available": False}, "verdict": "PASS",
    }


def meta_json() -> dict:
    url = f"{DOMAIN}/blog/kompostownik-ogrodowy/"
    return {"url": url, "slug": "kompostownik-ogrodowy", "title": "Kompostownik ogrodowy: jak wybrać i założyć",
            "meta_description": brief_dict("x")["meta_description"], "canonical": url, "robots": "index,follow", "lang": "pl",
            "open_graph": {"title": "t", "description": "d", "image": f"{DOMAIN}/img/kompostownik.png", "url": url, "type": "article"},
            "structured_data": [{"@context": "https://schema.org", "@type": "Article", "headline": "Kompostownik ogrodowy",
                                 "author": {"@type": "Person", "name": "Anna Przykładowa"}, "datePublished": "2026-12-08"}],
            "hreflang": [], "images": [{"src": f"{DOMAIN}/img/kompostownik-pojemnosc.png", "alt": "Tabela pojemności kompostownika", "width": 1200, "height": 675}]}


def inventory() -> dict:
    pages = [
        {"url": f"{DOMAIN}/blog/sciolkowanie/", "page_type": "article", "title": "Ściółkowanie ogrodu krok po kroku", "h1": ["Ściółkowanie ogrodu"], "h2": [], "fetched": True},
        {"url": f"{DOMAIN}/kompostowniki/", "page_type": "category", "title": "Kompostowniki ogrodowe – sklep", "h1": ["Kompostowniki"], "h2": [], "fetched": True},
        {"url": f"{DOMAIN}/blog/trawnik/", "page_type": "article", "title": "Zakładanie trawnika", "h1": ["Trawnik"], "h2": [], "fetched": True},
    ]
    return {"meta": {"agent": "cannibalization-agent", "run_id": "t", "status": "OK", "data_gaps": []}, "source": "fixture", "count": 3, "pages": pages}


def visuals_json(run_id: str) -> dict:
    return {"meta": {"agent": "visual-content-agent", "run_id": run_id, "status": "OK"},
            "items": [{"id": "V1", "type": "table", "purpose": "Pokazać dobór pojemności do ilości odpadów",
                       "data_source": {"type": "article_claims", "reference": "C001"},
                       "caption": "Pojemnik 300–400 litrów wystarcza na typową działkę",
                       "alt": "Tabela: pojemność kompostownika 300–400 litrów", "filename": "kompostownik-pojemnosc.png",
                       "placement": {"section_id": "wybor"}, "format": "png 1200x675",
                       "reproduction": "Tabela z danych C001 w arkuszu, eksport PNG", "data": {"columns": ["litry"], "rows": [[300], [400]]}}]}


def build_run(stop_after: str = "all", **cfg_overrides) -> Path:
    """stop_after: 'brief' | 'draft' | 'audit' | 'all'"""
    tmp = Path(tempfile.mkdtemp(prefix="seo-test-"))
    cfg = make_config(tmp, **cfg_overrides)
    run = tmp / "runs" / "demo-ogrod" / "20261208-kompostownik"
    state.init_run(run, "demo-ogrod", "NEW_ARTICLE", KW, str(cfg))
    write_json(run / "04-brief" / "brief.json", brief_dict(run.name))
    write_json(run / "02-cannibalization" / "inventory.json", inventory())
    if stop_after == "brief":
        return run
    state.approve(run, "brief_approved", "Test Owner", "Akceptuję brief")
    sd = run / "05-draft" / "sections"
    sd.mkdir(parents=True, exist_ok=True)
    for name, text, sid in (("00-intro", INTRO, "intro"), ("01-wybor", SEC_WYBOR, "wybor"), ("02-zalozenie", SEC_ZALOZENIE, "zalozenie")):
        (sd / f"{name}.md").write_text(text, encoding="utf-8")
        write_json(sd / f"{name}.meta.json", section_meta(sid))
        rec = sections.qc_section(run, sid)
        assert rec["passed"], (sid, rec["issues"])
    sections.assemble(run)
    if stop_after == "draft":
        return run
    art = run / "05-draft" / "article.md"
    write_json(run / "06-factcheck" / "claim-ledger.json", ledger_for(run, art))
    audit.prepare_packet(run)
    write_json(run / "07-audit" / "audit-report.json", audit_report(run))
    res = audit.score(run)
    assert res["ok"], res
    if stop_after == "audit":
        return run
    write_json(run / "11-visuals" / "visuals.json", visuals_json(run.name))
    write_json(run / "12-technical" / "meta.json", meta_json())
    return run


def cleanup(run: Path) -> None:
    shutil.rmtree(run.parents[2], ignore_errors=True)


def deep(d):
    return copy.deepcopy(d)
