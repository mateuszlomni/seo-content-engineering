# Workflow: INTERNATIONAL SEO

Adaptacja treści na inny rynek (to nie jest tłumaczenie 1:1).

1. Config: rynek docelowy w `market.additional_markets` (kraj, język, locale, url_prefix).
2. **Research od nowa dla rynku docelowego**: frazy w lokalnym języku (nie tłumaczenie fraz), SERP w kraju
   docelowym, lokalna konkurencja, intencja (może się różnić).
3. Kanibalizacja i struktura: ten sam temat w innej wersji językowej = alternatywa hreflang, nie kanibalizacja;
   ale dwie strony w tym samym języku dla różnych krajów wymagają realnych różnic (waluta, prawo, dostępność).
4. Brief rynkowy: lokalne jednostki, waluty, przepisy, normy, przykłady, źródła z rynku docelowego.
   ⛔ Bramka akceptacji briefu jak w NEW_ARTICLE.
5. Pisanie/adaptacja → edycja językowa przez native-level redaktora (zakazane zwroty dla języka:
   `configs/banned-phrases.<lang>.yaml`; dodaj plik, jeśli brak).
6. **Fact-check dla rynku docelowego** (ceny, prawo, dostępność produktów różnią się).
7. Technical: hreflang (pełne URL-e, wzajemność, self-reference, x-default, kody ISO 639-1 + ISO 3166-1),
   canonical na własną wersję językową, lang w HTML. Patrz references/international-seo.md.
8. Publikacja i monitoring per rynek (osobne właściwości/filtry w GSC).
