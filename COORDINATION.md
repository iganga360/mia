# Multi-Agent Coordination Log

This file records ownership boundaries and active milestones so multiple agents and human collaborators (`@iganga360`, `@K0UND1NYA`, and any concurrent automation) can work safely without merge conflicts.

## Active Snapshot (2026-12-28)

- **Repository**: [`iganga360/mia`](https://github.com/iganga360/mia)
- **Branch Protection**: Active rulesets — [`Protect main` (`#30684022`)](https://github.com/iganga360/mia/rules/30684022) and [`Protect release tags` (`#30684038`)](https://github.com/iganga360/mia/rules/30684038)
- **Live Site (GitHub Pages)**: `https://iganga360.github.io/mia/`
- **Latest Release**: [`v1.1.0`](https://github.com/iganga360/mia/releases/tag/v1.1.0)
- **Verified CI**: Run [`#52243869205`](https://github.com/iganga360/mia/actions/runs/52243869205) — `python`, `web-syntax`, and `android` jobs all passing (APK artifact `MiaCompanion-v1.1.0-debug-apk`, 8.3 MB, SHA-256 `c2ecd03b114f96be741052481d6070e966c1520425e4393c81a0d7995d576654`).
- **Wiki Bundle**: [`docs/wiki/Home.md`](docs/wiki/Home.md) (ready to push to `mia.wiki.git` once initialized in GitHub UI).

## Ownership Boundaries

| Directory | Current Status | Notes |
| --- | --- | --- |
| `src/mia/` | Stable (`v1.1.0`) | Core cognitive engine, CoALA memory, safety gate, live `AndroidCompanionHub`, MCP server, CLI |
| `android/` | Stable (`v1.1.0`) | Kotlin + Jetpack Compose companion APK (`com.iganga360.mia`, API 26–35) |
| `tests/` | Stable (`13/13` passing) | Unit, E2E, FastAPI/WS, MCP, and companion hub coverage |
| `assets/` | Shared Brand Kit | Exported Canva banner, showcase, logo, icon, and A3 poster (PNG + PDF) |
| `site/` | Active (`feat/motion-landing-page`) | Motion-driven static landing page deployed to GitHub Pages via `.github/workflows/pages.yml` |

## Branching Protocol

1. Pull latest `main` before creating a new feature branch.
2. Keep changes scoped to one directory area (`src/mia/`, `android/`, `site/`, or `docs/`).
3. Update this file or open a GitHub Issue / PR when modifying shared contracts (`src/mia/models.py`, `MiaProtocol.kt`, or `.github/workflows/`).
4. Ensure `ruff check src tests examples`, `pytest -v`, `node --check`, and `gradle -p android testDebugUnitTest assembleDebug` remain green before merging.
