"""Required failure scenarios + happy path. Run:  python -m unittest discover -s tests -v"""
from __future__ import annotations

import json
import os
import unittest
from pathlib import Path
from unittest import mock

import helpers
from helpers import DOMAIN, KW, build_run, cleanup

from seo_engine import audit, brief, cannibal, claims, gate, inventory, serp, state, sections, technical, visuals
from seo_engine.common import GateError, load_json, load_yaml, write_json
from seo_engine.integrations import status as integ_status

FIX = Path(__file__).parent / "fixtures"


class HappyPath(unittest.TestCase):
    def test_full_valid_run_waits_for_human_then_exports_draft(self):
        run = build_run("all")
        try:
            ev = gate.evaluate(run)
            self.assertEqual(ev["status"], "READY_FOR_HUMAN_APPROVAL", ev["blockers"])
            self.assertTrue(ev["pending_production"], "production-only checks must be listed, not passed")
            out = run.parent / "out"
            refused = gate.export(run, "markdown", str(out))
            self.assertFalse(refused["ok"])
            state.approve(run, "final_approval", "Test Owner", "Zatwierdzam publikację")
            self.assertEqual(gate.evaluate(run)["status"], "APPROVED")
            res = gate.export(run, "markdown", str(out))
            self.assertTrue(res["ok"], res)
            self.assertIn("draft: true", Path(res["written"]).read_text(encoding="utf-8"))
            # auto-publish forbidden by default config
            self.assertFalse(gate.export(run, "markdown", str(out), status="publish")["ok"])
        finally:
            cleanup(run)


class NoSerpData(unittest.TestCase):
    def test_unavailable_is_explicit_and_schema_valid(self):
        from seo_engine.common import validate_schema
        res = serp.unavailable(KW, "PL", "pl", "r1", "no integration")
        self.assertEqual(res["availability"], "UNAVAILABLE")
        self.assertEqual(res["organic"], [])
        self.assertEqual(res["ai_overview"]["status"], "UNKNOWN")
        self.assertIsNone(res["ai_overview"]["present"])
        self.assertTrue(res["alternatives"])
        self.assertTrue(res["meta"]["data_gaps"])
        self.assertEqual(validate_schema(res, "serp.schema.json"), [])

    def test_dataforseo_error_degrades_to_unavailable(self):
        res = serp.from_dataforseo({"tasks": [{"status_code": 40101, "status_message": "auth failed"}]}, KW, "PL", "pl", "r1")
        self.assertEqual(res["availability"], "UNAVAILABLE")

    def test_dataforseo_parsing(self):
        raw = load_json(FIX / "dataforseo_serp.json")
        res = serp.from_dataforseo(raw, KW, "PL", "pl", "r1")
        self.assertEqual(res["availability"], "AVAILABLE")
        self.assertEqual(len(res["organic"]), 2)
        self.assertEqual(res["people_also_ask"][0]["question"], "Gdzie postawić kompostownik?")
        self.assertEqual(res["ai_overview"]["status"], "PRESENT")

    def test_brief_rejects_fabricated_volume(self):
        b = helpers.brief_dict("r")
        b["supporting_keywords"][0]["volume"] = 1900       # number with status 'unavailable'
        self.assertTrue(any("fabricated" in e for e in brief.validate_brief(b)["errors"]))
        b["supporting_keywords"][0].update({"volume_status": "measured", "source": "llm"})
        self.assertTrue(any("not a data tool" in e for e in brief.validate_brief(b)["errors"]))

    def test_workflow_continues_without_serp(self):
        run = build_run("brief")
        try:
            write_json(run / "01-research" / "serp.json", serp.unavailable(KW, "PL", "pl", run.name, "none"))
            state.set_stage(run, "research", "done", "SERP unavailable, recorded as data gap")
            self.assertEqual(state.load_state(run)["stages"]["research"]["status"], "done")
        finally:
            cleanup(run)


