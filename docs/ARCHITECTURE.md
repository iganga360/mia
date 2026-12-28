# Mia System Architecture

Mia combines a **human-inspired cognitive core** with an **MCP-native universal device fabric** and a **local-first security perimeter**.

```mermaid
flowchart TB
    subgraph Surfaces["Human & Device Interfaces"]
        AND["Android Companion App\n(Kotlin · Compose · Accessibility · AppFunctions · Voice)"]
        WEB["Web Command Center HUD\n(FastAPI Static · Live WebSocket)"]
        CLI["Mia CLI (`mia`)"]
        MCP_C["External MCP Clients\n(Claude, IDEs, Home Assistant)"]
    end

    subgraph Security["Safety & Policy Perimeter"]
        AUTH["Optional Bearer Token Auth"]
        KILL["Global Kill Switch"]
        GATE["4-Tier Risk Policy Gate\n(READ_ONLY · LOW_IMPACT · SENSITIVE · CRITICAL)"]
        AUDIT["Immutable SQLite Audit Log"]
    end

    subgraph Brain["Mia Cognitive Core (Python)"]
        LANG["Multilingual Engine\n(25+ Languages · Indic Scripts)"]
        AFFECT["PAD Emotion Engine\n(Mood Homeostasis · Empathy)"]
        STAGE["Developmental Stage Engine\n(Stage 0 Prenatal → Stage 4 Partner)"]
        DECIDE["Decision & ZPD Planner\n(Utility + Curiosity + Scaffolding)"]
        REFL["Self-Reflection Engine\n(Root Cause · Adaptation)"]
        LLM["Pluggable Brain Provider\n(Local Symbolic · Gemini · NVIDIA NIM · OpenAI · Ollama · Anthropic)"]
    end

    subgraph Memory["CoALA 4-Tier Memory (SQLite WAL)"]
        WM["Working Memory\n(Attention Buffer)"]
        EM["Episodic Memory\n(Ebbinghaus Decay)"]
        SM["Semantic Memory\n(Bi-Temporal Knowledge Graph)"]
        PM["Procedural Memory\n(Versioned Executable Skills)"]
        SLEEP["Sleep Consolidator\n(Replay · Prune · Extract · Crystallize)"]
    end

    subgraph Fabric["Universal Device Fabric"]
        REG["DeviceRegistry"]
        SIM["Virtual Simulator\n(Phone · Workstation · Smart Home)"]
        ADB["Android ADB Driver"]
        DESK["Workstation Driver\n(Allowlisted Safe Ops)"]
        IOT["Home Assistant / Matter Driver"]
        MCPS["Mia MCP JSON-RPC 2.0 Server"]
    end

    Surfaces --> AUTH --> KILL --> Brain
    LANG --> AFFECT --> DECIDE
    WM <--> DECIDE
    EM <--> DECIDE
    SM <--> DECIDE
    PM <--> DECIDE
    LLM <--> DECIDE
    STAGE <--> DECIDE
    DECIDE --> GATE --> REG
    GATE --> AUDIT
    REG --> SIM & ADB & DESK & IOT
    REG --> REFL --> EM
    EM --> SLEEP --> SM & PM & STAGE
    MCPS <--> REG
```

## Module Responsibilities

| Package | Responsibility |
| --- | --- |
| `mia.cognition` | Developmental stages (`stages.py`), PAD emotion (`emotion.py`), multilingual detection/intent (`language.py`), CoALA planner & ZPD (`decision.py`), self-reflection (`reflection.py`), orchestrator (`engine.py`). |
| `mia.memory` | SQLite WAL store (`store.py`), bounded working memory (`working.py`), unified memory facade (`manager.py`), offline sleep consolidator (`consolidation.py`). |
| `mia.safety` | Risk tier classifier, confirmation ticket store, kill switch, audit logger (`policy.py`). |
| `mia.llm` | Zero-key `LocalSymbolicProvider` default + adapters for Gemini, NVIDIA NIM / OpenAI / Ollama, and Anthropic (`provider.py`). |
| `mia.devices` | Abstract `DeviceDriver`, built-in `SimulatorDriver`, safe `AndroidAdbDriver`, `DesktopDriver`, `HomeAssistantDriver`, unified `DeviceRegistry`. |
| `mia.protocols` | Standard JSON-RPC 2.0 MCP server exposing Mia's cognition, memory, and device actions over stdio (`mcp_server.py`). |
| `mia.api` | FastAPI REST + WebSocket server and zero-build interactive Command Center HUD. |
| `android/` | Native Kotlin + Jetpack Compose Android companion app with AccessibilityService, AppFunctions contract, NotificationListener, ForegroundService, and multilingual voice I/O. |
