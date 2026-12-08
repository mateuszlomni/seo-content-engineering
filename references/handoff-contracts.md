# Kontrakty przekazywania danych

## Koperta `meta` (każdy plik JSON produkowany przez agenta)
```json
{"agent": "serp-intelligence-agent", "run_id": "20261208-meta-description", "created_at": "2026-12-08T10:00:00+00:00",
 "status": "OK | BLOCKED | NEEDS_HUMAN", "inputs": ["01-research/keywords.json"], "blockers": [], "data_gaps": []}
```
Agent kończy pracę: zapisuje plik → zwraca orchestratorowi ścieżkę, status, blokery, luki (bez treści pliku).

## Katalog runu
```
runs/<project>/<run_id>/
  state.json                         stan, bramki (z hashami), cykle naprawcze, historia
  01-research/  keywords.json serp.json competitors.json intent.json
  02-cannibalization/ inventory.json cannibalization-report.json [gsc-queries.csv]
  03-strategy/  strategy.json
  04-brief/     brief.json brief.md                         ← bramka brief_approved (hash brief.json)
  05-draft/     sections/NN-id.md + .meta.json, section-qc.jsonl, article.md  ← final_approval (hash)
  06-factcheck/ claim-ledger.candidates.json claim-ledger.json ledger-validation.json
  07-audit/     packet/ packet-manifest.json audit-report.json [audit-report.crossmodel.json] score.json
  08-edit/      language-report.json
  09-linking/   internal-links.json
  10-aeo/       aeo-report.json
  11-visuals/   visuals.json visuals-validation.json [pliki grafik]
  12-technical/ meta.json technical-report.json links.json
  13-publication/ publication-report.json decision.md
  14-monitoring/ plan.json day-XX.json
```

## Schematy (`schemas/`)
| Plik | Schemat | Walidowany przez |
|---|---|---|
| project.config.yaml | project-config.schema.json | `validate-config` |
| state.json | state.schema.json | każdy zapis stanu |
| keywords.json | keywords.schema.json | agent (opcjonalnie `minischema`) |
| serp.json | serp.schema.json | `serp` |
| brief.json | brief.schema.json | `validate-brief`, `state approve` |
| sections/*.meta.json | section-meta.schema.json | `section-qc` |
| claim-ledger.json | claim-ledger.schema.json | `validate-ledger` |
| audit-report.json | audit-report.schema.json | `score` |
| visuals.json | visuals.schema.json | `validate-visuals` |
| meta.json | technical-meta.schema.json | `technical-check` |
| monitoring snapshot | monitoring-snapshot.schema.json | `monitor-evaluate` |

## Kody wyjścia skryptów
0 OK · 2 BLOCKED (reguła blokuje) · 3 NEEDS_HUMAN (np. wyczerpane cykle) · 64 błąd użycia.

## Izolacja audytu
Do audytora trafia wyłącznie `07-audit/packet/` (manifest wymienia wykluczenia: section-qc, section meta,
raporty edytora/AEO, werdykty ledgera, poprzednie wyniki).
