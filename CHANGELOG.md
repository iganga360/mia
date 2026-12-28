# Changelog

All notable changes to **Mia** will be documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.2.0] - 2026-12-28

### Added
- **Universal Multi-Device Companion Hub** (`src/mia/devices/companion.py`): generalized `AndroidCompanionHub` (aliased as `UniversalCompanionHub`, 100% backward compatible with Android v1.1) to support `android`, `ios`, `ipados`, `web`, `pwa`, `macos`, `windows`, `linux`, `desktop`, `wearable`, `tv`, `iot`, `browser`, and `raspberry_pi` devices with custom capability registration and live multi-device WebSocket `broadcast()`.
- **Cross-Platform Desktop Driver v1.2** (`src/mia/devices/desktop.py`): added Linux/macOS/Windows disk telemetry, laptop battery read, native desktop notifications (`notify-send`/`osascript`), safe `http`/`https`-only `open_url`, and bounded clipboard writes (`wl-copy`/`xclip`/`pbcopy`/`clip`).
- **Expanded Smart Home / Matter IoT Driver** (`src/mia/devices/iot_homeassistant.py`): added strict `entity_id` validation plus `set_climate`, `set_fan`, `set_media_volume`, `call_scene`, and `lock_door` actions (and symmetric `lock_door` in `SimulatorDriver`).
- **Smart Device Routing** (`src/mia/devices/registry.py`, `src/mia/cognition/decision.py`): prefers live online hardware/companions over simulators automatically while keeping zero-key simulator fallback intact.
- **Installable Cross-Device PWA Command Center** (`src/mia/api/static/`): added `manifest.webmanifest`, network-first `sw.js`, bundled `icon-192.png`/`icon-512.png` icons (wheel-safe!), real-time WebSocket sync, WCAG touch targets, `safe-area-inset-*` notch support, `Pair Device` dialog, `Export Memory` button, episode feedback buttons, device quick-action buttons, and optional Web Speech API voice STT/TTS.
- **Remote MCP HTTP Bridge & Expanded MCP Tools** (`src/mia/protocols/mcp_server.py`, `src/mia/api/server.py`): added `POST /api/mcp`, `ping`, `mia_list_pending_confirmations`, `mia_resolve_confirmation`, `mia_get_audit_log`, `mia_export_memory`, and `mia://memory/facts`, `mia://memory/skills`, `mia://safety/status` resources.
- **CLI & Packaging Upgrades** (`src/mia/cli.py`, `pyproject.toml`, `Dockerfile`, `docker-compose.yml`): added `--version`, `mia doctor`, `mia pair`, `mia export`, `mia import`, `mia serve --lan`, configurable `MIA_CORS_ORIGINS`, SPDX license metadata, and multi-arch Docker packaging.
- **Official Repository Governance & Automation**: added `SECURITY.md`, `CODE_OF_CONDUCT.md`, `.github/dependabot.yml`, structured issue/PR templates, `.github/workflows/release.yml`, and `docs/UNIVERSAL_DEVICES.md`.

### Fixed
- Unified hardcoded version strings in `server.py` and `mcp_server.py` to read from `mia.__version__`.
- Fixed `open_url` intent precedence in `LanguageEngine` so `https://` URLs are not misparsed as app names.
- Replaced deprecated setuptools `project.license` TOML table with SPDX `license = "MIT"` and `license-files = ["LICENSE"]`.
- Bundled PWA icons inside `src/mia/api/static/icons/` so installed Python wheels serve icons standalone outside the git checkout.

## [1.1.0] - 2026-12-28

### Added
- **Live Android Companion Hub** (`src/mia/devices/companion.py`, `src/mia/api/server.py`): registers connected Android phones via WebSocket (`register`), dispatches real bidirectional commands (`execute_action` / `action_result`), handles live `sleep`, `confirm`, `resume`, `teach_skill`, and `telemetry` messages, and mounts `/assets` for the HUD.
- **Native Android Companion v1.1 Features** (`android/`):
  - Canva neural lotus mipmap launcher icons (`ic_launcher`, `ic_launcher_round`) across `mdpi`–`xxxhdpi`.
  - Multilingual `SpeechRecognizer` voice input (STT) + auto-speak TTS toggle (`MiaVoiceController.kt`).
  - Real `MiaDeviceExecutor.kt` (`battery`, `read_screen`, `notifications`, `global_nav`, `open_app` with aliases, `set_volume`, `tap`, `swipe`, `type`) with local kill-switch enforcement.
  - Persistent `SharedPreferences` (`MiaPreferences.kt`), live permission status checker (`MiaPermissionsHelper.kt`), and notification-shade Kill Switch action button (`MiaForegroundService.kt`).
  - Tabbed Jetpack Compose HUD (`Chat & Voice`, `Growth & Safety`, `Bridge`) with live XP/PAD meters and Approve/Deny confirmation cards (`MainActivity.kt`).
  - Exponential-backoff auto-reconnect & clean shutdown fixing OkHttp thread-pool leak (`MiaBridgeClient.kt`).
