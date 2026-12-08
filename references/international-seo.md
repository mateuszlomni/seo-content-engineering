# International SEO

- **Adaptacja, nie tłumaczenie**: research fraz i SERP na rynku docelowym; lokalne waluty, jednostki,
  prawo, dostępność produktów, przykłady, źródła.
- **Struktura URL**: podkatalogi (`/de/`), subdomeny lub ccTLD — decyzja właściciela; konsekwentnie.
- **Hreflang** (zweryfikowane w dokumentacji Google 2026-12-08): wzajemne odnośniki (inaczej ignorowane),
  self-reference, pełne URL-e, `x-default`, kody ISO 639-1 (+ ISO 3166-1 alpha-2). Metody: HTML, nagłówki HTTP, sitemap — wybierz jedną.
- **Canonical** każdej wersji wskazuje na nią samą (nie na wersję główną).
- **Treści dla tego samego języka w różnych krajach** (de-DE/de-AT) muszą realnie się różnić, gdy różni się oferta.
- **Język**: `lang` w `<html>`; zakazane zwroty dla języka w `configs/banned-phrases.<lang>.yaml` (utwórz plik dla nowego języka).
- **Monitoring** per rynek: filtr kraju w GSC, osobne baseline.
- Automatyczne przekierowania wg IP/języka przeglądarki utrudniają indeksację — zamiast tego baner z wyborem wersji.