class InvalidSource(unittest.TestCase):
    def setUp(self):
        self.run = build_run("draft")
        self.cfg = load_yaml(state.load_state(self.run)["config_path"])
        self.art = self.run / "05-draft" / "article.md"
        self.ledger = helpers.ledger_for(self.run, self.art)

    def tearDown(self):
        cleanup(self.run)

    def _validate(self):
        write_json(self.run / "06-factcheck" / "claim-ledger.json", self.ledger)
        return claims.validate_ledger(self.run, self.cfg)

    def test_valid_ledger_passes(self):
        self.assertTrue(self._validate()["ok"])

    def test_ai_answer_engine_as_source_blocks(self):
        c = next(c for c in self.ledger["claims"] if c["material"])
        c["sources"][0]["url"] = "https://chatgpt.com/share/abc"
        res = self._validate()
        self.assertFalse(res["ok"])
        self.assertTrue(any("blocked domain" in b for b in res["blockers"]))

    def test_ai_generated_source_type_blocks(self):
        c = next(c for c in self.ledger["claims"] if c["material"])
        c["sources"][0]["source_type"] = "ai_generated"
        self.assertFalse(self._validate()["ok"])

    def test_internal_data_without_owner_confirmation_blocks(self):
        c = next(c for c in self.ledger["claims"] if c["material"])
        c["sources"][0]["source_type"] = "internal"
        self.assertTrue(any("owner_confirmation" in b for b in self._validate()["blockers"]))

    def test_wikipedia_only_blocks_material_claim(self):
        c = next(c for c in self.ledger["claims"] if c["material"])
        c["sources"][0]["url"] = "https://pl.wikipedia.org/wiki/Kompost"
        self.assertTrue(any("secondary-only" in b for b in self._validate()["blockers"]))

    def test_broken_source_link_blocks(self):
        with mock.patch("seo_engine.links.request", return_value=(404, {}, b"")):
            write_json(self.run / "06-factcheck" / "claim-ledger.json", self.ledger)
            res = claims.validate_ledger(self.run, self.cfg, check_links=True)
        self.assertTrue(any("source link broken" in b for b in res["blockers"]))

    def test_unverified_material_claim_blocks(self):
        c = next(c for c in self.ledger["claims"] if c["material"])
        c["status"] = "UNVERIFIED"
        self.assertFalse(self._validate()["ok"])

    def test_unledgered_sentence_blocks(self):
        self.ledger["claims"] = self.ledger["claims"][1:]
        res = self._validate()
        self.assertTrue(any("not in ledger" in b for b in res["blockers"]))

    def test_article_edit_after_factcheck_requires_full_reverification(self):
        write_json(self.run / "06-factcheck" / "claim-ledger.json", self.ledger)
        with open(self.art, "a", encoding="utf-8") as fh:
            fh.write("\nDodatkowe zdanie bez liczb.\n")
        res = claims.validate_ledger(self.run, self.cfg)
        self.assertTrue(any("sha256 mismatch" in b for b in res["blockers"]))


