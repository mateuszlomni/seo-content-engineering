# Brief: Meta description: jak napisać opis strony do wyników Google

> **STATUS: CZEKA NA AKCEPTACJĘ.** Pisanie nie rozpocznie się bez jednoznacznej akceptacji tego briefu.

**Cel:** Pomóc osobie edytującej stronę w CMS napisać opis strony, który Google może pokazać w wynikach, i zrozumieć, kiedy Google go nie użyje. Cel biznesowy: zapytania o audyt SEO.  
**Intencja:** informational — SERP niedostępny (brak integracji). Intencja wnioskowana z modyfikatorów fraz wspierających ('jak napisać') i z typu treści dokumentacji Google; do weryfikacji, gdy będzie zrzut SERP.  
**Persona:** marketer · **Etap lejka:** awareness  
**Decyzja kanibalizacyjna:** CREATE_NEW — Przegląd /blog/meta-tagi-seo/ (overlap 0.45, risk medium) ma jedną sekcję o opisie; nowy artykuł pogłębia temat, linki w obie strony. Brak GSC — kontrola po 30 dniach.

## Metadane

| Pole | Wartość |
|---|---|
| Title | Meta description: jak napisać opis, który Google pokaże (55 zn.) |
| Meta description | Kiedy Google pokazuje meta description, a kiedy tworzy opis sam? Długość, zasady pisania, przykłady i reguły nosnippet oraz max-snippet. (136 zn.) |
| Slug | `meta-description` |
| H1 | Meta description: jak napisać opis strony do wyników Google |
| Fraza główna | meta description |

## Frazy wspierające

| Fraza | Źródło | Wolumen |
|---|---|---|
| jak napisać meta description | audience_problem | niedostępny (unavailable) |
| długość meta description | audience_problem | niedostępny (unavailable) |
| opis strony w wynikach google | audience_problem | niedostępny (unavailable) |

## Encje

- **snippet (fragment opisu w wynikach)** (concept) — to, co faktycznie widzi użytkownik
- **nosnippet** (directive) — wyłącza snippet
- **max-snippet** (directive) — ogranicza długość snippetu
- **data-nosnippet** (html_attribute) — wyklucza fragment strony
- **Google Search Central** (organization) — źródło pierwotne

## Struktura

### H2: Skąd Google bierze opis strony w wynikach?  `skad-opis`

- **Cel:** Wyjaśnić, że opis w wynikach to snippet tworzony głównie z treści strony
- **Pytania:** Czy Google zawsze pokazuje mój meta description? / Dlaczego Google zmienia opis mojej strony?
- Twierdzenie `B1`: Google tworzy snippet głównie z treści strony → źródła: S1
- Twierdzenie `B2`: Meta description bywa używany, gdy opisuje stronę trafniej niż jej treść → źródła: S1
- Twierdzenie `B3`: Snippet może się różnić w zależności od zapytania → źródła: S1

### H2: Jak długi powinien być meta description?  `dlugosc`

- **Cel:** Obalić mit sztywnego limitu znaków
- **Pytania:** Ile znaków może mieć meta description?
- Twierdzenie `B4`: Brak limitu długości; snippet jest przycinany do szerokości urządzenia → źródła: S1

### H2: Jak napisać dobry meta description?  `jak-napisac`

- **Cel:** Zasady pisania oparte na wytycznych Google
- **Pytania:** Jak napisać meta description?
- Twierdzenie `B5`: Identyczne opisy na wielu stronach nie pomagają → źródła: S1
- Twierdzenie `B6`: Długie ciągi słów kluczowych rzadziej trafiają do snippetu → źródła: S1
- Twierdzenie `B7`: Programowe generowanie opisów jest dopuszczalne w dużych serwisach → źródła: S1

#### H3: Osobny opis dla każdej strony  `unikalny-opis`

- **Cel:** Unikalność
- **Pytania:** Czy wszystkie strony mogą mieć ten sam opis?

#### H3: Konkretne informacje zamiast listy słów kluczowych  `konkretne-fakty`

- **Cel:** Treść opisu
- **Pytania:** Co wpisać do meta description?

