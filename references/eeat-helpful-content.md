# E-E-A-T i treści pomocne — jak to stosować w systemie

E-E-A-T (Experience, Expertise, Authoritativeness, Trust) to rama z wytycznych dla oceniających jakość
Google, nie pojedynczy czynnik rankingowy. W systemie przekładamy ją na sprawdzalne elementy:

| Element | Gdzie w workflow | Jak sprawdzić |
|---|---|---|
| **Who** — prawdziwy autor z kompetencjami | config `brand.author_profiles`; JSON-LD `author` | auditor: czy autor istnieje i pasuje do tematu; technical: autor nie „admin/AI” |
| **How** — metoda powstania | sekcja metodologii przy własnych obliczeniach/testach; ujawnienie użycia AI, gdy czytelnik by tego oczekiwał | auditor |
| **Why** — dla ludzi | brief: cel = rozwiązanie problemu persony, nie wolumen frazy | auditor (search_intent, information_gain) |
| Experience | dane/zdjęcia/testy właściciela (`owner_questions`) — nigdy wymyślone | fact-check: `owner_confirmation` |
| Expertise | terminologia, precyzja, poprawność | fact-check + auditor |
| Trust | źródła pierwotne, aktualność, brak przesady, jasne ograniczenia | ledger (status, wiek źródeł) |

## Treści tworzone z pomocą AI
Google ocenia jakość, nie metodę; problemem jest masowa produkcja bez nadzoru (scaled content abuse).
W tym systemie gwarancją nadzoru są: brief zatwierdzany przez człowieka, niezależny fact-check,
niezależny audyt i akceptacja końcowa człowieka. Nie generuj seryjnie stron na warianty fraz.

## Sygnały ostrzegawcze (auditor obniża E-E-A-T / credibility)
- ogólniki bez danych, „eksperci twierdzą” bez nazwiska i źródła
- obietnice wyników („gwarantujemy”), przesadne superlatywy
- brak dat przy danych zmiennych w czasie
- porady YMYL bez zastrzeżeń i bez eksperta
- autor bez związku z tematem; wymyślone doświadczenia („testowaliśmy…” bez dowodu)
