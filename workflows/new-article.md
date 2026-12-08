# Workflow: NEW ARTICLE

Pełny przebieg z bramkami. `R=runs/<project>/<run_id>`, `C=projects/<project>/project.config.yaml`.
Każdy krok kończy się `state stage --stage <x> --status done` (skrypt odmówi, jeśli warunki nie są spełnione).

## 0. Przygotowanie
```bash
python scripts/seo.py validate-config $C
python scripts/seo.py integrations --config $C          # co jest dostępne, jakie fallbacki
python scripts/seo.py state init --run $R --project <id> --mode NEW_ARTICLE --topic "<fraza>" --config $C
```

## 1. Research (równolegle, 4 agentów)
| Agent | Wynik |
|---|---|
| seo-research-agent | 01-research/keywords.json |
| serp-intelligence-agent | 01-research/serp.json (lub UNAVAILABLE) |
| competitor-analysis-agent (po SERP) | 01-research/competitors.json |
| search-intent-agent (po SERP i konkurencji) | 01-research/intent.json |

Brak danych SERP ⇒ kontynuuj; luka trafia do `data_gaps` i do briefu. Nie zgaduj.

## 2. Kanibalizacja
cannibalization-agent: `inventory` → `cannibalization` → decyzja + uzasadnienie.
- `UPDATE_EXISTING / EXPAND_EXISTING` ⇒ przełącz na workflows/content-update.md (nowy run).
- `MERGE` ⇒ rekomendacja dla człowieka (301, konsolidacja) — STOP do decyzji.
- `DO_NOT_PUBLISH` ⇒ raport, koniec.

## 3. Strategia → 4. Brief
content-strategist → content-brief-agent →
```bash
python scripts/seo.py validate-brief $R/04-brief/brief.json --render $R/04-brief/brief.md
```

## ⛔ BRAMKA 1: akceptacja briefu
Pokaż `brief.md`, ostrzeżenia, braki danych, pytania do właściciela. Zakończ turę pytaniem o akceptację.
Gdy użytkownik jednoznacznie zaakceptuje:
```bash
python scripts/seo.py state approve --run $R --gate brief_approved --by "<osoba>" --quote "<dosłowne słowa>"
```
Prośba o zmiany ⇒ popraw brief ⇒ walidacja ⇒ ponownie bramka.

## 5. Pisanie modułowe
section-writer-agent — **osobne wywołanie na każdą sekcję** (00-intro, potem H2 po kolei).
Po każdej: `section-qc`. Na końcu `assemble`.

## 6. Edycja językowa → 7. Linkowanie wewnętrzne → 8. AEO/GEO
Każdy agent pracuje na `05-draft/article.md` i nie dodaje nowych twierdzeń.

## 9. Fact-check (niezależny subagent, nowy kontekst)
```bash
python scripts/seo.py extract-claims --run $R
# agent: weryfikacja → 06-factcheck/claim-ledger.json
python scripts/seo.py validate-ledger --run $R --check-links
```
BLOCKED ⇒ poprawki w tekście ⇒ **pełna** ponowna weryfikacja (nowa runda `scope: full`).

## 10. Audyt niezależny
```bash
python scripts/seo.py prepare-audit-packet --run $R
# agent independent-content-auditor (nowy kontekst) → 07-audit/audit-report.json
python scripts/seo.py cross-model-audit --run $R     # opcjonalnie, gdy dostępny drugi model
python scripts/seo.py score --run $R
```
- kod 0 ⇒ bramka `audit_passed` przyznana.
- kod 2 ⇒ cykl naprawczy: required_fixes → poprawki → fact-check (pełny) → nowy pakiet → nowy audyt.
- kod 3 ⇒ wyczerpane 3 cykle ⇒ przekaż człowiekowi z pełnym raportem.
Rozbieżność krytyczna między audytem głównym a cross-model ⇒ decyzja człowieka.

## 11. Grafiki (dopiero po audycie)
visual-content-agent → `validate-visuals`.

## 12. Technical SEO
technical-seo-agent → `meta.json` → `technical-check` (+ `--html` ze stagingu, jeśli jest).

## 13. Walidacja publikacji
```bash
python scripts/seo.py publication-gate --run $R
```
`READY_FOR_HUMAN_APPROVAL` ⇒ `13-publication/decision.md` dla człowieka.

## ⛔ BRAMKA 2: akceptacja końcowa (człowiek)
```bash
python scripts/seo.py state approve --run $R --gate final_approval --by "<osoba>" --quote "<dosłowne słowa>"
python scripts/seo.py publication-gate --run $R            # → APPROVED
python scripts/seo.py export --run $R --target <cms> --out-dir output/   # draft
```

## 14. Monitoring
`monitor-plan` → checkpointy 7/14/30/60/90 (content-performance-analyst).
