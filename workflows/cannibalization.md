# Workflow: CANNIBALIZATION

Analiza konkurujących URL-i w serwisie (bez pisania treści).

1. `inventory --fetch` (lub import Screaming Frog) + GSC `query,page` (16 mies.).
2. Dla każdej grupy zapytań: lista URL-i z wyświetleniami; naprzemienność w czasie (wymiar `date`) ⇒ silny sygnał.
3. `cannibalization` dla podejrzanych fraz; agent ocenia intencję i typ stron.
4. Decyzja per grupa: `MERGE` (+301 do najsilniejszego), `SPLIT` (rozgraniczenie intencji + linki),
   `UPDATE_EXISTING` (wzmocnienie jednej strony, deoptymalizacja drugiej), `canonical` (duplikaty techniczne),
   `noindex` tylko dla stron bez wartości w wynikach.
5. Raport `02-cannibalization/site-report.md`: grupy, dowody (dane GSC), decyzje, ryzyko, kolejność wdrożenia.
6. Wszystkie przekierowania/usunięcia to rekomendacje — wykonuje człowiek.

Metodyka: references/cannibalization-method.md.
