# Multi-Agent Coordination Log

This file records ownership boundaries and active milestones so multiple agents and human collaborators (`@iganga360`, `@K0UND1NYA`, and any concurrent automation) can work safely without merge conflicts.

## Active Snapshot (2026-12-28)

- **Repository**: [`iganga360/mia`](https://github.com/iganga360/mia)
- **Branch Protection**: Active rulesets — [`Protect main` (`#30684022`)](https://github.com/iganga360/mia/rules/30684022) and [`Protect release tags` (`#30684038`)](https://github.com/iganga360/mia/rules/30684038)
- **Live Site (GitHub Pages)**: `https://iganga360.github.io/mia/`
- **Latest Release**: [`v1.1.0`](https://github.com/iganga360/mia/releases/tag/v1.1.0)
- **Verified CI**: Run [`#52243869205`](https://github.com/iganga360/mia/actions/runs/52243869205) — `python`, `web-syntax`, and `android` jobs all passing (debug APK artifact `MiaCompanion-v1.1.0-debug-apk`, 8.3 MB, SHA-256 `c2ecd03b114f96be741052481d6070e966c1520425e4393c81a0d7995d576654`).
- **Shrunk Release APK (local preview)**: `MiaCompanion-v1.1.0.apk` (`1,169,401` bytes / 1.12 MiB, R8-minified, APK v2 debug-signed fallback, SHA-256 `b7337f7acbc9674713254b2d47f6ac7ab1e91c8ffa1906de066e59ed0c8d0201`).
- **Wiki Bundle**: [`docs/wiki/Home.md`](docs/wiki/Home.md) (ready to push to `mia.wiki.git` once initialized in GitHub UI).

## Ownership Boundaries

| Directory | Current Status | Notes |
| --- | --- | --- |
| `src/mia/` | Active (`PR #3`, `PR #4`) | PR #3 (`feat/v1.2.0-universal-devices`) & PR #4 (`feat/human-chat-apk-wiki`) both `MERGEABLE` |
| `android/` | Active (`feat/guest-chat-voice-call`) | Kotlin + Jetpack Compose companion APK (`com.iganga360.mia`, v1.1.0, API 26–35); R8 `release` buildType + ProGuard rules added |
| `tests/` | Stable (`20/20` passing on PR #4 base) | Unit, E2E, FastAPI/WS, MCP, companion hub, human chat, skills/memory/goals |
| `assets/` | Shared Brand Kit | Exported Canva banner, showcase, logo, icon, A3 poster, and PR #4 editorial reel art |
| `site/` | Active (`feat/guest-chat-voice-call`) | Stacked on PR #4 (`f3ad159`): adds `chat.html`/`chat.css`/`chat.js` (guest unlimited chat, voice/live call, `+` updating-soon menu, 14 auto-skills, local interest graph) + Chat CTAs in `index.html`/`styles.css` |

## Branching Protocol

1. Pull latest `main` before creating a new feature branch.
2. Keep changes scoped to one directory area (`src/mia/`, `android/`, `site/`, or `docs/`).
3. Update this file or open a GitHub Issue / PR when modifying shared contracts (`src/mia/models.py`, `MiaProtocol.kt`, or `.github/workflows/`).
4. Ensure `ruff check src tests examples`, `pytest -v`, `node --check`, and `gradle -p android testDebugUnitTest assembleDebug` remain green before merging.
