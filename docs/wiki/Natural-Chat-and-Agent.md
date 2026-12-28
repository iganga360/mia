# Natural Chat & Merged Agent

Mia chats in a **short, realistic, human texting style** while keeping her full **CoALA memory, emotion engine, safety gate, and device tools** active on every turn.

## Highlights

- Concise 1-line human replies (≤ 18 words offline) with contractions and natural warmth
- Social-media & texting cue detection (`lol`, `lmao`, `fire`, `tysm`, `hru`, `oof`, `ugh`, `😂`, `🔥`, `😭`, `🙏`)
- Word-boundary intent matching so normal words (`which`, `high`) never trigger false greetings
- Natural memory recall (`I remember: you're Ganga, in Bengaluru.`) instead of raw triples
- Same concise human persona injected into external LLM providers (`gemini`, `nvidia`, `openai`, `ollama`, `anthropic`)

## Quick Examples

```text
you> hey mia
mia> Hey! What's up?

you> My name is Ganga and I live in Bengaluru
mia> Noted — name: Ganga, home city: Bengaluru.

you> hey!
mia> Hey Ganga! Need anything?

you> battery?
mia> Battery is at 82% (charging).

you> unlock front door
mia> Need your okay first (cfm_...) — ...
```
