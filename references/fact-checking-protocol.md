# Protokół fact-checkingu

## Co jest twierdzeniem do weryfikacji
Liczby, procenty, kwoty, daty, statystyki; definicje techniczne; porównania i superlatywy;
związki przyczynowo-skutkowe; wypowiedzi stron trzecich (Google, urzędy, producenci); przepisy prawa;
parametry produktów; porady (zwłaszcza YMYL); obliczenia. `extract-claims` znajduje kandydatów
heurystycznie — fact-checker czyta też cały tekst sam.

## Statusy
| Status | Znaczenie | Publikacja (istotne twierdzenie) |
|---|---|---|
| VERIFIED | źródło pierwotne potwierdza dokładnie w tym zakresie | OK |
| PARTIALLY VERIFIED | potwierdzona część / inny zakres / inny okres | tylko po dostosowaniu tekstu (`text_adjusted: true`) i tylko przy ryzyku `low` |
| UNVERIFIED | brak źródła | BLOKADA |
| OUTDATED | było prawdą, przestało | BLOKADA |
| CONTRADICTED | źródło mówi co innego | BLOKADA |

`material: true` = twierdzenie, od którego zależy decyzja/zrozumienie czytelnika (liczby, porady, fakty kluczowe).

## Wymagania wg poziomu ryzyka (configs/source-policy.yaml)
low: 1 źródło, wiek ≤36 mies. · medium: VERIFIED, 1 źródło, ≤24 mies. · high: VERIFIED, 2 źródła, ≤18 mies. ·
ymyl: VERIFIED, 2 źródła, ≤12 mies., recenzja eksperta (bramka `expert_review`).

## Procedura dla jednego twierdzenia
1. Znajdź źródło pierwotne (nie artykuł, który je cytuje). 2. Przeczytaj kontekst: zakres, populacja,
okres, metodologia, definicje. 3. Porównaj liczbę/jednostkę/walutę. 4. Sprawdź datę i czy nie ma nowszej
wersji. 5. Zapisz krótki dosłowny `evidence_quote` (≤25 słów). 6. Nadaj status i uzasadnienie.

## Obliczenia
Przelicz od zera z danych wejściowych; zapisz `calculation.expression` (np. `"3500 / 3.8 * 1.15"`) i
`expected` (liczba w tekście). Skrypt liczy ponownie (bezpieczny ewaluator: + − × ÷ ** round min max abs).

## Sprzeczne statystyki
To samo zjawisko w dwóch miejscach z różną wartością ⇒ ten sam `metric.key` (+ `scope`, `unit`).
Różne wartości ⇒ skrypt blokuje (CONTRADICTION). Uprawnione różnice (inny rok/rynek) rozróżnij przez `scope`.

## Związki przyczynowe
„X powoduje Y” wymaga źródła pokazującego przyczynowość, nie korelację. Inaczej przeformułuj
(„X wiąże się z Y”, „w badaniu Z zaobserwowano…”) i oznacz w `causal_claims_flagged`.

## Ponowny audyt po poprawkach
Każda zmiana `article.md` ⇒ hash się zmienia ⇒ `validate-ledger` blokuje ⇒ pełna nowa runda (`scope: full`).
Nie wolno tylko „przepiąć” hasha bez ponownej weryfikacji.
