# Research Synthesis: Why Mia Exists

This document summarizes the architectural research behind **Mia** — comparing commercial voice assistants, modern enterprise agent frameworks, cognitive science foundations, and fictional benchmarks — and explains the engineering decisions adopted in this repository.

---

## 1. Landscape Comparison (2025–2026)

| System | Core Strength | Developmental Learning & Consolidation | Emotional & Multilingual Grounding | Device Control Scope | Ownership & Privacy |
| --- | --- | --- | --- | --- | --- |
| **Amazon Alexa+** | Generative voice UX and wide smart-home device catalog | Limited personalization; no inspectable episodic → semantic → skill sleep consolidation | Polite conversational tone; limited continuous affect state | Strong smart home; cloud-routed | Closed, cloud-dependent (voice leaves device) |
| **Apple Siri (Apple Intelligence)** | On-device context, privacy focus, Apple ecosystem integration | Closed personal indexing; users cannot inspect/teach skill graphs | Standard assistant tone; tied to supported Apple languages | Strongest inside newer Apple hardware only | Closed, vendor-locked |
| **Google Gemini (Android)** | Deepest native Android OS integration, Workspace actions, beta screen automation on select flagships, AppFunctions | Cloud conversation history; no open continual skill-crystallization runtime | Natural Gemini Live voice; closed model internals | Flagship Android + Google services | Closed, proprietary cloud |
| **NVIDIA NeMo Agent Toolkit & AI-Q Blueprint (Nemotron)** | Enterprise multi-agent orchestration, cited deep research, profiling, open blueprint | Task-level evaluation & tooling; designed for enterprise backends, not lifelong personal human-like development | Neutral enterprise research tone | Backend tools & enterprise APIs | Open blueprint, enterprise infra focused |
| **J.A.R.V.I.S. / E.D.I.T.H. (Fiction Benchmarks)** | Calm proactive awareness, instant cross-device control, context synthesis, confirmation protocols | Implicit continuous mastery of the owner's craft and environment | Adaptive empathy, wit, calm under urgency | Universal: mobile, workstation, lab, IoT | Fictional target standard |
| **Mia (This Project)** | Open **CoALA 4-tier memory + Piaget/Vygotsky developmental engine + MCP-native device fabric** | **Explicit Stages 0→4, bi-temporal knowledge graph, Ebbinghaus decay, sleep consolidation, trajectory-to-skill crystallization, ZPD scaffolding** | **Continuous PAD (Pleasure-Arousal-Dominance) mood model + 25+ languages including Indic scripts** | **Android (Accessibility + AppFunctions + ADB), Desktop, IoT (Home Assistant / Matter), Web, MCP, built-in Simulator** | **Open-source (MIT), local-first SQLite memory, pluggable LLMs (Local / Gemini / NVIDIA NIM / OpenAI / Ollama / Anthropic)** |

---

## 2. Core Research Foundations Adopted in Mia