class ConflictingStatistics(unittest.TestCase):
    def setUp(self):
        self.run = build_run("draft")
        self.cfg = load_yaml(state.load_state(self.run)["config_path"])
        self.ledger = helpers.ledger_for(self.run, self.run / "05-draft" / "article.md")
        second = json.loads(json.dumps(self.ledger["claims"][0]))
        second["id"] = "C900"
        self.ledger["claims"].append(second)

    def tearDown(self):
        cleanup(self.run)

    def test_same_metric_two_values_is_contradiction(self):
        cl = self.ledger["claims"]
        cl[0]["metric"] = {"key": "household_green_waste_litres", "value": 300, "unit": "l", "scope": "4 osoby/sezon"}
        cl[1]["metric"] = {"key": "household_green_waste_litres", "value": 400, "unit": "l", "scope": "4 osoby/sezon"}
        write_json(self.run / "06-factcheck" / "claim-ledger.json", self.ledger)
        res = claims.validate_ledger(self.run, self.cfg)
        self.assertTrue(any(b.startswith("CONTRADICTION") for b in res["blockers"]), res["blockers"])

    def test_different_scope_is_not_contradiction(self):
        cl = self.ledger["claims"]
        cl[0]["metric"] = {"key": "waste", "value": 300, "unit": "l", "scope": "2025"}
        cl[1]["metric"] = {"key": "waste", "value": 400, "unit": "l", "scope": "2026"}
        write_json(self.run / "06-factcheck" / "claim-ledger.json", self.ledger)
        self.assertTrue(claims.validate_ledger(self.run, self.cfg)["ok"])

    def test_wrong_calculation_detected(self):
        self.ledger["claims"][0]["calculation"] = {"expression": "4 * 75", "expected": 320}
        write_json(self.run / "06-factcheck" / "claim-ledger.json", self.ledger)
        res = claims.validate_ledger(self.run, self.cfg)
        self.assertTrue(any("calculation" in b for b in res["blockers"]))

    def test_correct_calculation_passes_and_eval_is_safe(self):
        self.assertAlmostEqual(claims.safe_eval("round(3500 / 3.5 * 1.15, 2)"), 1150.0)
        with self.assertRaises(ValueError):
            claims.safe_eval("__import__('os').system('echo x')")

    def test_unresolved_cross_section_contradiction_blocks(self):
        self.ledger["cross_section_contradictions"] = [{"description": "intro: 6 mies., sekcja: 12 mies.", "resolved": False}]
        write_json(self.run / "06-factcheck" / "claim-ledger.json", self.ledger)
        self.assertFalse(claims.validate_ledger(self.run, self.cfg)["ok"])


class Cannibalization(unittest.TestCase):
    def _inv(self, pages):
        return {"meta": {"data_gaps": []}, "pages": pages}

    def _page(self, path, title, ptype="article"):
        return {"url": DOMAIN + path, "page_type": ptype, "title": title, "h1": [title], "h2": [], "fetched": True}

    def test_existing_article_same_intent_means_update(self):
        inv = self._inv([self._page("/blog/kompostownik-ogrodowy-poradnik/", "Kompostownik ogrodowy – poradnik"),
                         self._page("/blog/trawnik/", "Trawnik")])
        res = cannibal.analyse(inv, KW, [], "informational")
        self.assertEqual(res["recommended_decision"], "UPDATE_EXISTING")
        self.assertIsNone(res["decision"])          # agent must decide + justify

    def test_two_competing_articles_means_merge(self):
        inv = self._inv([self._page("/blog/kompostownik-ogrodowy/", "Kompostownik ogrodowy – jak wybrać"),
                         self._page("/blog/jaki-kompostownik-ogrodowy/", "Jaki kompostownik ogrodowy kupić")])
        self.assertEqual(cannibal.analyse(inv, KW, [], "informational")["recommended_decision"], "MERGE")

    def test_product_page_with_different_intent_means_split(self):
        inv = self._inv([self._page("/produkt/kompostownik-ogrodowy-400l/", "Kompostownik ogrodowy 400 l", "product")])
        self.assertEqual(cannibal.analyse(inv, KW, [], "informational")["recommended_decision"], "SPLIT")

    def test_no_overlap_means_create_new_and_gsc_gap_recorded(self):
        res = cannibal.analyse(self._inv([self._page("/blog/trawnik/", "Zakładanie trawnika")]), KW, [], "informational")
        self.assertEqual(res["recommended_decision"], "CREATE_NEW")
        self.assertTrue(any("GSC" in g for g in res["meta"]["data_gaps"]))

    def test_gsc_signal_detects_page_without_text_overlap(self):
        inv = self._inv([self._page("/blog/porady-jesien/", "Porady na jesień")])
        gsc = [{"query": "kompostownik ogrodowy jaki", "page": DOMAIN + "/blog/porady-jesien/", "clicks": 40, "impressions": 900, "position": 7}]
        res = cannibal.analyse(inv, KW, [], "informational", gsc)
        # page ranks for the query although on-page signals are weak -> expand it, do not create a competitor
        self.assertEqual(res["recommended_decision"], "EXPAND_EXISTING")
        self.assertEqual(res["candidates"][0]["risk"], "high")

    def test_sitemap_index_and_offline_pages(self):
        inv = inventory.build_inventory(str(FIX / "sitemap_index.xml"))
        urls = [p["url"] for p in inv["pages"]]
        self.assertIn(DOMAIN + "/blog/kompostownik-ogrodowy-poradnik/", urls)
        self.assertEqual(len(urls), 3)
        pages = inventory.load_html_dir(str(FIX / "html"))
        p = pages[DOMAIN + "/blog/kompostownik-ogrodowy-poradnik/"]
        self.assertEqual(p["h1"], ["Kompostownik ogrodowy – poradnik"])
        self.assertIn("Jak wybrać pojemność", p["h2"])

    def test_brief_with_do_not_publish_is_rejected(self):
        b = helpers.brief_dict("r")
        b["cannibalization_decision"] = {"decision": "DO_NOT_PUBLISH", "justification": "Temat w pełni pokryty przez istniejący URL."}
        self.assertTrue(brief.validate_brief(b)["errors"])


