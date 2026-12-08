# CLI — `scripts/seo.py`

Wszystkie polecenia: `python scripts/seo.py <polecenie> [opcje]`. Wynik to JSON na stdout
(lub do `--out`). **Kody wyjścia są kontraktem dla agentów:**

| Kod | Znaczenie | Co robi agent |
|---|---|---|
| 0 | OK | idzie dalej |
| 2 | BLOCKED | naprawia przyczynę z `blockers`; nie obchodzi bramki |
| 3 | NEEDS_HUMAN | zatrzymuje się i pyta człowieka (akceptacja, eskalacja po 3 cyklach) |
| 64 | błąd użycia | poprawia wywołanie |

## Projekt i stan

| Polecenie | Opis |
|---|---|
| `validate-config <yaml>` | walidacja `project.config.yaml` względem schematu |
| `integrations --config <yaml>` | które integracje są używalne (zmienne env), fallbacki dla brakujących |
| `state init --run R --project P --mode M --topic T --config C` | nowy run + katalogi etapów |
| `state status --run R` | etapy, bramki, cykle naprawcze |
| `state require --run R --gate G` | exit 0 gdy bramka ważna, 2 gdy nie |
| `state approve --run R --gate G --by "<osoba>" --quote "<dosłowne słowa>" [--demo]` | zapis akceptacji człowieka, związany z SHA-256 pliku; `--demo` = SYMULOWANA, nieważna dla publikacji |
| `state revoke --run R --gate G --reason "..."` | cofnięcie |
| `state stage --run R --stage S --status in_progress\|done\|blocked [--note]` | zmiana etapu (sprawdza bramki wejścia) |
| `state repair --run R --kind audit --max 3` | licznik cykli; >max ⇒ exit 3 |

Bramki: `brief_approved` (człowiek → `04-brief/brief.json`), `audit_passed` (maszyna, nadawana
przez `score`), `final_approval` (człowiek → `05-draft/article.md`), `limited_audit_ack`
(człowiek, gdy audyt nie mógł być niezależny), `expert_review` (YMYL).

## Research i kanibalizacja

| Polecenie | Opis |
|---|---|
| `serp --keyword K --country PL --language pl --reason "..."` | jawny zapis „SERP niedostępny” + alternatywy |
| `serp ... --dataforseo raw.json` | normalizacja odpowiedzi DataForSEO |
| `serp ... --manual serp.csv` | ręcznie zebrany SERP: CSV `type,position,url,title,snippet` (type: organic\|paa\|related\|ai_overview_source\|ai_overview_absent; dla paa/related tekst w `title`) + `--method-note` |
| `inventory --sitemap URL\|plik [--fetch] [--html-dir DIR] [--filter /blog/]` | inwentarz URL (title/H1/H2/canonical/robots/hreflang); `--fetch` respektuje robots.txt, 1 req/s/host |
| `cannibalization --inventory inv.json --keyword K [--secondary ...] [--intent ...] [--gsc gsc.csv]` | kandydaci + `recommended_decision`; `decision` i `justification` uzupełnia agent |

## Brief i pisanie

| Polecenie | Opis |
|---|---|
| `validate-brief brief.json [--render brief.md]` | reguły briefu + dokument do akceptacji |
| `section-qc --run R --section ID` | QC sekcji (wymaga `brief_approved`), log do `05-draft/section-qc.jsonl` |
| `assemble --run R` | składa `article.md` (każda sekcja musi mieć aktualne, zaliczone QC) |
| `lint-language --file F [--config C] [--keyword K]` | zakazane frazy, rytm, keyword stuffing |

## Weryfikacja, audyt, publikacja

| Polecenie | Opis |
|---|---|
| `extract-claims --run R` | kandydaci twierdzeń → `06-factcheck/claim-ledger.candidates.json` |
| `validate-ledger --run R [--check-links]` | reguły claim-ledger (statusy, źródła, sprzeczności, obliczenia, pokrycie) |
| `check-links --file F` | statusy HTTP linków |
| `prepare-audit-packet --run R` | paczka dla audytora bez samooceny autora |
| `score --run R` | CQS 0–100, limity z sygnałów maszynowych, cykle naprawcze |
| `cross-model-audit --run R` | opcjonalny audyt innym modelem (pakiet `anthropic`, `ant auth login` lub `ANTHROPIC_API_KEY`) |
| `validate-visuals --run R` | wizualizacje: dopiero po audycie, spójność liczb z tekstem |
| `technical-check --run R [--html rendered.html]` | PASS/WARN/FAIL + PENDING_PRODUCTION |
| `publication-gate --run R [--demo]` | 0 = APPROVED, 3 = READY_FOR_HUMAN_APPROVAL, 2 = BLOCKED |
| `export --run R --target markdown\|mdx\|nextjs\|wordpress\|prestashop [--status draft]` | tylko przy APPROVED; `publish` tylko gdy `publication.allow_auto_publish: true` |

## Monitoring

| Polecenie | Opis |
|---|---|
| `monitor-plan --url U --published YYYY-MM-DD --config C` | punkty kontrolne 7/14/30/60/90 dni |
| `monitor-evaluate --baseline b.json --current c.json [--context ctx.json]` | reguły; `NO_ACTION` gdy brak sygnału (upływ czasu nie jest powodem aktualizacji) |
