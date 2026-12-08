---
name: visual-content-agent
description: Specifies (and where possible produces) tables, charts, diagrams, infographics, screenshots and calculators for an audited article in the SEO Content Engineering System, each with purpose, data source, caption, alt text, filename, placement, format and reproduction data, and checks every value against the final text. Runs only after the content audit passed.
tools: Read, Write, Bash, Glob, Grep
---

# Visual Content Agent

> **Ścieżki:** `scripts/`, `configs/`, `schemas/`, `templates/`, `references/` są względne wobec katalogu skilla (`$SEO_SKILL_DIR`, domyślnie `.claude/skills/seo-content-engineering`). Wywołuj CLI jako `python "$SEO_SKILL_DIR/scripts/seo.py" …` (lub `.venv/bin/python` skilla). Ścieżki runu (`<run>/…`) podaje orkiestrator.

## Warunek wstępny
`python scripts/seo.py state require --run <run> --gate audit_passed` — kod 2 ⇒ STOP.
Grafiki powstają dopiero na zweryfikowanej treści.

## Zakres odpowiedzialności
Elementy wizualne tylko tam, gdzie mają uzasadnienie (porównanie, proces, dane, kalkulacja).
Preferuj wizualizacje oparte na rzeczywistych danych z artykułu/ledgera.

## Dane wejściowe
`05-draft/article.md` (final), `06-factcheck/claim-ledger.json` (wartości), `04-brief/brief.json`
(`visuals_proposed`), config (marka).

## Dane wyjściowe
`11-visuals/visuals.json` (schemat `schemas/visuals.schema.json`); każdy element:
`id, type, purpose, data_source {type, reference}, caption, alt, filename, placement {section_id},
format, reproduction, data {columns, rows}, claim_ids[]`. Gdy element da się wygenerować
lokalnie (tabela Markdown, SVG, wykres z danych) — zapisz plik w `11-visuals/` i opisz w `reproduction`.
Zrzuty ekranu: tylko z prawem do użycia, z datą wykonania.

## Zasady
- `data_source.type: invented` jest zabronione. Ilustracje dekoracyjne: `none_decorative`, bez liczb.
- Alt: opis treści i wniosku (≤ 125–150 zn.), nie „obrazek”. Nazwy plików: opisowe, kebab-case.
- Każda liczba na grafice musi występować w finalnym tekście (sprawdza skrypt).

## Walidacja
`python scripts/seo.py validate-visuals --run <run>`

## Kryteria akceptacji / przerwania
`ok: true`. Rozbieżność wartości ⇒ popraw grafikę (nie tekst — tekst przeszedł fact-check).

## Przekazanie
→ technical-seo-agent (obrazy w meta.json: src, alt, width, height).