class BriefNotApproved(unittest.TestCase):
    def setUp(self):
        self.run = build_run("brief")

    def tearDown(self):
        cleanup(self.run)

    def test_writing_is_blocked_without_approval(self):
        self.assertFalse(state.gate_status(self.run, "brief_approved")["ok"])
        for st in ("research", "cannibalization", "strategy", "brief"):
            state.set_stage(self.run, st, "done")
        with self.assertRaises(GateError):
            state.set_stage(self.run, "writing", "in_progress")
        sd = self.run / "05-draft" / "sections"
        sd.mkdir(parents=True, exist_ok=True)
        (sd / "00-intro.md").write_text(helpers.INTRO, encoding="utf-8")
        with self.assertRaises(GateError):
            sections.qc_section(self.run, "intro")

    def test_approval_requires_person_and_quote(self):
        with self.assertRaises(GateError):
            state.approve(self.run, "brief_approved", "", "")

    def test_brief_change_after_approval_voids_it(self):
        state.approve(self.run, "brief_approved", "Test Owner", "Akceptuję")
        self.assertTrue(state.gate_status(self.run, "brief_approved")["ok"])
        b = load_json(self.run / "04-brief" / "brief.json")
        b["title"] = "Zmieniony tytuł artykułu o kompostowniku"
        write_json(self.run / "04-brief" / "brief.json", b)
        gs = state.gate_status(self.run, "brief_approved")
        self.assertFalse(gs["ok"])
        self.assertIn("changed after approval", gs["reason"])

    def test_invalid_brief_cannot_be_approved(self):
        b = load_json(self.run / "04-brief" / "brief.json")
        del b["outline"][0]["questions"]
        write_json(self.run / "04-brief" / "brief.json", b)
        with self.assertRaises(GateError):
            state.approve(self.run, "brief_approved", "Test Owner", "Akceptuję")

    def test_demo_approval_is_not_valid_for_publication(self):
        run = build_run("all")
        try:
            st = state.load_state(run)
            st["gates"]["brief_approved"]["kind"] = "simulated_demo"
            state.save_state(run, st)
            ev = gate.evaluate(run)
            self.assertEqual(ev["status"], "BLOCKED")
            self.assertTrue(any("SIMULATED" in b for b in ev["blockers"]))
            self.assertNotEqual(gate.evaluate(run, demo=True)["status"], "BLOCKED")
        finally:
            cleanup(run)


