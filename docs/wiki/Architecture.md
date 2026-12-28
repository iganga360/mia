# Architecture Overview

Mia runs a unified cognitive loop across CLI, FastAPI/WebSocket Command Center HUD, Android Companion APK, and MCP stdio server.

```text
User (Chat / Voice / Web / Android / MCP)
   │
   ▼
LanguageEngine (25+ langs + social-media intents)
   │
   ▼
EmotionEngine (continuous PAD affect + slang/emoji cues)
   │
   ▼
CoALA 4-Tier Memory (Working, Episodic, Bi-Temporal Semantic, Procedural)
   │
   ▼
DecisionPlanner (Utility + ZPD Scaffolding + Skill Matching)
   │
   ▼
SafetyPolicyGate (READ_ONLY / LOW_IMPACT / SENSITIVE / CRITICAL + Kill Switch)
   │
   ▼
Universal Device Fabric (Android Companion / ADB / Desktop / Matter / Home Assistant)
   │
   ▼
ReflectionEngine + SleepConsolidator → Stage 0→4 Growth
```

See [`docs/ARCHITECTURE.md`](https://github.com/iganga360/mia/blob/main/docs/ARCHITECTURE.md) for the full module map.
