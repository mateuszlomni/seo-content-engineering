---
description: Luki tematyczne względem popytu i konkurencji (SEO Content Engineering — tryb CONTENT_GAP)
argument-hint: "<temat, fraza lub URL> [--project <project_id>]"
---

Uruchom skill **seo-content-engineering** w trybie **CONTENT_GAP** dla: $ARGUMENTS

1. Wczytaj `.claude/skills/seo-content-engineering/SKILL.md` i workflow `workflows/content-gap.md`.
2. Jeśli nie podano `--project`, zapytaj, którego projektu (`projects/<id>/project.config.yaml`) dotyczy praca.
3. Przestrzegaj bramek ze SKILL.md: brak zmyślonych danych, STOP po briefie do akceptacji,
   niezależny fact-check i audyt w osobnych subagentach, brak automatycznej publikacji.