#### H3: Opisy generowane automatycznie  `duze-serwisy`

- **Cel:** Skala
- **Pytania:** Jak tworzyć opisy dla tysięcy produktów?

### H2: Jak ograniczyć albo wyłączyć snippet?  `kontrola`

- **Cel:** Reguły nosnippet, max-snippet, data-nosnippet
- **Pytania:** Jak zablokować wyświetlanie opisu w Google?
- Twierdzenie `B8`: nosnippet wyłącza snippet i wejście do AI Overviews/AI Mode → źródła: S2
- Twierdzenie `B9`: max-snippet:0 = nosnippet; -1 = Google wybiera długość → źródła: S2
- Twierdzenie `B10`: data-nosnippet działa na span, div, section → źródła: S2

### H2: Checklista przed publikacją opisu  `checklista`

- **Cel:** Zamienić wytyczne w kroki do sprawdzenia
- **Pytania:** Jak sprawdzić, czy opis jest dobry?

## Information Gain

- [available] **decision_framework** — Checklista: każda wytyczna Google zamieniona w pytanie kontrolne tak/nie
- [available] **synthesis_of_primary_sources** — Połączenie zasad pisania opisu (S1) z regułami kontroli snippetu (S2) w jednym miejscu
- [needs_owner] **case_study** — Dane CTR przed/po zmianie opisów u klientów agencji

## Źródła

- `S1` [Control your snippets in search results](https://developers.google.com/search/docs/appearance/snippet) — primary, Google Search Central
- `S2` [Robots meta tag, data-nosnippet, and X-Robots-Tag specifications](https://developers.google.com/search/docs/crawling-indexing/robots-meta-tag) — primary, Google Search Central

## Linkowanie wewnętrzne

- przegląd meta tagów → https://www.demo-agencja.example/blog/meta-tagi-seo/ (sekcja `skad-opis`): kontekst + zapobieganie kanibalizacji (link w obie strony)
- jak napisać tag title → https://www.demo-agencja.example/blog/jak-napisac-title/ (sekcja `jak-napisac`): kolejny element wyniku wyszukiwania
- audyt SEO → https://www.demo-agencja.example/uslugi/audyt-seo/ (sekcja `checklista`): CTA usługowe

## CTA

- Zamów audyt SEO (service_link, sekcja `checklista`)

## Grafiki i tabele (realizacja po audycie)

- `V1` table: Porównanie reguł kontroli snippetu — dane: S2

## FAQ


**Dane strukturalne:** Article, BreadcrumbList; FAQPage: nie — Brak sekcji FAQ; FAQPage nie daje wyników rozszerzonych w Google (wycofane od 7.05.2026). Article + BreadcrumbList zgodnie z konfiguracją projektu.

## Ryzyka merytoryczne

- Sugerowanie, że meta description wpływa na pozycje → Nie twierdzić tego; źródło S1 nie mówi nic o rankingu
- Podawanie 'limitu 160 znaków' jako reguły Google → Cytować S1: brak limitu, przycinanie do szerokości urządzenia

## Pytania do właściciela / eksperta

- Czy agencja ma zanonimizowane dane CTR z GSC przed i po zmianie opisów u klienta (za zgodą klienta)? — Information gain: case study zamiast samych wytycznych
- Kto jest autorem artykułu (prawdziwa osoba z bio)? — E-E-A-T: w konfiguracji brak author_profiles

## Długość

Pięć pytań użytkownika (skąd opis, długość, jak pisać, jak kontrolować, jak sprawdzić) — każda sekcja odpowiada na jedno; bez historii meta tagów i porad o innych elementach strony.

## Braki danych

- SERP niedostępny (brak integracji i zrzutu ręcznego)
- Wolumeny fraz niedostępne
- GSC niedostępne — nakładanie się zapytań niezmierzone
- Brak prawdziwego autora w konfiguracji projektu

---
Aby zaakceptować, odpowiedz w czacie jednoznacznie, np. „Akceptuję brief”. Zmiana briefu po akceptacji unieważnia akceptację.
