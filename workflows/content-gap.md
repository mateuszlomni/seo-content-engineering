# Workflow: CONTENT GAP

Cel: tematy/pytania, na które grupa docelowa szuka odpowiedzi, a serwis ich nie pokrywa (lub pokrywa słabo).

1. Inwentarz własny: `inventory --fetch` + GSC (zapytania z wyświetleniami bez dobrej strony docelowej:
   wysoka liczba wyświetleń, pozycja > 20, wiele URL-i dla jednego zapytania).
2. Popyt: frazy z narzędzi (jeśli dostępne) lub PAA/autocomplete/pytania klientów (od właściciela).
3. Konkurencja: tematy pokryte przez konkurentów z configu (sitemapy konkurentów — `inventory` z ich sitemap,
   z poszanowaniem robots.txt) — porównanie na poziomie tematów, nie kopiowanie.
4. content-strategist: lista luk `gap[] {topic, intent, evidence[], business_fit, existing_url|null,
   action: create|expand|ignore, priority}` w `03-strategy/content-gap.json`.
5. Każda luka z dowodem; bez wolumenu ⇒ priorytet z dopasowania biznesowego i sygnałów GSC, oznaczony.
6. Wynik dla człowieka: tabela priorytetów + rekomendowane kolejne runy NEW_ARTICLE/CONTENT_UPDATE.
