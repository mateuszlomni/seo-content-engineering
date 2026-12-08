# SEO Content Engineering System

Wieloagentowy system do planowania, pisania, weryfikacji, audytu, publikacji i monitorowania
treści SEO — jako **Claude Agent Skill** + subagenci i komendy Claude Code + deterministyczne
skrypty Pythona, które egzekwują bramki jakości.

Zasada projektowa: **model pisze i ocenia, skrypty pilnują reguł.** Wszystko, co da się
sprawdzić mechanicznie (akceptacja briefu związana z hashem pliku, statusy faktów, sprzeczne
liczby, niezależność audytu, limit cykli naprawczych, zakaz auto-publikacji), jest sprawdzane
kodem i kończy się kodem wyjścia `2`/`3`, którego agent nie może „przegadać”.

## Instalacja

```bash
./install.sh /ścieżka/do/projektu      # → projekt/.claude/{skills,agents,commands}
./install.sh --user                    # → ~/.claude/...
```

Wymagania: Python 3.9+ (instalator tworzy `.venv` z PyYAML). Opcjonalnie pakiet `anthropic`
dla audytu cross-model (`pip install anthropic` w `.venv` skilla; uwierzytelnienie: `ant auth login`
albo `ANTHROPIC_API_KEY`).

Potem:
1. `cp .claude/skills/seo-content-engineering/configs/project.config.template.yaml seo/projects/<id>/project.config.yaml` i uzupełnij.
2. Klucze API (opcjonalne) w zmiennych środowiskowych — wzór w `.env.example`. **Nigdy nie commituj `.env`.**
3. W Claude Code: `/seo-new-article "<fraza>" --project <id>` (lub inna komenda trybu).

## Struktura

| Katalog | Zawartość |
|---|---|
| `SKILL.md` | orkiestrator: zasady nadrzędne, tryby, pętla NEW_ARTICLE, CQS (progressive disclosure) |
| `agents/` | 17 subagentów Claude Code (frontmatter `name/description/tools`), każdy: zakres, wejścia, wyjścia, narzędzia, kryteria akceptacji, warunki przerwania, przekazanie |
| `workflows/` | 10 trybów: NEW_ARTICLE, CONTENT_UPDATE, CONTENT_AUDIT, CONTENT_GAP, TOPICAL_MAP, CONTENT_RECOVERY, CANNIBALIZATION, AI_VISIBILITY_AUDIT, INTERNAL_LINKING, INTERNATIONAL_SEO |
| `references/` | Google Search Central (stan na 2026-12-08), E-E-A-T, information gain, AEO/GEO, fact-checking, kanibalizacja, rubryka CQS, technical SEO, dane strukturalne/FAQ, hreflang, monitoring, integracje, kontrakty, CLI |
| `scripts/seo.py` + `scripts/seo_engine/` | CLI i moduły bramek (patrz `references/cli.md`) |
| `scripts/seo_engine/integrations/` | GSC, GA4, DataForSEO, Semrush, Ahrefs, Firecrawl, WordPress, PrestaShop (payload), Screaming Frog (import CSV), cross-model |
| `configs/` | szablon projektu, wagi CQS i limity, zakazane frazy PL/EN, polityka źródeł, workflow i bramki |
| `schemas/` | JSON Schema kontraktów (brief, claim-ledger, audit-report, serp, visuals, meta, monitoring…) |
| `templates/` | brief, meta sekcji, meta techniczne, decyzja publikacyjna, raport audytu i monitoringu, pytania do właściciela |
| `claude-code/commands/` | 10 komend slash, po jednej na tryb |
| `tests/` | 70 testów `unittest` (scenariusze błędów, kontrakt CLI, robots.txt) |
| `examples/` | projekt demo i pełny przebieg demo dla jednego artykułu |

## Przebieg NEW_ARTICLE (skrót)

```
research → SERP (lub jawne UNAVAILABLE) → konkurencja → intencja → kanibalizacja (decyzja + uzasadnienie)
→ strategia → BRIEF ──■ STOP: akceptacja człowieka (hash briefu)
→ sekcje po kolei + QC każdej sekcji (log) → złożenie → redakcja językowa → linkowanie → AEO/GEO
→ fact-check (osobny agent, claim-ledger) → audyt (osobny agent, paczka bez samooceny) → CQS ≥ 90?
   └─ nie: naprawa, max 3 cykle, potem człowiek
→ wizualizacje (dopiero po audycie) → technical SEO (zweryfikowane vs do sprawdzenia na produkcji)
→ publication gate ──■ STOP: final_approval człowieka → eksport jako DRAFT → monitoring 7/14/30/60/90 dni
```

## Testy

```bash
cd tests && ../.venv/bin/python -m unittest discover -s . -v
```

Pokryte scenariusze: brak danych SERP, nieprawidłowe źródło (AI jako źródło, dane wewnętrzne bez
potwierdzenia, sama Wikipedia, martwy link), sprzeczne statystyki i błędne obliczenia,
kanibalizacja (UPDATE/EXPAND/MERGE/SPLIT/CREATE_NEW, sitemap index, GSC), brak akceptacji briefu
(i zmiana briefu po akceptacji), nieudany audyt (próg, 4. porażka ⇒ człowiek, krytyczny błąd,
brak niezależności, wyciek samooceny, zawyżone oceny), brak płatnych integracji, próba publikacji
z błędem krytycznym (audyt, technical FAIL, edycja po akceptacji, zakazane frazy, YMYL bez eksperta).

## Ograniczenia (uczciwie)

- **Integracje** zostały napisane według publicznej dokumentacji dostawców i przetestowane na
  atrapach odpowiedzi (mock) — **nie na żywych kontach**. Przed produkcją wykonaj jedno wywołanie
  testowe każdej używanej integracji. Brak klucza ⇒ jawny fallback, nigdy zmyślone dane.
- PrestaShop: generowany jest payload XML; wysyłka przez Webservice jest po stronie użytkownika.
  Screaming Frog: tylko import eksportu CSV (brak API do sterowania crawlerem).
- **Akceptacja człowieka** jest zapisywana (osoba, dosłowny cytat, kanał, czas, SHA-256 pliku),
  ale skrypt nie potrafi kryptograficznie udowodnić, że kliknął człowiek — to zabezpieczenie
  proceduralne, nie uwierzytelnienie.
- Heurystyki tekstowe (polski stemming przez prefiks, wykrywanie twierdzeń regexami, nakładanie się
  tematów) są sitem dla agentów, nie wyrocznią — agenci muszą czytać tekst sami.
- **CQS** to wewnętrzna metryka redakcyjna, nie sygnał Google ani prognoza pozycji.
- Fakty o Google (np. wycofanie wyników rozszerzonych FAQ od 7.05.2026) są aktualne na
  2026-12-08 — `references/google-search-central.md` wymaga okresowego przeglądu.
- Nie ma gwarancji widoczności w AI Overviews / ChatGPT / Perplexity; GEO to hipotezy.
- System nie omija detektorów AI i nie służy do tego — redakcja językowa dotyczy jakości tekstu.

## Licencja

[MIT](LICENSE) © 2026 mateuszlomni