### 2.1 Cognitive Architecture — CoALA (Sumers et al., 2023/2024)
*Cognitive Architectures for Language Agents* ([arXiv:2309.02427](https://arxiv.org/abs/2309.02427)) unifies classic cognitive science with language agents into:
- **Four memory stores**: Working (short-term attention buffer), Episodic (timestamped experience traces), Semantic (general facts & world model), Procedural (executable skills & policies).
- **Decision cycle**: Retrieve → Reason → Select → Act → Learn.

Mia implements all four stores in [`src/mia/memory/`](../src/mia/memory/) with a transparent decision cycle in [`src/mia/cognition/engine.py`](../src/mia/cognition/engine.py).

### 2.2 Temporal Memory & Consolidation — Zep/Graphiti, Mem0 & Letta
- **Zep / Graphiti** ([arXiv:2501.13956](https://arxiv.org/abs/2501.13956)) demonstrated that static vector retrieval fails when facts change over time (e.g., user moved cities, changed wake-up time, swapped preferred language). Mia implements a **bi-temporal semantic triple store** (`valid_from`, `valid_until`, `invalidated_at`, `confidence`, `source_episode_id`) so updated facts supersede old facts cleanly while preserving history.
- **Mem0** ([arXiv:2504.19413](https://arxiv.org/abs/2504.19413)) emphasized lightweight, high-signal per-user personalization extraction.
- **Letta (formerly MemGPT)** popularized stateful self-editing memory and **sleep-time compute** — offline reflection passes that reorganize memory while the user isn't waiting. Mia's [`SleepConsolidator`](../src/mia/memory/consolidation.py) replays high-salience episodes, applies Ebbinghaus retention decay, extracts semantic facts, promotes repeated successful trajectories into procedural skills, and recommends next ZPD learning goals.

### 2.3 Lifelong Skill Acquisition — Voyager & Dynamic Agent Skills
- **Voyager** ([arXiv:2305.16291](https://arxiv.org/abs/2305.16291)) showed that lifelong embodied agents compound capability by maintaining an **automatic curriculum** + **reusable verified skill library** instead of rediscovering every action from scratch.
- **XSkill** ([arXiv:2603.12056](https://arxiv.org/abs/2603.12056)) and the **Dynamic Agent Skills Survey** ([arXiv:2607.10113](https://arxiv.org/abs/2607.10113)) formalize evolving skills from execution trajectories, evaluating success/failure rates, and versioning skills safely. Mia stores versioned procedural skills with `preconditions`, `steps`, `success_count`, `failure_count`, `stage_required`, and `verified` status.

### 2.4 Human Developmental Psychology — Piaget & Vygotsky
- **Jean Piaget's stages of cognitive development** model qualitative shifts in reasoning: Sensorimotor → Preoperational → Concrete Operational → Formal Operational.
- **Lev Vygotsky's Zone of Proximal Development (ZPD)** models how a learner grows fastest between what they can do alone and what they can do with a **More Knowledgeable Other (MKO)** via scaffolding. When Mia encounters a task below her confidence threshold, she explicitly switches into **scaffolding mode**, asks the user to teach or confirm the steps, records the demonstration, and crystallizes it into a reusable skill.

### 2.5 Affective Computing — PAD Emotional State Model
- Russell & Mehrabian's **PAD (Pleasure, Arousal, Dominance)** dimensional emotion space captures continuous emotional state rather than rigid binary sentiment. Mia tracks both **perceived user affect** (from lexical/punctuation/emoji/multilingual cues) and **Mia's own internal homeostatic mood**, adapting reply warmth, pacing, conciseness, and proactivity accordingly.

### 2.6 Universal Device Control — MCP, Android AppFunctions, AccessibilityService, ADB & Matter
- **Model Context Protocol (MCP)** ("USB-C for AI") collapses the `N × M` device integration problem into `N + M` standardized tool/resource declarations. Mia ships a built-in **MCP JSON-RPC 2.0 server** ([`src/mia/protocols/mcp_server.py`](../src/mia/protocols/mcp_server.py)).
- **Android AppFunctions** ([developer.android.com/ai/appfunctions](https://developer.android.com/ai/appfunctions)) acts as an on-device MCP interface for cooperating Android apps, complemented by `AccessibilityService` for legacy/general UI automation and **ADB** for phones, tablets, and Android TVs.
- **Home Assistant MCP & Matter** ([home-assistant.io/integrations/mcp_server](https://www.home-assistant.io/integrations/mcp_server/)) provide vendor-neutral smart-home control across lighting, climate, media, sensors, and energy.

---

## 3. Design Principles Derived From This Research

1. **Start small, grow measurably.** Never pretend a freshly booted agent already knows the user's world. Track explicit developmental metrics across Stages 0→4.
2. **Every action leaves a trace.** Thought traces, memory retrievals, confidence scores, emotion deltas, and safety checks are auditable and inspectable.
3. **Never hallucinate control.** When uncertain, ask the user via ZPD scaffolding instead of guessing or firing irreversible actions.
4. **Local-first & model-agnostic.** Memories belong to the user in local SQLite (`.mia/mia.db`). Plug in Gemini, NVIDIA NIM (Nemotron), OpenAI, Ollama, Anthropic, or zero-key offline `local` mode at any time.
5. **E.D.I.T.H. discipline.** High-impact actions (payments, deletes, messages, locks, shell commands) pass through a strict 4-tier Risk Policy Gate with explicit human confirmation and an instant global kill switch.
