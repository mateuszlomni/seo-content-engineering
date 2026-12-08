---
description: Niezależny audyt istniejącej treści z CQS (SEO Content Engineering — tryb CONTENT_AUDIT)
argument-hint: "<temat, fraza lub URL> [--project <project_id>]"
---

Uruchom skill **seo-content-engineering** w trybie **CONTENT_AUDIT** dla: $ARGUMENTS

1. Wczytaj `.claude/skills/seo-content-engineering/SKILL.md` i workflow `workflows/content-audit.md`.
2. Jeśli nie podano `--project`, zapytaj, którego projektu (`projects/<id>/project.config.yaml`) dotyczy praca.
3. Przestrzegaj bramek ze SKILL.md: brak zmyślonych danych, STOP po briefie do akceptacji,
   niezależny fact-check i audyt w osobnych subagentach, brak automatycznej publikacji.
