# Decyzja publikacyjna — „Meta description” (demo-agencja)

**Status: NIE PUBLIKOWAĆ — potrzebna decyzja i dane właściciela** (`score` exit 3, `publication-gate` exit 2)

## Co jest gotowe
- Fakty: 43 twierdzenia, runda 2 pełna — 40 VERIFIED, 2 PARTIALLY VERIFIED (porady redakcyjne, niemateriałowe), 1 UNVERIFIED (opinia), 0 sprzecznych. Runda 1 wykryła 4 błędy; poprawione.
- Technika: 11 PASS, 0 FAIL, 9 do sprawdzenia po wdrożeniu (indeksacja, robots.txt, sitemap, CWV, render, Rich Results Test…).
- Język: 0 uwag lintera, gęstość frazy 1,4%.

## Dlaczego nie
| Blokada | Źródło |
|---|---|
| CQS 65/100 < 90 (niezależny audytor) | `07-audit/score.json` |
| Information gain 5/15 — tekst to głównie parafraza dokumentacji Google | audytor |
| E-E-A-T 4/10 — brak prawdziwego autora (`author_profiles` puste) | audytor + `technical-check` WARN |
| Akceptacja briefu była SYMULOWANA (demo) | `state.json` |
| Grafika przygotowana przed zaliczeniem audytu | `validate-visuals` |

## Pytania do właściciela (bez odpowiedzi nie da się podnieść oceny bez zmyślania)
1. Kto jest autorem/recenzentem (prawdziwa osoba, bio, doświadczenie)?
2. Czy są zanonimizowane dane CTR z GSC przed/po zmianie opisów (za zgodą klienta) albo własny test?
3. Co dokładnie obejmuje usługa „Audyt SEO” (do konkretnego CTA)?

## Co może zrobić autor bez właściciela (następny cykl naprawczy, 2/3)
Złagodzić lead, dodać definicję i instrukcję dla WordPressa, uzupełnić `max-snippet`, odpowiedzieć źródłowo na „czy wpływa na pozycje”, poprawić title/meta description, zamienić kalki językowe, dodać daty dostępu do źródeł. Po poprawkach: pełny fact-check → nowa paczka → nowy audyt.
