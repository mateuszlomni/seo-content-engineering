# Metodyka kanibalizacji

## Sygnały
1. **Pokrycie on-page** (skrypt): część tematów frazy głównej obecna w title/H1/slug/H2 istniejących URL-i.
   Heurystyka na przedrostkach słów (5 znaków, polska fleksja) — wskazuje kandydatów, nie rozstrzyga.
   Bez pobrania stron dostępny jest tylko slug (`evidence_level: slug_only`) — słabszy dowód.
2. **GSC** (najmocniejszy): URL-e z wyświetleniami dla rodziny zapytań; naprzemienność URL-i w czasie.
3. **Intencja i typ strony**: kategoria/produkt (transakcyjna) vs artykuł (informacyjna) — ta sama fraza
   może uzasadniać dwie strony, jeśli intencje są rozłączne i strony do siebie linkują.

## Decyzje
| Sytuacja | Decyzja |
|---|---|
| Brak pokrycia | CREATE_NEW |
| Częściowe pokrycie, inny kąt | CREATE_NEW z rozgraniczeniem zakresu + link |
| Jeden URL, ta sama intencja, duże pokrycie | UPDATE_EXISTING |
| Jeden URL, ta sama intencja, brakujące podtematy | EXPAND_EXISTING |
| ≥2 URL-e walczą o te same zapytania | MERGE (+301 na najsilniejszy) |
| Różne intencje na jednej stronie / nakładanie typów | SPLIT |
| Temat pokryty, brak potencjału biznesowego | DO_NOT_PUBLISH |

Najsilniejszy URL przy MERGE: ruch i linki (GSC, narzędzia linkowe), dopasowanie intencji, historia.
Każda decyzja wymaga uzasadnienia z URL-ami i danymi. Zmiany struktury (301, usunięcia) wykonuje człowiek.
