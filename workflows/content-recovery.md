# Workflow: CONTENT RECOVERY

Diagnostyka spadków. Najpierw przyczyna, potem ewentualne zmiany treści.

1. **Zakres spadku** (GSC, 16 mies.): które URL-e/zapytania, od kiedy, kliknięcia vs wyświetlenia vs pozycja vs CTR.
   - spadek wyświetleń przy stałej pozycji ⇒ popyt/sezonowość
   - stałe wyświetlenia, spadek CTR ⇒ zmiany SERP (AI Overview, nowe funkcje), title/description
   - spadek pozycji ⇒ konkurencja, aktualizacja Google, jakość, kanibalizacja, technika
2. **Kontekst**: daty potwierdzonych aktualizacji (Google Search Status Dashboard), zmiany w serwisie
   (migracje, szablony, robots, canonicale), zmiany śledzenia, sezonowość r/r.
3. **Technika najpierw**: URL Inspection (indeksacja, canonical wybrany przez Google), robots, kody HTTP, renderowanie.
4. **Kanibalizacja**: naprzemienne URL-e dla tych samych zapytań w GSC.
5. **Konkurencja i SERP**: co się zmieniło w TOP10 (jeśli dane SERP dostępne historycznie lub ręcznie).
6. **Treść**: CONTENT_AUDIT dla dotkniętych URL-i.
7. Raport `14-monitoring/recovery.md`: hipotezy z dowodami i poziomem pewności, plan działań w kolejności
   (technika → kanibalizacja → treść), metryki sukcesu, czego NIE robić (np. masowe przepisywanie bez dowodu).