class FailedAudit(unittest.TestCase):
    def setUp(self):
        self.run = build_run("audit")

    def tearDown(self):
        cleanup(self.run)

    def _score(self, **kw):
        write_json(self.run / "07-audit" / "audit-report.json", helpers.audit_report(self.run, **kw))
        return audit.score(self.run)

    def test_low_score_fails_and_counts_repair_cycle(self):
        res = self._score(scores={"information_gain": 6, "credibility": 14})
        self.assertFalse(res["ok"])
        self.assertTrue(any("< 90" in b for b in res["blockers"]))
        self.assertEqual(res["repair_cycle"]["cycle"], 1)
        self.assertFalse(state.gate_status(self.run, "audit_passed")["ok"], "failed audit must revoke the gate")

    def _new_version(self, i):
        art = self.run / "05-draft" / "article.md"
        art.write_text(art.read_text(encoding="utf-8") + f"\nPoprawka redakcyjna numer {i}.\n", encoding="utf-8")
        audit.prepare_packet(self.run)

    def test_fourth_failure_escalates_to_human(self):
        for i in range(3):
            self.assertFalse(self._score(scores={"completeness": 2})["repair_cycle"]["escalate_to_human"])
            self._new_version(i)
        res = self._score(scores={"completeness": 2})
        self.assertTrue(res["repair_cycle"]["escalate_to_human"])
        self.assertEqual(res["meta"]["status"], "NEEDS_HUMAN")

    def test_fix_needing_owner_data_escalates_immediately(self):
        rep = helpers.audit_report(self.run, scores={"information_gain": 5, "eeat": 4})
        rep["required_fixes"] = [{"priority": "high", "description": "Dodać dane CTR klienta", "needs_owner_input": True}]
        write_json(self.run / "07-audit" / "audit-report.json", rep)
        res = audit.score(self.run)
        self.assertEqual(res["repair_cycle"]["cycle"], 1)
        self.assertTrue(res["repair_cycle"]["escalate_to_human"])
        self.assertEqual(res["meta"]["status"], "NEEDS_HUMAN")

    def test_rescoring_same_version_is_not_a_new_cycle(self):
        self.assertEqual(self._score(scores={"completeness": 2})["repair_cycle"]["cycle"], 1)
        res = self._score(scores={"completeness": 3})
        self.assertEqual(res["repair_cycle"]["cycle"], 1)
        self.assertTrue(res["repair_cycle"]["same_version"])

    def test_critical_issue_blocks_despite_high_score(self):
        res = self._score(critical=[{"type": "factual", "description": "Błędny czas dojrzewania kompostu"}])
        self.assertFalse(res["ok"])
        self.assertGreaterEqual(res["total"], 90)

    def test_same_context_audit_is_not_independent(self):
        res = self._score(method="same-context")
        self.assertTrue(any("independence NOT achieved" in b for b in res["blockers"]))

    def test_self_assessment_leak_blocks(self):
        self.assertFalse(self._score(self_assessment=True)["ok"])

    def test_score_inflation_capped_by_machine_signals(self):
        write_json(self.run / "06-factcheck" / "ledger-validation.json", {"ok": False})
        res = self._score(scores={"credibility": 20})
        self.assertEqual(res["dimensions"]["credibility"]["score"], 10)
        self.assertFalse(res["ok"])

    def test_score_above_dimension_max_rejected(self):
        res = self._score(scores={"semantic_seo": 9})
        self.assertTrue(any("exceeds max" in b for b in res["blockers"]))

    def test_audit_packet_excludes_self_assessment(self):
        files = load_json(self.run / "07-audit" / "packet-manifest.json")["files"]
        self.assertFalse(any("meta.json" in f or "section-qc" in f or "claim-ledger" in f for f in files), files)
        self.assertIn("article.md", files)


