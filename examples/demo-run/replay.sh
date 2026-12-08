#!/usr/bin/env bash
# Replays the demo run from recorded inputs into a fresh directory (default: /tmp-like dir given as $1).
# Agent outputs (fact-check ledger, audit report) are REPLAYED from the recording made on 2026-12-08 by
# independent subagents — the script does not regenerate them. Brief approval is SIMULATED (--demo).
set -uo pipefail
SK="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
IN="$SK/examples/demo-run/inputs"
R="${1:?usage: replay.sh <empty-output-dir>}/run"
C="$SK/examples/demo-project/project.config.yaml"
PY="$SK/.venv/bin/python"; [ -x "$PY" ] || PY=python3
seo() { "$PY" "$SK/scripts/seo.py" "$@"; }
step() { echo; echo "### $*"; }

step "init"; seo state init --run "$R" --project demo-agencja --mode NEW_ARTICLE --topic "meta description" --config "$C"
step "SERP: brak integracji => jawne UNAVAILABLE"
seo serp --keyword "meta description" --country PL --language pl --run-id run --reason "Brak DataForSEO/Semrush/Ahrefs i ręcznego zrzutu SERP" --out "$R/01-research/serp.json"
step "inventory (offline) + kanibalizacja"
seo inventory --sitemap "$SK/examples/demo-project/site/sitemap.xml" --html-dir "$SK/examples/demo-project/site/html" --run-id run --out "$R/02-cannibalization/inventory.json"
seo cannibalization --inventory "$R/02-cannibalization/inventory.json" --keyword "meta description" --intent informational --run-id run --out "$R/02-cannibalization/report.json"
for s in research cannibalization strategy; do seo state stage --run "$R" --stage $s --status done >/dev/null; done
step "brief"
cp "$IN/brief.json" "$R/04-brief/brief.json"
seo validate-brief "$R/04-brief/brief.json" --render "$R/04-brief/brief.md"
seo state stage --run "$R" --stage brief --status done >/dev/null
step "bramka: pisanie bez akceptacji (oczekiwany BLOCKED)"; seo state stage --run "$R" --stage writing --status in_progress; echo "exit=$?"
seo state approve --run "$R" --gate brief_approved --by "Właściciel demo (SYMULACJA)" --quote "[DEMO] akceptacja symulowana" --demo
seo state stage --run "$R" --stage writing --status in_progress
step "sekcje + QC"
mkdir -p "$R/05-draft/sections"
for f in "$IN"/sections/*.md; do
  b=$(basename "$f" .md); cp "$f" "$IN/sections/$b.meta.json" "$R/05-draft/sections/"
  seo section-qc --run "$R" --section "${b#*-}" >/dev/null; echo "section ${b#*-}: exit=$?"
done
seo assemble --run "$R"
seo lint-language --file "$R/05-draft/article.md" --config "$C" --keyword "meta description"
for s in writing language_edit internal_linking aeo_geo; do seo state stage --run "$R" --stage $s --status done >/dev/null; done
if [ -f "$IN/article.final.md" ]; then
  step "poprawki po fact-checku (z nagrania)"; cp "$IN/article.final.md" "$R/05-draft/article.md"
fi
step "fact-check (ledger z nagrania niezależnego agenta)"
seo extract-claims --run "$R" >/dev/null
if [ -f "$IN/claim-ledger.json" ]; then
  "$PY" - "$IN/claim-ledger.json" "$R" <<'EOF'
import json, sys, hashlib, pathlib
src, run = sys.argv[1], pathlib.Path(sys.argv[2])
led = json.load(open(src, encoding="utf-8"))
art = run / "05-draft" / "article.md"
sha = hashlib.sha256(art.read_bytes()).hexdigest()
if led["article_sha256"] != sha:
    sys.exit("recorded ledger does not match replayed article (sha mismatch)")
led["article_path"] = str(art)
json.dump(led, open(run / "06-factcheck" / "claim-ledger.json", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
EOF
  seo validate-ledger --run "$R"; echo "validate-ledger exit=$?"
  seo state stage --run "$R" --stage factcheck --status done >/dev/null
fi
step "audyt (raport z nagrania niezależnego agenta)"
seo prepare-audit-packet --run "$R"
if [ -f "$IN/audit-report.json" ]; then
  cp "$IN/audit-report.json" "$R/07-audit/audit-report.json"
  seo score --run "$R"; echo "score exit=$?"
fi
step "wizualizacje, technical, bramka publikacji"
cp "$IN/visuals.json" "$R/11-visuals/visuals.json"; seo validate-visuals --run "$R"; echo "visuals exit=$?"
cp "$IN/meta.json" "$R/12-technical/meta.json"; seo technical-check --run "$R" >/dev/null; echo "technical exit=$?"
seo publication-gate --run "$R"; echo "publication-gate exit=$? — oczekiwane 2: CQS 65 < 90, brak audit_passed, grafiki przed audytem, symulowana akceptacja briefu"
seo publication-gate --run "$R" --demo >/dev/null; echo "publication-gate --demo exit=$? — nadal 2: tryb demo nie omija audytu"
seo export --run "$R" --target markdown --out-dir "$(dirname "$R")/output" >/dev/null; echo "export exit=$? — oczekiwane 2: eksport odmówiony"
