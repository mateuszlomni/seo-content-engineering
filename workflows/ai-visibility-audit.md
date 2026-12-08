# Workflow: AI VISIBILITY AUDIT

Analiza **mierzalnej** widoczności marki/treści w systemach AI. Bez obietnic i bez zgadywania.

1. Zestaw zapytań: z configu `monitoring.ai_visibility_prompts` lub uzgodniony z człowiekiem
   (10–30 promptów odpowiadających realnym potrzebom person; zapisz wersję zestawu).
2. Źródła pomiaru (tylko dozwolone):
   - Google AI Overviews: dane SERP (DataForSEO `ai_overview` z `references`) lub ręczne przechwycenie
     z datą, lokalizacją i urządzeniem.
   - Inne systemy (ChatGPT, Gemini, Perplexity, Copilot): ręczne odpytywanie przez człowieka lub
     narzędzia z oficjalnym API/zgodą regulaminu; zapis: data, model/wersja, tryb (z wyszukiwaniem/bez), lokalizacja, pełna odpowiedź, cytowane URL-e.
   - GA4: sesje z referrerów AI (np. domeny asystentów), jeśli śledzone.
   - Search Console: raporty dot. funkcji generatywnych AI, jeśli dostępne dla usługi.
3. Metryki: odsetek promptów ze wzmianką o marce, z linkiem do domeny, pozycja cytowania, zgodność
   faktów o marce (błędy = zadanie dla PR/treści). Odpowiedzi AI są niedeterministyczne — powtórz
   pomiar (np. 3×) i raportuj zakres.
4. aeo-geo-agent: rekomendacje treściowe (jednoznaczne definicje, encje, dane z kontekstem, aktualność),
   techniczne (indeksowalność, snippet dozwolony — warunek AI features w Google).
5. Raport `10-aeo/ai-visibility.md`: metodologia, wyniki, ograniczenia, rekomendacje. Bez gwarancji.
