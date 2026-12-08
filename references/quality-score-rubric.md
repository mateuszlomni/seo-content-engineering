# Content Quality Score — rubryka (0–100)

Wewnętrzna metryka redakcyjna. Nie jest wynikiem Google i nie przewiduje pozycji.
Próg akceptacji: 90. Krytyczny błąd (factual/legal/technical/safety/cannibalization) blokuje zawsze.

| Wymiar | Max | Pełna ocena gdy… | Typowe obniżenia |
|---|---|---|---|
| search_intent | 15 | format i odpowiedź pasują do intencji i persony; odpowiedź od pierwszego akapitu | wstęp bez odpowiedzi (−3), zły format (−5), mieszanie intencji (−5) |
| credibility | 20 | istotne twierdzenia VERIFIED ze źródeł pierwotnych, aktualne, bez przesady | każde słabe źródło (−2), niejasne liczby (−3), halucynacja = krytyczny |
| information_gain | 15 | ≥1 realny element IG, którego brak w TOP10 | tylko synteza ogólników (≤7) |
| completeness | 10 | wszystkie pytania z briefu i pytania następcze | brak pytania z briefu (−2 każde) |
| eeat | 10 | prawdziwy autor, metodologia, doświadczenie z dowodem | brak autora (−4), wymyślone doświadczenie = krytyczny |
| readability | 10 | jasny język, rytm, struktura, brak zwrotów zakazanych | zakazane zwroty (cap 7), ściany tekstu (−2) |
| semantic_seo | 5 | encje nazwane i powiązane, naturalne warianty fraz | upychanie (−3) |
| internal_linking | 5 | linki kontekstowe, opisowe anchory, w limitach | poniżej minimum (cap 2) |
| technical_seo | 5 | poprawne nagłówki, meta, slug, alt w tekście | FAIL w technical-check (cap 2) |
| aeo_geo | 5 | bezpośrednie odpowiedzi, samodzielne fragmenty, tabele gdzie trzeba | odpowiedzi ukryte w akapitach (−2) |

## Zasady oceniania
- Każdy wymiar: uzasadnienie + dowód (cytat/lokalizacja). Brak dowodu = ocena nie liczy się jako wiarygodna.
- Wątpliwość rozstrzygaj na niekorzyść tekstu i dopisz wymaganą poprawkę.
- `score` liczy sumę samodzielnie (nie ufa sumie audytora) i stosuje limity (caps) z `configs/scoring.yaml`,
  gdy automatyczne kontrole przeczą ocenie.
- Idealny wynik we wszystkich wymiarach generuje ostrzeżenie „podejrzany”.
- Maks. 3 automatyczne cykle naprawcze, potem człowiek.
