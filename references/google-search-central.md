# Google Search Central — zweryfikowane ustalenia

Stan na **2026-12-08** (strony pobrane i przeczytane tego dnia). Dokumentacja Google zmienia się —
przed użyciem w audycie sprawdź aktualność (zwłaszcza dziennik „Latest documentation updates”).
Krótkie cytaty w cudzysłowie są dosłowne.

## Spis treści
1. AI Overviews / AI Mode
2. Helpful content, E-E-A-T, treści AI
3. Spam policies
4. Title links i snippety (meta description)
5. Dane strukturalne (FAQ wycofane)
6. Hreflang

## 1. Funkcje generatywnej AI w wyszukiwarce
Źródło: developers.google.com/search/docs/appearance/ai-features (wg dziennika zmian 2026-12-02 treść
konsolidowana do fundamentals/ai-optimization-guide).
- Z perspektywy Google optymalizacja pod generatywną AI to wciąż SEO: „SEO best practices continue to be relevant.”
- Nie są potrzebne specjalne pliki ani znaczniki: „You don't need to create new machine readable files, AI text files, markup, or Markdown.”
- „Structured data isn't required for generative AI search.”
- Warunek: strona zaindeksowana i kwalifikująca się do wyświetlenia **ze snippetem** (dyrektywy `nosnippet` mogą więc wykluczać).
- „There's no ideal page length.”
- Masowe generowanie stron głównie dla manipulacji rankingiem narusza politykę scaled content abuse.
**Konsekwencja dla systemu:** AEO/GEO = jasność treści + zwykłe SEO techniczne; llms.txt i podobne nie są
wymagane przez Google (mogą mieć znaczenie dla innych systemów — traktuj jako hipotezę).

## 2. Helpful, reliable, people-first content
Źródło: developers.google.com/search/docs/fundamentals/creating-helpful-content
- Samoocena: pytania o treść i jakość, o ekspertyzę, o doświadczenie strony; „people-first” vs „search engine-first”.
- **Who / How / Why**: kto stworzył (autorstwo, byline), jak powstało (w tym ujawnienie użycia AI, gdy czytelnik by tego oczekiwał), po co (przede wszystkim by pomóc ludziom).
- Masowa generacja tekstu AI bez nadzoru i kuracji to „little to no effort”.
- Brak preferowanej liczby słów — Google wprost: piszesz pod liczbę słów? „(No, we don't.)”
- Fabrykowanie profili autorów (np. zdjęcia generowane AI) to forma wprowadzania w błąd.

## 3. Spam policies
Źródło: developers.google.com/search/docs/essentials/spam-policies
- Scaled content abuse: wiele stron generowanych głównie w celu manipulowania rankingiem, nie pomocy użytkownikom (niezależnie od metody produkcji).
- Site reputation abuse: publikowanie treści stron trzecich głównie z powodu sygnałów rankingowych hosta (w EOG zmiana od sierpnia 2026).
- Wg dziennika zmian (maj 2026) polityki spamu dotyczą też odpowiedzi generatywnych AI.

## 4. Title links i snippety
- Title: brak limitu długości `<title>`; Google przycina do szerokości urządzenia. Unikaj szablonowych tytułów i upychania fraz. (appearance/title-link)
- Snippet: Google „primarily uses the content on the page” do automatycznego wyboru snippetu; meta description jest używana, gdy lepiej opisuje stronę. Brak limitu długości meta description; przycinanie do szerokości urządzenia. (appearance/snippet)
- Kontrola: `nosnippet`, `max-snippet:[number]`, atrybut `data-nosnippet`.
**Konsekwencja:** długości w systemie (title ~50–60 zn., description ~120–160 zn.) to wytyczne redakcyjne (WARN), nie reguły Google (nie FAIL).

## 5. Dane strukturalne
- Galeria wyników (search-gallery) obejmuje m.in.: Article, Breadcrumb, Carousel, Dataset, Discussion forum, Event, Image metadata, Job posting, Local business, Organization, Product, Profile page, Q&A, Recipe, Review snippet, Software app, Video i inne. **FAQ nie występuje.**
- Dziennik zmian: 2026-05-08 „Deprecating the FAQ rich result feature” — od 7 maja 2026 nie jest wyświetlany; 2026-06-15 dokumentacja FAQ usunięta.
- HowTo rich results wycofane w 2023 r.
- Dane strukturalne nie są wymagane do funkcji AI (pkt 1).
**Konsekwencja:** widoczna sekcja FAQ — tak, jeśli wnosi wartość; znacznik FAQPage dla rich results — nie.

## 6. Hreflang
Źródło: developers.google.com/search/docs/specialty/international/localized-versions
- Wzajemność: jeśli dwie strony nie wskazują na siebie nawzajem, tagi są ignorowane.
- Każda wersja wymienia siebie i wszystkie pozostałe; URL-e w pełni kwalifikowane.
- `x-default` dla braku dopasowania; kody: ISO 639-1 + opcjonalnie ISO 3166-1 alpha-2 (np. `es-419` nieobsługiwane).
- Trzy równoważne metody: `<link>` w HTML, nagłówek HTTP, sitemap.
