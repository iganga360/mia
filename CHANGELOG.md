# Changelog

All notable changes to **Mia** will be documented in this file.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
