# Human Chat Style & Merged Agent Design

Mia's dialogue layer models **real human messaging** (short texts, casual reactions, social-media micro-acknowledgments) merged directly with her **CoALA cognitive engine & universal device agent**.

## Core Conversational Principles

| Pattern | Robotic (Before) | Mia Human Style (Now) |
| --- | --- | --- |
| Greeting | `Hello! I'm Mia, your developing AI partner. (Stage: Newborn, mood: calm). Tell me your name or preferred language so I can learn about you.` | `Hey! What's up?` / `Hey Ganga! Need anything?` |
| Casual reaction (`lol 😂`) | Generic 3-sentence fallback | `Haha fair 😂` / `Lol yeah` |
| Gratitude (`tysm`) | Generic fallback | `Anytime!` / `Got you 👍` |
| Check-in (`hru`) | Generic fallback | `Feeling calm. You?` |
| Fact learned | `Got it! I stored in long-term semantic memory: user name = Ganga.` | `Nice to meet you, Ganga! Got it.` |
| Memory recall | `Here is what I remember: user name Ganga; user home city Bengaluru.` | `I remember: you're Ganga, in Bengaluru.` |
| ZPD scaffold | Long technical explanation referencing CLI flags | `Don't know that one yet — show me the steps and I'll remember it?` |
| Kill switch | `Emergency kill switch activated. All device actuations are paused...` | `Paused everything. Just say resume whenever.` |

## Social-Media & Texting Cues

- **Emotion lexicon** ([`src/mia/cognition/emotion.py`](../src/mia/cognition/emotion.py)): tracks casual cues (`lol`, `lmao`, `haha`, `fire`, `bet`, `tysm`, `oof`, `ugh`, `bruh`, `smh`, `stressed`, `meh`) and reaction emojis (`😂`, `🤣`, `🔥`, `💯`, `🙌`, `✨`, `😅`, `💀`, `😭`, `😔`, `😤`).
- **Word-boundary intent parsing** ([`src/mia/cognition/language.py`](../src/mia/cognition/language.py)): short greetings (`hi`, `yo`, `gm`, `ok`) use `\b` or exact-match rules so normal words (`which`, `high`) never trigger false greetings.
- **Length budget**: offline casual replies stay **≤ 18 words**, using contractions and zero metadata dumps.
- **External LLMs**: `MiaBrain` injects the same concise, human texting system prompt into Gemini, NVIDIA NIM, OpenAI, Ollama, and Anthropic providers.

## Chat + Agent Merged Loop

Every short message passes through the full agent pipeline:
`LanguageEngine → EmotionEngine → CoALA Recall → Semantic Fact Upsert → DecisionPlanner → SafetyPolicyGate → Universal Device Execution → Reflection → Episode Storage → Stage Promotion`.
