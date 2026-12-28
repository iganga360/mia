# Multi-Agent Coordination Log

This file records ownership boundaries and active milestones so multiple agents and human collaborators (`@iganga360`, `@K0UND1NYA`, and any concurrent automation) can work safely without merge conflicts.

## Active Snapshot (2026-12-28)

- **Repository**: [`iganga360/mia`](https://github.com/iganga360/mia)
- **Live Site (GitHub Pages)**: `https://iganga360.github.io/mia/`
- **Latest Release**: [`v1.1.0`](https://github.com/iganga360/mia/releases/tag/v1.1.0)
- **Verified CI**: Run [`#52243869205`](https://github.com/iganga360/mia/actions/runs/52243869205) — `python`, `web-syntax`, and `android` jobs all passing.

## Ownership Boundaries

| Directory | Current Status | Notes |
| --- | --- | --- |
| `src/mia/` | PR Open (`feat/v1.2.0-universal-devices`) | Universal companion hub (Android/iOS/PWA/Desktop/IoT/TV/Wearable), cross-platform `DesktopDriver`, expanded `HomeAssistantDriver`, remote MCP HTTP (`/api/mcp`), installable PWA HUD, CLI `doctor`/`pair`/`export`/`import`, `mia-agent` v1.2.0 |
| `android/` | Stable (`v1.1.0`) | Kotlin + Jetpack Compose companion APK (`com.iganga360.mia`, API 26–35) — untouched on `feat/v1.2.0-universal-devices` |
| `tests/` | PR Open (`21/21` passing) | Unit, E2E, FastAPI/WS, MCP (stdio + HTTP), PWA, universal companion broadcast, and backup/restore coverage |
| `assets/` | Shared Brand Kit | Exported Canva banner, showcase, logo, icon, and A3 poster (PNG + PDF) |
| `site/` | Active (`origin/main`) | Motion-driven static landing page deployed to GitHub Pages via `.github/workflows/pages.yml` — untouched on `feat/v1.2.0-universal-devices` |
| Packaging & Governance | PR Open (`feat/v1.2.0-universal-devices`) | SPDX `pyproject.toml`, `Dockerfile`, `docker-compose.yml`, `SECURITY.md`, `CODE_OF_CONDUCT.md`, `.github/dependabot.yml`, issue/PR templates, `.github/workflows/release.yml`, `docs/UNIVERSAL_DEVICES.md` |

## Branching Protocol

1. Pull latest `main` before creating a new feature branch.
2. Keep changes scoped to one directory area (`src/mia/`, `android/`, `site/`, or `docs/`).
3. Update this file or open a GitHub Issue / PR when modifying shared contracts (`src/mia/models.py`, `MiaProtocol.kt`, or `.github/workflows/`).
4. Ensure `ruff check src tests examples`, `pytest -v`, `node --check`, and `gradle -p android testDebugUnitTest assembleDebug` remain green before merging.
