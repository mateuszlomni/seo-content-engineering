## Jak ograniczyć albo wyłączyć snippet?

Jeśli nie chcesz, żeby Google pokazywał opis tekstowy strony albo jej fragmentu, masz do dyspozycji trzy reguły ze specyfikacji robots meta tag ([Google Search Central: robots meta tag](https://developers.google.com/search/docs/crawling-indexing/robots-meta-tag)):

- `nosnippet` wyłącza snippet tekstowy i podgląd wideo dla strony. Według specyfikacji blokuje też użycie treści strony jako bezpośredniego wejścia dla AI Overviews i AI Mode.
- `max-snippet:[liczba]` ogranicza snippet do podanej liczby znaków. Wartość 0 działa jak `nosnippet`, a -1 oznacza, że długość wybiera Google.
- `data-nosnippet` to atrybut HTML, którym wykluczasz fragment strony. Działa tylko na elementach `span`, `div` i `section`.

```html
<meta name="robots" content="max-snippet:120">
<p>Ten akapit może trafić do snippetu. <span data-nosnippet>Ten fragment nie trafi.</span></p>
```

Gdy strona ma jednocześnie `max-snippet` i `nosnippet`, Google stosuje regułę bardziej restrykcyjną, czyli `nosnippet`. Wyłączenie snippetu ma swoją cenę: wynik bez opisu mówi użytkownikowi mniej o stronie, więc używaj tych reguł tylko z konkretnego powodu.
