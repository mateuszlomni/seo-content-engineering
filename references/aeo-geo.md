# AEO, GEO i Google AI Overviews — bez mitów

## Co wiemy (źródła: references/google-search-central.md)
- Google: do funkcji AI w wyszukiwarce nie są potrzebne specjalne pliki ani znaczniki; obowiązują zwykłe
  praktyki SEO; strona musi być zaindeksowana i móc mieć snippet.
- Brak „idealnej długości strony”.

## Czego NIE obiecujemy i nie zakładamy
- Cytowania w AI Overviews, ChatGPT, Gemini, Perplexity, Copilot — nie są gwarantowane przez żadną technikę.
- llms.txt, „AI-friendly markup”, specjalne formaty — Google ich nie wymaga; dla innych systemów to
  niepotwierdzone hipotezy. Można stosować świadomie jako eksperyment, z pomiarem, nigdy jako „czynnik rankingowy”.
- Nie tworzymy osobnych stron dla drobnych wariantów pytań (ryzyko scaled content abuse).

## Co robimy (dobre dla ludzi i maszyn)
1. **Odpowiedź najpierw**: 1–2 zdania odpowiedzi bezpośrednio po pytaniu/nagłówku, potem rozwinięcie.
2. **Definicje**: „X to [kategoria], który/która [cecha odróżniająca].”
3. **Samodzielne fragmenty**: akapit zrozumiały bez kontekstu (nazwa encji zamiast „to/ono”).
4. **Hierarchia nagłówków**: H2 = pytanie/temat, H3 = podtemat; bez przeskoków poziomów.
5. **Tabele porównawcze**: gdy ≥2 opcje × ≥2 cechy.
6. **Liczby z kontekstem**: wartość + jednostka + okres + źródło.
7. **Encje i relacje**: jednoznaczne nazwy, relacje wprost.
8. **Oryginalna informacja** (Information Gain) — jedyny trwały powód, by ktokolwiek nas cytował.
9. **Technika**: indeksowalność, brak `nosnippet` na kluczowych treściach, treść w wyrenderowanym HTML.

## Pomiar (AI VISIBILITY AUDIT)
Tylko dozwolone i powtarzalne metody, z datą, modelem, lokalizacją; wynik to próbka (odpowiedzi AI są
niedeterministyczne). Szczegóły: workflows/ai-visibility-audit.md.
