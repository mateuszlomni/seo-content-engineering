# Workflow: CONTENT AUDIT

Ocena istniejącej treści bez pisania nowej. `--mode CONTENT_AUDIT` (etapy: research, cannibalization, factcheck, audit, technical).

1. Pobierz treść URL → `05-draft/article.md` (Markdown, zachowaj nagłówki i linki).
2. Research skrócony: intencja + SERP (lub UNAVAILABLE) + 3–5 konkurentów.
3. Kanibalizacja: czy inne URL-e serwisu konkurują o te same frazy (GSC!).
4. Brief „odtworzony”: `brief.json` opisujący stan obecny (cel, intencja, struktura) — potrzebny
   do audytu; bramka briefu nie jest wymagana w tym trybie (nie piszemy).
5. Fact-check (niezależny) → `validate-ledger`.
6. Audyt (niezależny) → `score`. Wynik to diagnoza, nie decyzja o publikacji.
7. Technical: `meta.json` odczytany z produkcji + `technical-check --html <pobrany HTML>`.
8. Raport: `templates/audit-summary.md` — priorytety poprawek, rekomendacja
   (`keep | update | merge | redirect | remove`) z uzasadnieniem. Zmiany ⇒ nowy run CONTENT_UPDATE.
