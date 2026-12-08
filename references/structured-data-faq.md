# FAQ i dane strukturalne — decyzja rozdzielona

## 1. Widoczna sekcja FAQ (treść)
Dodaj tylko, gdy odpowiada na realne pytania spoza głównych sekcji. Źródła pytań (pole `source` w briefie):
`paa` (zaobserwowane PAA), `gsc` (zapytania pytające z GSC), `customer_questions` (od właściciela),
`autocomplete`, `keyword_research`, `audience_problem`. Każde z `source_evidence`.
Odpowiedzi: 1–3 zdania, zgodne z treścią główną (fact-checker sprawdza `faq_consistency`).
Nie dodawaj FAQ dla zwiększenia liczby słów; nie powtarzaj w FAQ treści sekcji.

## 2. Dane strukturalne (decyzja techniczna)
- **FAQPage**: Google wycofał wynik rozszerzony FAQ (nie wyświetla od 7.05.2026; dokumentacja usunięta
  15.06.2026 — patrz google-search-central.md). Znacznik nie da rich result; `technical-check` daje WARN.
  Dodawaj tylko ze świadomym, innym uzasadnieniem (np. wewnętrzna wyszukiwarka) i zapisz je w briefie.
- **HowTo**: wycofane w 2023.
- **Article/BlogPosting**: `headline`, `author` (prawdziwa osoba/organizacja), `datePublished`,
  `dateModified` przy aktualizacjach, `image`. Zgodne z widoczną treścią.
- **BreadcrumbList**: zgodny z nawigacją.
- Dane strukturalne nie są wymagane dla funkcji AI w Google.
Przed wdrożeniem sprawdź aktualną galerię: developers.google.com/search/docs/appearance/structured-data/search-gallery
