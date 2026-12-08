# Technical SEO — lista kontrolna przed publikacją

Legenda: **L** = sprawdzane lokalnie przez `technical-check`; **P** = wymaga produkcji/stagingu (`PENDING_PRODUCTION`).

| Element | Tryb | Reguła |
|---|---|---|
| Title | L | obecny, unikalny w serwisie; ~50–60 zn. (WARN powyżej 65, bo Google przycina, nie limituje) |
| Meta description | L | obecna; ~120–160 zn. (WARN), opisuje stronę |
| URL / slug | L | ascii, małe litery, myślniki, ≤75 zn., bez kolizji z inwentarzem |
| Hierarchia nagłówków | L | dokładnie 1 H1, bez przeskoków poziomów |
| Canonical | L | absolutny, https, ta sama domena; self-canonical zwykle |
| Robots meta | L / P | brak `noindex` (L); robots.txt dopuszcza URL (P) |
| Indeksowalność | P | URL Inspection po publikacji |
| Linki wewnętrzne | L | liczba w limitach configu; cele w inwentarzu; opisowe anchory |
| Broken links | L* | `check-links` (wymaga sieci) |
| Dane strukturalne | L / P | JSON poprawny, schema.org, wymagane właściwości (L); Rich Results Test (P) |
| Obrazy | L | alt obecny i opisowy, nazwa opisowa, width/height (CLS) |
| Open Graph | L | og:title, og:description, og:image, og:url, og:type |
| Sitemap | P | URL obecny w sitemap.xml po publikacji |
| Hreflang | L / P | kody, self-reference, x-default, pełne URL-e (L); wzajemność (P) |
| Dostępność dla crawlerów | P | treść w HTML / wyrenderowanym DOM; brak blokady zasobów |
| Renderowanie | P | URL Inspection → wyrenderowany HTML; `technical-check --html` dla stagingu |
| Core Web Vitals | P | ryzyka: duże obrazy, embedy, kalkulatory JS; pomiar PSI/CrUX po ruchu |
| Kod HTTP | P | 200, bez łańcuchów przekierowań |

Element sprawdzony tylko częściowo raportuj jako `PENDING_PRODUCTION`, nie `PASS`.
