# Demo: NEW_ARTICLE „meta description” (2026-12-08)

Projekt: fikcyjna agencja `demo-agencja.example` ([demo-project/project.config.yaml](demo-project/project.config.yaml)),
serwis offline w [demo-project/site/](demo-project/site/). Run: [demo-run/run/](demo-run/run/).
Odtworzenie: `examples/demo-run/replay.sh <pusty-katalog>` (wyniki agentów odtwarzane z nagrania).

**Wynik końcowy: artykuł NIE został dopuszczony do publikacji** — i to jest poprawne zachowanie systemu.

| Etap | Co się stało | Dowód |
|---|---|---|
| Integracje | brak kluczy → wszystkie płatne narzędzia z fallbackiem | `integrations` |
| SERP | jawne `UNAVAILABLE` + alternatywy, zero zmyślonych danych | `01-research/serp.json` |
| Wolumeny | `volume: null`, `volume_status: unavailable` | `04-brief/brief.json` |
| Kanibalizacja | wykryto `/blog/meta-tagi-seo/` (overlap 0,45, ryzyko medium) → CREATE_NEW + linki w obie strony + kontrola GSC po 30 dniach | `02-cannibalization/report.json` |
| Brief | walidacja OK; **pisanie zablokowane bez akceptacji** (exit 2); akceptacja SYMULOWANA `--demo` | `04-brief/brief.md`, `state.json` |
| Pisanie | 6 sekcji, każda z QC w logu | `05-draft/section-qc.jsonl` |
| Fact-check r1 | **osobny agent**, 43 twierdzenia, źródła pierwotne Google: 1 CONTRADICTED, 3 PARTIALLY → BLOCKED | `inputs/claim-ledger.round1.json` |
| Naprawa | poprawki w sekcjach; złożenie zablokowane do ponownego QC; stary ledger unieważniony hashem | `section-qc.jsonl` |
| Fact-check r2 | pełna ponowna weryfikacja → OK (40 VERIFIED, 0 sprzecznych) | `06-factcheck/claim-ledger.json` |
| Audyt | **osobny agent**, paczka bez samooceny autora → **65/100 FAIL** (IG 5/15, E-E-A-T 4/10) | `07-audit/audit-report.json` |
| CQS | poprawki wymagające danych właściciela → **natychmiastowa eskalacja do człowieka** (exit 3) zamiast pustych cykli | `07-audit/score.json` |
| Grafiki | przygotowane przed zaliczonym audytem → BLOCKED | `validate-visuals` |
| Technical | 11 PASS / 0 FAIL / 1 WARN (brak autora-osoby) / 9 do sprawdzenia na produkcji | `12-technical/technical-report.json` |
| Publikacja | `publication-gate` BLOCKED (także z `--demo`), `export` odmówiony | `13-publication/` |

Dwie zmiany w kodzie wynikły bezpośrednio z demo:
1. `technical-check` nie wykrywał autora spoza `author_profiles` → teraz FAIL dla nieznanej osoby, WARN gdy brak autora-osoby.
2. Pętla naprawcza zużywałaby cykle na poprawki niemożliwe bez właściciela, a ponowna ocena tej samej wersji liczyła się jako nowy cykl → pole `needs_owner_input` + cykle liczone per wersja artykułu.

Ograniczenia demo: akceptacja briefu symulowana; etapy redakcji językowej, linkowania i AEO nie miały osobnych rund agentów (tekst pisany od razu z tymi zasadami, lint 0 uwag); decyzja kanibalizacji w `replay.sh` nie jest odtwarzana (pole `decision` uzupełnia agent); brak cross-model (brak skonfigurowanego drugiego modelu).
