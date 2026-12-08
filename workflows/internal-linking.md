# Workflow: INTERNAL LINKING

Optymalizacja linkowania dla sekcji serwisu lub klastra.

1. Inwentarz z linkami: Screaming Frog (`All Inlinks` export) lub `inventory --fetch` (tytuły/H) +
   ręczny crawl linków (WebFetch) dla analizowanej sekcji.
2. Mapa: strony priorytetowe (produkty/kategorie z configu `priority: high`, pillary), strony osierocone
   (0 linków przychodzących), głębokość kliknięć, anchory.
3. GSC: strony z wysokimi wyświetleniami i pozycją 8–20 — kandydaci do wzmocnienia linkami.
4. internal-linking-agent: `09-linking/site-plan.json`: `add[] {source_url, target_url, anchor, placement_hint, reason}`,
   `fix[] {source_url, issue: broken|redirect|generic_anchor|nofollow_internal, action}`, `orphans[]`.
5. Zasady: kontekstowe linki w treści > stopki; anchor opisowy; bez linkowania do URL-i kanibalizujących;
   limit nowych linków na stronę.
6. Wdrożenie wykonuje człowiek w CMS; po 30 dniach — porównanie w monitoringu.
