# Meta description: jak napisać opis strony do wyników Google

Meta description to opis strony, który proponujesz Google, ale to nie Ty decydujesz, czy trafi do wyników. Google tworzy fragment opisu (snippet) głównie z treści strony, a Twój opis wykorzystuje wtedy, gdy trafniej streszcza stronę. Pisz go więc jako krótkie, konkretne podsumowanie jednej podstrony, bez listy słów kluczowych i bez liczenia na sztywny limit znaków.

> **Najważniejsze wnioski**
> - Snippet powstaje głównie z treści strony; opis jest jednym z możliwych źródeł.
> - Google nie podaje limitu długości, ale w razie potrzeby przycina snippet, zwykle do szerokości ekranu urządzenia.
> - Każda strona potrzebuje własnego opisu z konkretnymi informacjami.

## Skąd Google bierze opis strony w wynikach?

Tekst pod tytułem w wynikach wyszukiwania to snippet. Według dokumentacji Google Search Central Google tworzy go przede wszystkim automatycznie z treści strony ([Google: Control your snippets in search results](https://developers.google.com/search/docs/appearance/snippet)). Meta description jest tylko jednym z możliwych źródeł: Google czasem go używa, jeśli opisuje stronę trafniej niż fragment wzięty z jej treści.

Ten sam adres może też dostać różne snippety dla różnych zapytań, bo Google dobiera fragment najlepiej pasujący do tego, czego szuka użytkownik. Inny opis w wynikach niż ten w kodzie strony nie musi więc oznaczać błędu.

Jak ten znacznik ma się do pozostałych elementów sekcji head, opisujemy w [przeglądzie meta tagów](https://www.demo-agencja.example/blog/meta-tagi-seo/).

## Jak długi powinien być meta description?

Google nie wyznacza limitu długości opisu. Dokumentacja mówi wprost, że opis może mieć dowolną długość, a snippet jest w wynikach przycinany w razie potrzeby, zwykle do szerokości ekranu urządzenia ([Google Search Central](https://developers.google.com/search/docs/appearance/snippet)).

Jeśli wtyczka SEO w Twoim CMS pokazuje czerwony pasek po przekroczeniu określonej liczby znaków, traktuj to jako sygnał, że koniec tekstu może zostać ucięty. Nie jest to reguła Google.

Wynika z tego jedna praktyczna zasada: najważniejszą informację umieść na początku. Nawet jeśli telefon utnie końcówkę, użytkownik zobaczy to, co istotne. Unikaj też skrajności w drugą stronę. W przykładach Google opis złożony z dwóch słów jest oznaczony jako zbyt krótki.

## Jak napisać dobry meta description?

Wytyczne Google sprowadzają się do tego, by opis trafnie streszczał konkretną stronę. Poniżej trzy zasady z dokumentacji. Podobnie myślisz o tytule strony, o czym piszemy w tekście [jak napisać tag title](https://www.demo-agencja.example/blog/jak-napisac-title/).

### Osobny opis dla każdej strony

Google zaznacza, że identyczne lub podobne opisy na wszystkich stronach serwisu nie są pomocne. Opis całej firmy pasuje do strony głównej i stron zbiorczych, a pozostałe podstrony powinny mieć własne. Jeśli brakuje Ci czasu na wszystkie, zacznij od najważniejszych adresów, na przykład strony głównej i najpopularniejszych podstron.

### Konkretne informacje zamiast listy słów kluczowych

Opis zbudowany z długiego ciągu słów kluczowych nie daje użytkownikowi jasnego obrazu strony i według Google rzadziej zostaje pokazany jako snippet. Wpisz konkretne informacje: przy artykule autora i datę publikacji, przy produkcie cenę albo producenta. Szablon dla karty produktu może wyglądać tak:

```html
<meta name="description" content="Kosiarka akumulatorowa [model]: szerokość koszenia [cm], pojemność kosza [l], cena [zł], producent [marka].">
```

### Opisy generowane automatycznie

W dużych serwisach opartych na bazie danych, takich jak sklepy z tysiącami produktów, Google uznaje programowe generowanie opisów za właściwe i do niego zachęca. Google dodaje, że dobre opisy są czytelne dla człowieka i zróżnicowane. Dlatego buduj je z danych konkretnej strony, a nie z jednego zdania, w którym zmienia się tylko nazwa produktu.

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

## Checklista przed publikacją opisu

Przed publikacją odpowiedz na pięć pytań. Każde wynika z wytycznych Google opisanych wyżej:

1. Czy opis dotyczy tej konkretnej strony i różni się od opisów innych podstron?
2. Czy najważniejsza informacja jest na początku, na wypadek przycięcia?
3. Czy zawiera konkretne informacje (autor, data, cena, producent), a nie listę fraz?
4. Czy opis jest konkretny i wystarczająco szczegółowy, a nie ogranicza się do dwóch ogólnych słów?
5. Czy reguły `nosnippet`, `max-snippet` lub `data-nosnippet` nie ograniczają snippetu bez powodu?

Przy kilkuset opisach ręczna kontrola zajmuje dużo czasu. Możesz wtedy sprawdzić je hurtowo, razem z tytułami i regułami dla robotów, na przykład w ramach [audytu SEO](https://www.demo-agencja.example/uslugi/audyt-seo/).
