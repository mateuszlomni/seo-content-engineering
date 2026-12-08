# Integracje

Zasada: używamy tylko integracji **włączonych w configu i z poświadczeniami w env**
(`seo.py integrations --config …`). Brak płatnego narzędzia ⇒ fallback, luka w `data_gaps`.
Klucze tylko w zmiennych środowiskowych (`.env.example`), nigdy w repozytorium.

**Status implementacji (uczciwie):** klienci API są napisani według publicznej dokumentacji dostawców i
przetestowani na atrapach (mock) — **nie** na żywych kontach. Przed pierwszym użyciem wykonaj jedno
wywołanie testowe i porównaj z aktualną dokumentacją dostawcy (endpointy i nazwy pól się zmieniają).

| Integracja | Moduł | Auth (env) | Co daje | Fallback |
|---|---|---|---|---|
| Google Search Console API | `integrations/google.py` `gsc_search_analytics`, `gsc_inspect` | `GSC_ACCESS_TOKEN` (OAuth, np. `gcloud auth application-default print-access-token`) | zapytania/strony/CTR/pozycje, URL Inspection | eksport CSV z UI |
| Google Analytics Data API | `google.ga4_report` | `GA4_ACCESS_TOKEN` | sesje organiczne, zaangażowanie, konwersje | eksport z UI |
| DataForSEO | `keyword_tools.dataforseo_serp`, `dataforseo_volume` | `DATAFORSEO_LOGIN/PASSWORD` | SERP TOP10, PAA, AI Overview, wolumeny | ręczne przechwycenie SERP |
| Semrush | `keyword_tools.semrush_phrase` | `SEMRUSH_API_KEY` | wolumen, KD, CPC | inne narzędzie / `unavailable` |
| Ahrefs API v3 | `keyword_tools.ahrefs_overview` | `AHREFS_API_TOKEN` | wolumen, KD | j.w. |
| Firecrawl | `keyword_tools.firecrawl_scrape` | `FIRECRAWL_API_KEY` (`FIRECRAWL_API_BASE`) | Markdown stron konkurencji | wbudowany fetch / WebFetch |
| Screaming Frog | `integrations/screaming_frog.py` | — (plik CSV) | pełny crawl | `inventory` z sitemap |
| Sitemap XML | `inventory.py` | — | lista URL-i, lastmod | — |
| WordPress REST | `integrations/wordpress.py` | `WP_USERNAME`, `WP_APP_PASSWORD` | szkic wpisu | eksport Markdown |
| PrestaShop Webservice | `integrations/prestashop.py` | `PRESTASHOP_WS_KEY` | payload XML strony CMS (bez wysyłki) | Markdown/HTML |
| Next.js / MDX / Markdown | `gate.export` | — | plik z frontmatter (`draft: true`) | — |
| Cross-model audit | `crossmodel.py` (oficjalne SDK `anthropic`) | `ant auth login` lub `ANTHROPIC_API_KEY`; `CROSSMODEL_MODEL` | drugi audyt innym modelem | brak ⇒ jawnie „niedostępne” |
| MCP servers | — | wg serwera | np. DataForSEO/Ahrefs/GSC MCP, jeśli podłączone w Claude Code | — |

## MCP
Jeśli w sesji Claude Code dostępne są serwery MCP (np. DataForSEO, Ahrefs, Search Console), agenci mogą
ich używać zamiast klientów HTTP — wynik zapisują w tych samych formatach (np. raw → `seo.py serp --dataforseo`).
Nie zakładaj obecności MCP — sprawdź listę narzędzi.

## Limity i warunki
- Jedno wywołanie = jedno żądanie; grupuj frazy w batchach.
- Pobieranie stron: generyczny User-Agent, robots.txt respektowany, ≥1 s między żądaniami do hosta.
- Nie omijaj paywalli, logowania, CAPTCHA. Nie scrapuj Google SERP bezpośrednio (niezgodne z warunkami) —
  używaj API z licencją lub ręcznego przechwycenia.
