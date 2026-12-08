# SEO Content Engineering System

A multi-agent workflow for **Claude Code** that plans, writes, fact-checks, audits and prepares SEO articles for publication. It works the way an agency editorial team should work. Every step has an owner, every claim needs a source, and nothing gets published without a human saying yes.

It ships as a **Claude Agent Skill** with 17 specialised subagents, 10 slash commands and a Python toolkit. The toolkit enforces the rules that a language model could otherwise talk its way around.

> Polish version: [README.pl.md](README.pl.md). The agent instructions are written in Polish, because the system was built for the Polish market first. Articles can be written in any language: banned-phrase lists ship for Polish and English, and a new language only needs one YAML file.

---

## Why this exists

A capable model can generate an "SEO article" in a minute. Making one that is **true, useful and safe to publish** is the hard part. Typical failure modes:

| Failure | What this system does instead |
|---|---|
| Invented search volumes, keyword difficulty, SERP features, AI Overview data | Missing data is recorded as `UNAVAILABLE`, with an alternative method. Never a guess. |
| Invented statistics, studies, customers, expert quotes | Every check-worthy claim goes into a **claim ledger** with a primary source and a verbatim evidence quote |
| Writing straight from a prompt | A detailed **brief** with a hard STOP. Writing is blocked until a human approves it. |
| The model grading its own work | An **independent auditor** runs in a fresh context and only sees an audit packet without the writer's self-assessment |
| A new article competing with an existing URL | **Cannibalization** analysis (sitemap, titles, H1/H2, GSC) ending in an explicit decision: create, update, expand, merge, split or don't publish |
| "Optimised" text full of filler phrases | A configurable **language linter** (banned phrases, rhythm, keyword stuffing). It is about editorial quality, not AI-detector evasion. |
| Auto-publishing | **Off by default.** Export only happens after a final human approval, and it produces a draft. |

## How it works

```
research ─► SERP (or explicit UNAVAILABLE) ─► competitors ─► search intent ─► cannibalization decision
   ─► strategy ─► BRIEF ──■ STOP: human approval (bound to the file's SHA-256)
   ─► sections written one by one, each with logged QC ─► assembly
   ─► language edit ─► internal linking ─► AEO/GEO
   ─► fact-check (separate agent, claim ledger) ─► independent audit (separate agent)
   ─► Content Quality Score ≥ 90?  no ─► repair (max 3 cycles) ─► human
   ─► visuals (only after the audit passes) ─► technical SEO
   ─► publication gate ──■ STOP: final human approval ─► export as draft
   ─► monitoring at 7 / 14 / 30 / 60 / 90 days
```

The **model writes and judges. The scripts enforce.** Every gate is a script that exits with:

| Exit code | Meaning | What the agent does |
|---|---|---|
| `0` | OK | continue |
| `2` | BLOCKED | fix the listed blockers; it cannot argue past them |
| `3` | NEEDS_HUMAN | stop and ask a person (approval, or escalation after 3 repair cycles) |

Some examples of what the scripts catch:
- The brief was edited after approval, so the approval is void (hash mismatch).
- The article changed after fact-checking, so a full re-verification is required.
- The same metric appears with two different values, so it is flagged as a contradiction. Calculations are recomputed.
- A material claim is only `PARTIALLY VERIFIED` on a medium-risk project, so it blocks publication.
- The audit was done in the same context as the writing, or received the writer's notes. It does not count as independent.
- Audit fixes need data only the owner has (a real author, client data), so the article is escalated to a human straight away instead of wasting repair cycles. Repair cycles are counted per article version.
- The author in structured data is not one of the project's real authors, so the check FAILs. The system never invents authors.
- `noindex`, a foreign canonical, multiple H1s or missing alt text cause a technical FAIL.

## The 17 agents

