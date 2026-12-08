# Workflow: CONTENT UPDATE

Aktualizacja istniejącego URL. Te same etapy i bramki co NEW_ARTICLE (`--mode CONTENT_UPDATE`), różnice:

1. **Stan wyjściowy**: pobierz aktualną treść URL (WebFetch / `inventory --fetch`) do
   `01-research/current.md`; z GSC pobierz zapytania i strony z 16 mies. (`gsc_search_analytics`,
   wymiary `query,page`, filtr `page`). To jest baseline do monitoringu.
2. **Dlaczego aktualizujemy** — wymagany sygnał: spadek (CONTENT_RECOVERY), nieaktualne fakty
   (freshness), nowe zapytania w GSC, decyzja kanibalizacyjna UPDATE/EXPAND/MERGE. Brak sygnału ⇒
   nie aktualizuj „bo minął czas”.
3. **Brief aktualizacji**: dla każdej sekcji `keep | rewrite | add | remove` + powód. Zachowaj
   fragmenty, które dobrze rankują (zapytania z GSC przypisane do sekcji). Slug/URL bez zmian,
   chyba że człowiek zdecyduje inaczej (wtedy plan 301).
4. **Fact-check obejmuje cały tekst**, nie tylko nowe fragmenty — stare twierdzenia też mogły się zdezaktualizować.
5. `meta.json`: `is_update: true`, `dateModified` w JSON-LD; nie zmieniaj `datePublished`.
6. Monitoring: baseline = ten sam URL przed zmianą (równe okno, te same dni tygodnia).
