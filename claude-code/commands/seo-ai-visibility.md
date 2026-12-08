---
description: Audyt gotowości treści na AI Overviews i wyszukiwarki AI (SEO Content Engineering — tryb AI_VISIBILITY_AUDIT)
argument-hint: "<temat, fraza lub URL> [--project <project_id>]"
---

Uruchom skill **seo-content-engineering** w trybie **AI_VISIBILITY_AUDIT** dla: $ARGUMENTS

1. Wczytaj `.claude/skills/seo-content-engineering/SKILL.md` i workflow `workflows/ai-visibility-audit.md`.
2. Jeśli nie podano `--project`, zapytaj, którego projektu (`projects/<id>/project.config.yaml`) dotyczy praca.
3. Przestrzegaj bramek ze SKILL.md: brak zmyślonych danych, STOP po briefie do akceptacji,
   niezależny fact-check i audyt w osobnych subagentach, brak automatycznej publikacji.
