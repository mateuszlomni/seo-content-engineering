# Workflow: TOPICAL MAP

Cel: architektura tematyczna (pillar + klastry) zgodna z produktami i intencjami.

1. Seed: produkty/usługi i cele z configu + główne encje branży (seo-research-agent).
2. Rozwinięcie: frazy, pytania, encje; grupowanie po **intencji i nakładaniu się wyników SERP**
   (gdy dane SERP są dostępne: zapytania z ≥3–4 wspólnymi URL-ami w TOP10 ⇒ jedna strona).
   Bez SERP: grupowanie semantyczne oznaczone `confidence: low`.
3. Mapowanie na istniejące URL-e (inventory + GSC) — unikamy dublowania (kanibalizacja).
4. content-strategist → `03-strategy/topical-map.json`: `clusters[] {pillar {topic, url|null},
   topics[] {topic, intent, funnel_stage, existing_url|null, action, priority, internal_links_to[]}}`.
5. Zasada: nie twórz osobnych stron dla drobnych wariantów zapytania; jedna strona = jedna intencja.
6. Wynik: mapa + macierz linkowania (pillar ↔ cluster, cluster ↔ cluster tylko gdy merytorycznie uzasadnione)
   + kolejka runów.
