# Monitoring po publikacji

## Harmonogram (config `monitoring.checkpoints_days`, domyślnie 7/14/30/60/90)
| Dzień | Fokus |
|---|---|
| 7 | indeksacja (URL Inspection), PENDING_PRODUCTION z publikacji, renderowanie, sitemap |
| 14 | pierwsze wyświetlenia i zapytania; czy URL nie konkuruje z innym (kanibalizacja) |
| 30 | CTR vs pozycja, nowe zapytania, konwersje CTA, zaangażowanie |
| 60 | trend pozycji i kliknięć vs baseline, zmiany w SERP/konkurencji |
| 90 | ocena celu z `strategy.success_metrics`; decyzja: brak działań / aktualizacja / konsolidacja |

## Reguły interpretacji (`monitor-evaluate`)
- Porównuj równe okna (te same dni tygodnia), pamiętaj o opóźnieniu danych GSC (~2–3 dni).
- Brakujące dane = `null`, nie 0.
- Kontekst w `context.json`: potwierdzone aktualizacje Google (Search Status Dashboard), sezonowość (r/r),
  zmiany w serwisie (migracje, szablony), zmiany śledzenia. Przy sygnałach „high” są dołączane jako czynniki zakłócające.
- **Upływ czasu nie jest powodem aktualizacji.** Rekomendacja wymaga sygnału: brak indeksacji, niski CTR przy
  dobrej pozycji, spadek pozycji/kliknięć, kanibalizacja, nieaktualne fakty, nowe zapytania pasujące do intencji.

## Reguły domyślne
not_indexed (≥14 dni) · low_ctr (≥30 dni, >500 wyświetleń, CTR<1%, pozycja ≤10) · position_drop (≥5 pozycji) ·
traffic_drop (kliknięcia −30% vs baseline) · cannibalization · new_queries (≥5) · freshness flags.
Progi są punktem wyjścia — dostosuj do skali serwisu.