class NoPaidIntegrations(unittest.TestCase):
    def test_status_reports_fallbacks_without_credentials(self):
        cfg = load_yaml(helpers.ROOT / "configs" / "project.config.template.yaml")
        for k in ("dataforseo", "semrush", "ahrefs", "firecrawl"):
            cfg["integrations"][k]["enabled"] = True
        with mock.patch.dict(os.environ, {}, clear=True):
            st = integ_status(cfg)
        for k in ("dataforseo", "semrush", "ahrefs", "firecrawl"):
            self.assertFalse(st[k]["usable"])
            self.assertTrue(st[k]["fallback"])

    def test_clients_fail_loudly_without_keys(self):
        from seo_engine.integrations import keyword_tools, google
        with mock.patch.dict(os.environ, {}, clear=True):
            for fn, args in ((keyword_tools.dataforseo_serp, (KW, 2616, "pl")), (keyword_tools.semrush_phrase, (KW, "pl")),
                             (keyword_tools.ahrefs_overview, ([KW], "PL")), (keyword_tools.firecrawl_scrape, ("https://x.example",)),
                             (google.gsc_search_analytics, ("sc-domain:x", "2026-01-01", "2026-02-01", ["query"]))):
                with self.assertRaises(RuntimeError):
                    fn(*args)

    def test_full_pipeline_runs_with_free_sources_only(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            run = build_run("all")
            try:
                self.assertEqual(gate.evaluate(run)["status"], "READY_FOR_HUMAN_APPROVAL")
            finally:
                cleanup(run)

    def test_gsc_client_builds_correct_request(self):
        from seo_engine.integrations import google
        captured = {}

        def fake(url, method, payload, headers, timeout=60):
            captured.update(url=url, payload=payload, headers=headers)
            return 200, {"rows": [{"keys": ["kompostownik", DOMAIN + "/a"], "clicks": 1, "impressions": 10, "ctr": 0.1, "position": 3.2}]}
        with mock.patch.dict(os.environ, {"GSC_ACCESS_TOKEN": "t"}), mock.patch.object(google, "api_json", side_effect=fake):
            rows = google.gsc_search_analytics("sc-domain:demo-ogrod.example", "2026-01-01", "2026-03-31", ["query", "page"])
        self.assertIn("sites/sc-domain%3Ademo-ogrod.example/searchAnalytics/query", captured["url"])
        self.assertEqual(captured["headers"]["Authorization"], "Bearer t")
        self.assertEqual(rows[0]["page"], DOMAIN + "/a")


class PublishWithCriticalError(unittest.TestCase):
    def setUp(self):
        self.run = build_run("all")
        state.approve(self.run, "final_approval", "Test Owner", "Zatwierdzam")

    def tearDown(self):
        cleanup(self.run)

    def test_critical_audit_issue_blocks_even_with_final_approval(self):
        rep = load_json(self.run / "07-audit" / "audit-report.json")
        rep["critical_issues"] = [{"type": "legal", "description": "Obietnica efektu bez podstawy"}]
        write_json(self.run / "07-audit" / "audit-report.json", rep)
        ev = gate.evaluate(self.run)
        self.assertEqual(ev["status"], "BLOCKED")
        self.assertFalse(gate.export(self.run, "markdown", str(self.run.parent / "o"))["ok"])

    def test_technical_fail_blocks(self):
        meta = load_json(self.run / "12-technical" / "meta.json")
        meta["robots"] = "noindex,follow"
        meta["canonical"] = "http://inna-domena.example/x"
        write_json(self.run / "12-technical" / "meta.json", meta)
        ev = gate.evaluate(self.run)
        self.assertEqual(ev["status"], "BLOCKED")
        self.assertTrue(any("robots_meta" in b for b in ev["blockers"]))
        self.assertTrue(any("canonical" in b for b in ev["blockers"]))

    def test_edit_after_final_approval_voids_it_and_requires_recheck(self):
        art = self.run / "05-draft" / "article.md"
        art.write_text(art.read_text(encoding="utf-8").replace("6 do 12", "3 do 4"), encoding="utf-8")
        ev = gate.evaluate(self.run)
        self.assertEqual(ev["status"], "BLOCKED")          # fact-check + audit bound to old hash
        self.assertFalse(state.gate_status(self.run, "final_approval")["ok"])

    def test_banned_phrase_blocks(self):
        art = self.run / "05-draft" / "article.md"
        art.write_text(art.read_text(encoding="utf-8") + "\nWarto zauważyć, że to idealne rozwiązanie.\n", encoding="utf-8")
        self.assertTrue(any(b.startswith("language") for b in gate.evaluate(self.run)["blockers"]))

    def test_unanswered_blocking_owner_question_blocks(self):
        # brief change voids approval too — both must show up
        b = load_json(self.run / "04-brief" / "brief.json")
        b["owner_questions"] = [{"question": "Dane sprzedaży?", "why": "IG", "blocking": True}]
        write_json(self.run / "04-brief" / "brief.json", b)
        bl = gate.evaluate(self.run)["blockers"]
        self.assertTrue(any("owner question" in x for x in bl))
        self.assertTrue(any(x.startswith("brief:") for x in bl))

    def test_ymyl_requires_expert_review(self):
        run = build_run("all", **{"content_risk.level": "ymyl"})
        try:
            bl = gate.evaluate(run)["blockers"]
            self.assertTrue(any("expert review" in x for x in bl))
        finally:
            cleanup(run)


class ComponentChecks(unittest.TestCase):
    def test_language_lint_finds_banned_and_regex_phrases(self):
        from seo_engine.language import lint_text
        res = lint_text("W dzisiejszym dynamicznym świecie warto zauważyć wiele.\n\nNiezależnie od tego, czy jesteś ogrodnikiem, czy nie.", "pl")
        phrases = {f["phrase"] for f in res["findings"] if f["type"] == "banned_phrase"}
        self.assertIn("warto zauważyć", phrases)
        self.assertIn("Niezależnie od tego, czy jesteś...", phrases)
        self.assertFalse(res["ok"])

    def test_technical_heading_and_alt_failures(self):
        cfg = load_yaml(helpers.make_config(Path(__import__("tempfile").mkdtemp())))
        md = "# A\n\n# B\n\n#### skok\n\n![](https://www.demo-ogrod.example/img/img_123.png)\n"
        res = technical.check(helpers.meta_json(), md, cfg)
        fails = {c["check"] for c in res["checks"] if c["status"] == "FAIL"}
        self.assertTrue({"single_h1", "heading_hierarchy", "image_alt"} <= fails, fails)

    def test_invented_author_fails(self):
        cfg = load_yaml(helpers.make_config(Path(__import__("tempfile").mkdtemp())))
        meta = helpers.meta_json()
        meta["structured_data"][0]["author"] = {"@type": "Person", "name": "Dr Jan Ekspert"}
        res = technical.check(meta, "# T\n", cfg)
        self.assertTrue(any(c["check"] == "eeat_author" and c["status"] == "FAIL" for c in res["checks"]))

    def test_faq_schema_gets_deprecation_warning(self):
        cfg = load_yaml(helpers.make_config(Path(__import__("tempfile").mkdtemp())))
        meta = helpers.meta_json()
        meta["structured_data"].append({"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": []})
        res = technical.check(meta, "# T\n", cfg)
        self.assertTrue(any(c["check"] == "structured_data_deprecated" for c in res["checks"]))

    def test_visual_values_must_match_text(self):
        v = helpers.visuals_json("r")
        b = helpers.brief_dict("r")
        ok = visuals.validate(v, "Pojemnik 300–400 litrów.", b, True)
        self.assertTrue(ok["ok"], ok)
        v["items"][0]["caption"] = "Pojemnik 500 litrów"
        bad = visuals.validate(v, "Pojemnik 300–400 litrów.", b, True)
        self.assertFalse(bad["ok"])
        self.assertFalse(visuals.validate(helpers.visuals_json("r"), "Pojemnik 300–400 litrów.", b, False)["ok"])

    def test_monitoring_does_not_recommend_update_without_signal(self):
        from seo_engine import monitor
        base = {"url": DOMAIN + "/a", "window": {"start": "a", "end": "b"}, "days_since_publication": 0, "source": ["gsc_export"],
                "metrics": {"impressions": 1000, "clicks": 50, "ctr": 0.05, "avg_position": 6, "indexed": True}}
        cur = json.loads(json.dumps(base))
        cur["days_since_publication"] = 90
        self.assertEqual(monitor.evaluate(base, cur, {})["recommendation"], "NO_ACTION")
        cur["metrics"].update(clicks=20, avg_position=13)
        res = monitor.evaluate(base, cur, {"google_updates": "core update 2026-11"})
        self.assertEqual(res["recommendation"], "UPDATE_PROPOSED")
        self.assertTrue(any("confounders" in f for f in res["findings"]))

    def test_minischema(self):
        from seo_engine.minischema import validate
        s = {"type": "object", "required": ["a"], "properties": {"a": {"type": "integer", "minimum": 1}}, "additionalProperties": False}
        self.assertEqual(validate({"a": 2}, s), [])
        self.assertTrue(validate({"a": 0, "b": 1}, s))
        self.assertTrue(validate({"a": True}, s))


if __name__ == "__main__":
    unittest.main()
