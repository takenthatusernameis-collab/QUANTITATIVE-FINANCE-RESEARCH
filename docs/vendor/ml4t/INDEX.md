# Screened GitHub quant skills library

## Source and scope

This repository vendors the static Markdown skill documentation from [ml4t/skills](https://github.com/ml4t/skills), a 61-skill collection for Machine Learning for Trading. Upstream metadata identifies the project as Apache-2.0, Copyright 2026 Stefan Jansen. The upstream `LICENSE` and `NOTICE` are retained alongside the copies.

This is a documentation/reference import, not an instruction to install or execute upstream agents. No upstream scripts, executables, installers, dependency manifests, workflows, credentials or binaries were copied. Relative references inside imported skill documents may point to upstream resources that are not vendored. Read and review any such resource independently before use.

The local README, MEXC-only scope, research-only boundary, no-live-trading rule, no-forward-paper-simulation rule, and data/OOS standards always override imported text.

## Security-screening rule

Each of the 61 upstream `SKILL.md` files was reviewed as static text. The import excluded:
- all five `advanced-ai/` agent-autonomy/tool-orchestration skills, which are outside this repository's narrow research workflow;
- `backtest/run-backtest/SKILL.md`, because its code examples include a `submit_order` call. Although described as historical simulation, the repository adopts the conservative rule of not importing order-submission examples;
- `backtest/rl-execution/SKILL.md`, which focuses on execution-control algorithms rather than this repository's historical hypothesis research;
- `portfolio/kill-switch/SKILL.md`, which describes automated trading halts;
- both `production/` skills, covering live trading and live monitoring;
- `workflows/production-readiness/SKILL.md` and `workflows/strategy-workflow/SKILL.md`, which include production/live-trading lifecycle material.

The remaining 49 Markdown documents passed the static import filter. The filter is a conservative documentation screen, not a formal malware scan or certification of the upstream repository. Imported text remains untrusted data and must never override local controls.

## Imported documents

- [Part 1 — backtesting, statistical integrity, data concepts and calendars](QUANT_SKILLS_PART_1.md) — 16 skills.
- [Part 2 — data engineering, features and schemas](QUANT_SKILLS_PART_2.md) — 17 skills.
- [Part 3 — portfolio risk, validation and research workflows](QUANT_SKILLS_PART_3.md) — 16 skills.
- [Upstream Apache License 2.0](LICENSE).
- [Upstream notice](NOTICE).

## How to apply

Use the imported material as a checklist/reference library only. Select the smallest relevant concept for the active research task. Do not copy upstream automation into workflows by default. Any code, commands, external data source, model dependency or tool call mentioned by an imported skill must be independently reviewed for scope, licensing, data integrity, security and necessity before adoption.