- **Repository Governance**: added `CONTRIBUTING.md` aligned with the MIT License (`LICENSE`).

### Fixed
- Upgraded Web HUD brand badge to display the exported Canva lotus emblem (`assets/mia-icon.png`) with kill-switch ring state.
- Fixed Android 11+ package visibility (`<queries>`) so `open_app` discovers installed launcher apps.
- Prevented repeated OkHttp client thread-pool leaks in `MiaBridgeClient`.

## [1.0.0] - 2026-12-28

### Added
- **Research & Architecture Documentation** (`docs/`): landscape comparison (Alexa+, Siri AI, Gemini Android, NVIDIA NeMo Agent Toolkit & AI-Q Blueprint, J.A.R.V.I.S. / E.D.I.T.H.), developmental stage blueprint, mathematical algorithms, safety governance, system architecture diagrams, and Android/device setup guide.
- **Canva Brand Suite** (`assets/`): official Mia logo emblem, logo lockup card, hero artwork, GitHub README banner, and developmental showcase poster created with Canva.
- **Developmental Cognitive Core** (`src/mia/cognition/`):
  - Prenatal 9-month gestation blueprint and Stage 0 → Stage 4 quantitative maturation engine (`stages.py`).
  - Continuous PAD (Pleasure-Arousal-Dominance) emotional state model with homeostatic mood inertia and multilingual affect cue detection (`emotion.py`).
  - Multilingual detection & intent parser covering 25+ languages including Indic scripts — Kannada, Hindi, Tamil, Telugu, Malayalam, Bengali, Marathi, Gujarati, Punjabi, Odia (`language.py`).
  - Utility + confidence + ZPD curiosity decision planner with automatic scaffolding (`decision.py`).
  - Outcome reflection and error attribution engine (`reflection.py`).
  - End-to-end `MiaBrain` orchestrator (`engine.py`).
- **CoALA 4-Tier Memory & Sleep Consolidation** (`src/mia/memory/`):
  - SQLite WAL persistent store (`store.py`), bounded working memory (`working.py`), hybrid retrieval with Ebbinghaus decay, bi-temporal semantic knowledge graph with contradiction invalidation (`manager.py`), and offline sleep consolidator with trajectory-to-skill crystallization and ZPD curriculum generation (`consolidation.py`).
- **Safety & Governance Layer** (`src/mia/safety/policy.py`):
  - 4-tier risk policy gate (`READ_ONLY`, `LOW_IMPACT`, `SENSITIVE`, `CRITICAL`), confirmation ticket workflow, global emergency kill switch, and immutable SQLite audit log.
- **Pluggable Multi-Model Brain** (`src/mia/llm/provider.py`):
  - Zero-key offline `LocalSymbolicProvider` default + adapters for Google Gemini, OpenAI-compatible APIs (NVIDIA NIM / Nemotron, Ollama, OpenAI, Groq), and Anthropic Claude.
- **Universal Device Fabric & MCP Server** (`src/mia/devices/`, `src/mia/protocols/mcp_server.py`):
  - Built-in stateful Virtual Simulator (Android phone, Workstation, Smart Home room), safe `AndroidAdbDriver`, allowlisted `DesktopDriver`, `HomeAssistantDriver` (Matter-compatible), unified `DeviceRegistry`, and JSON-RPC 2.0 MCP server.
- **FastAPI Server, Live Web Command Center HUD & CLI** (`src/mia/api/`, `src/mia/cli.py`).
- **Native Android Kotlin / Jetpack Compose Companion App** (`android/`):
  - `MiaAccessibilityService`, `MiaNotificationListener`, `MiaForegroundService`, `MiaBridgeClient` WebSocket client, `MiaAppFunctions` contract, multilingual `MiaVoiceController`, Compose dashboard, and JUnit unit tests.
- **Automated Test Suite, Demo & CI** (`tests/`, `examples/demo_growth_journey.py`, `.github/workflows/ci.yml`).
