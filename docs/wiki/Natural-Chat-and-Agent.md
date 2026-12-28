# Natural Chat & Merged Agent

Mia chats clean, short, and human—**no unsolicited suggestions, menus, or filler questions**—while auto-selecting the right skill mode and actions underneath.

## Auto-Select & Toggleable Skill Modes (`ON` / `OFF`)

When **Auto-Select** is ON (default), Mia automatically picks the matching enabled skill mode(s) per message and goal.

- `01` **Web Search** — search, fact-check, summarize live info
- `02` **Social Media** — hooks, captions, comments, trend reads
- `03` **Reverse Engineering** — break down apps, APIs, binaries, protocols, flows
- `04` **Coding & Systems** — build, debug, refactor, automate
- `05` **Device & IoT** — Android, Desktop, Matter/Home Assistant
- `06` **Security & Safety** — threat checks, rulesets, audit logs, kill switch
- `07` **Writing & Design** — clean copy, UI layout, concise docs
- `08` **Analytics & Strategy** — metrics, retention, growth loops
- `35` **Project Management** — Track tasks, dependencies and progress
- `36` **Business Intelligence** — Generate operational insights
- `37` **Inventory Management** — Track stock through connected systems
- `38` **Financial Analysis** — Analyse budgets, expenses and financial data
- `39` **Sales Automation** — Support lead management and follow-ups
- `40` **Multi-Agent Coordination** — Coordinate specialised agents and workflows where supported

## Step-by-Step Goal Tracker

Track multi-step goals with explicit step statuses (`pending` → `in_progress` → `done` / `blocked`) in the **Goals** tab or via `GET/POST /api/goals`.

## Strong Memory (`ON` / `OFF`)

- **ON (default):** saves personal facts, recalls context naturally, and builds long-term episodes.
- **OFF:** pauses saving/recalling personal facts (existing facts stay untouched).

## Instagram-Style Mindset Graph (100% Local)

Ranked topic affinities (`0–100%`) using frequency, recency decay, message depth, and positive/negative cues (`🔥`, `love`, `meh`, `ugh`). Inspect or reset anytime via the **Mindset** tab or `/api/interests`.