| Stage | Agent |
|---|---|
| Research | SEO Research · SERP Intelligence · Competitor Analysis · Search Intent |
| Planning | Cannibalization · Content Strategist · Content Brief |
| Writing | Section Writer · Human Language Editor · Internal Linking · AEO/GEO |
| Verification | Fact-Checking · Independent Content Auditor |
| Delivery | Visual Content · Technical SEO · Publication Validator |
| After launch | Content Performance Analyst |

Each agent file in [`agents/`](agents/) defines its scope, inputs, outputs, tools, acceptance criteria, abort conditions and handoff.

## 10 modes

`NEW_ARTICLE` · `CONTENT_UPDATE` · `CONTENT_AUDIT` · `CONTENT_GAP` · `TOPICAL_MAP` · `CONTENT_RECOVERY` · `CANNIBALIZATION` · `AI_VISIBILITY_AUDIT` · `INTERNAL_LINKING` · `INTERNATIONAL_SEO`. Each one is described in [`workflows/`](workflows/) and has a slash command, for example `/seo-new-article` or `/seo-content-audit`.

## Content Quality Score (0–100)

| Dimension | Weight |
|---|---|
| Search intent fit | 15 |
| Credibility (facts and sources) | 20 |
| Information gain | 15 |
| Completeness | 10 |
| E-E-A-T | 10 |
| Readability | 10 |
| Semantic SEO | 5 |
| Internal linking | 5 |
| Technical SEO | 5 |
| AEO / GEO | 5 |

The pass threshold is **90**. A critical issue blocks publication regardless of the score. Machine signals cap inflated grades: for example, credibility is capped at 10 if the claim ledger is blocked. **This is an internal editorial metric, not a Google ranking signal.**

## Installation

Requirements: Python 3.9+ and Claude Code.

```bash
git clone https://github.com/mateuszlomni/seo-content-engineering.git
cd seo-content-engineering
./install.sh /path/to/your/project      # → project/.claude/{skills,agents,commands}
# or:  ./install.sh --user               # → ~/.claude/...
```

The installer copies the skill, agents and commands, and creates a virtualenv with PyYAML. If your project uses git, add `.claude/skills/seo-content-engineering/.venv` and `.env` to `.gitignore`.

## Setup per project / brand

1. Copy `configs/project.config.template.yaml` to `seo/projects/<id>/project.config.yaml` and fill it in. It covers the domain, market and language, personas, **real** authors, products and URLs, CTAs, competitors, legal and risk level, source policy, sitemap, GSC property, CMS type and publication rules.
2. Validate it:
   ```bash
   .claude/skills/seo-content-engineering/.venv/bin/python \
     .claude/skills/seo-content-engineering/scripts/seo.py validate-config seo/projects/<id>/project.config.yaml
   ```
3. Optionally, add API keys as **environment variables only**. See [`.env.example`](.env.example). Never commit them.

One installation serves many projects. All project-specific settings live in the config file, and the core logic never changes.

## Usage

Open Claude Code in your project and run, for example:

```
/seo-new-article "how to write a meta description" --project acme
/seo-cannibalization "garden composter" --project acme
/seo-content-audit https://www.acme.example/blog/some-post/ --project acme
/seo-topical-map "cordless lawn mowers" --project acme
```

The system stops twice and waits for you: after the brief, and before publication.

## Integrations

These are used only when they are enabled **and** credentials are present. A missing paid tool never blocks the work: each one has a documented fallback.

| Integration | Provides | Fallback |
|---|---|---|
| Google Search Console API | queries, pages, CTR, positions, URL inspection | CSV export from the GSC UI |
| GA4 Data API | organic sessions, engagement, conversions | CSV export |
| DataForSEO | SERP top 10, PAA, AI Overview items, volumes | manual SERP capture (CSV); volumes marked unavailable |
| Semrush / Ahrefs | keyword metrics | volumes marked unavailable |
| Firecrawl | page scraping | built-in fetcher that respects robots.txt (1 request/s per host) |
| Screaming Frog | crawl data | import of `internal_all.csv` |
| WordPress REST API | creates a **draft** post | Markdown export |
| PrestaShop | CMS page XML payload | Markdown export |
| Markdown / MDX / Next.js | file export with `draft: true` | — |
| Anthropic API (optional) | cross-model second audit | single independent subagent audit |

