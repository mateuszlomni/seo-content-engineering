# Information Gain — katalog i reguły

Information Gain = to, co czytelnik dostaje u nas, a czego nie dostaje w istniejących wynikach.
Wymagany ≥1 element o statusie `available` (inaczej `score` obcina wymiar information_gain do 7/15).

| Typ (`brief.information_gain[].type`) | Przykład | Wymaga od właściciela |
|---|---|---|
| original_research | ankieta klientów, analiza zgłoszeń serwisowych | dane + metodologia + zgoda na publikację |
| own_calculation | koszt w 3 scenariuszach z jawnymi założeniami | nic (ale założenia muszą mieć źródła) |
| calculator | interaktywny kalkulator | specyfikacja + wdrożenie w CMS |
| case_study | wdrożenie u klienta | zgoda klienta, dane przed/po |
| product_comparison | tabela parametrów z kart producentów | — |
| sales_data | najczęściej wybierane warianty | dane sprzedażowe |
| own_test | pomiar, test praktyczny | protokół testu, zdjęcia, daty |
| expert_experience | komentarz eksperta firmy | prawdziwa osoba, autoryzacja wypowiedzi |
| product_data | dane z produktu/aplikacji | eksport, okres |
| original_chart | wykres z danych publicznych lub własnych | — |
| practical_example | przykład krok po kroku na realnym przypadku | — |
| interactive | checklista, quiz decyzyjny | wdrożenie |
| synthesis_of_primary_sources | zebranie rozproszonych przepisów/dokumentacji w jednym miejscu z odnośnikami | — |
| decision_framework | drzewo decyzji „kiedy X, kiedy Y” oparte na źródłach | — |

## Zakazy
Nie wymyślaj: badań, ankiet, klientów, case studies, cytatów, wyników testów, „naszych doświadczeń”,
danych firmowych. Potrzebne ⇒ `owner_questions` z konkretem: jakie dane, okres, format, kto zatwierdza.

## Jak formułować pytania do właściciela
Źle: „Czy macie jakieś dane?” Dobrze: „Czy możecie podać liczbę zgłoszeń reklamacyjnych dot. X w 2025 r.
z podziałem na przyczyny (CSV lub tabela)? Użyjemy jej w sekcji ‚Najczęstsze usterki’ jako własnych danych,
z adnotacją o okresie i liczbie przypadków. Blokujące: nie — bez danych sekcja opiera się na dokumentacji producenta.”