## Repository layout

```
SKILL.md                 orchestrator (progressive disclosure, <500 lines)
agents/                  17 Claude Code subagents
workflows/               10 mode playbooks
references/              Google Search Central notes, E-E-A-T, information gain, AEO/GEO,
                         fact-checking protocol, cannibalization method, CQS rubric, CLI reference…
scripts/seo.py           CLI (see references/cli.md)
scripts/seo_engine/      gates: state, brief, sections, claims, audit, technical, visuals, gate, monitor…
configs/                 project template, scoring weights and caps, banned phrases (pl/en),
                         source policy, workflow and gates
schemas/                 JSON Schemas for every hand-off (brief, claim ledger, audit report…)
templates/               brief, section meta, technical meta, decision and monitoring reports
claude-code/commands/    10 slash commands
tests/                   70 unittest tests
examples/                demo project and a full recorded demo run
```

## Tests

```bash
cd tests && ../.venv/bin/python -m unittest discover -s . -v
```

The 70 tests cover:
- no SERP data,
- invalid sources (AI answer engines, Wikipedia-only, broken links, internal data without owner confirmation),
- conflicting statistics and wrong calculations,
- cannibalization: all decision types, sitemap index, GSC signal,
- writing without brief approval, and a brief changed after approval,
- failed audits: threshold, escalation, missing independence, leaked self-assessment, inflated grades, owner-only fixes,
- running with no paid integrations,
- publishing with a critical error,
- the CLI exit-code contract,
- robots.txt handling per RFC 9309 (longest match wins, own User-Agent, 4xx = allowed, 5xx = blocked).

## Demo: a real run that was correctly *not* published

[`examples/`](examples/) contains a full run for a Polish article about *meta descriptions*, written for a fictional agency. The fact-checker and the auditor were real, separate Claude subagents. `examples/demo-run/replay.sh <empty-dir>` reproduces the run.

What happened:
1. **SERP data** was unavailable. It was recorded as such, with no invented numbers.
2. **Cannibalization:** the run found an existing "meta tags overview" post with partial overlap. Decision: create a new article, link both ways, and recheck in GSC after 30 days.
3. **Writing without approval was blocked.** Brief approval was *simulated* for the demo and is marked as invalid for real publication.
4. **Fact-check round 1** checked 43 claims against Google's own documentation. It found **1 contradicted and 3 overstated claims**, so the article was blocked. After the fixes, the scripts forced a re-QC of the edited sections and a **full** second round, which passed.
5. **The independent audit scored the article 65/100 and failed it.** The reasons were fair: the article was mostly a paraphrase of Google's documentation, and there was no real named author.
6. The remaining fixes needed the owner's data, so the system **escalated to a human** instead of looping. The publication gate stayed **BLOCKED** even in demo mode, and **export was refused**.

That outcome is the point. The system refused to publish an article that was factually correct but thin.

## Limitations

- **Integration clients** follow each vendor's public API documentation and are tested against mocked responses, **not live accounts**. Make one test call per integration before relying on it.
- The PrestaShop integration only generates a payload. Screaming Frog support is limited to CSV import, because the system does not control the crawler.
- **Human approval** is recorded with the person, a verbatim quote, the channel, the time and the file hash. It is a procedural safeguard, not cryptographic proof that a human clicked.
- Text heuristics (prefix stemming for Polish, regex claim detection, topic overlap) are a sieve for the agents, not an oracle.
- Facts about Google Search are current as of **2026-12-08**. For example, FAQ rich results were deprecated on 7 May 2026, and there is no fixed title or meta description length limit. Review [`references/google-search-central.md`](references/google-search-central.md) periodically.
- Nothing here guarantees visibility in AI Overviews, ChatGPT or Perplexity. GEO techniques are treated as hypotheses.

## License

[MIT](LICENSE) © 2026 mateuszlomni
