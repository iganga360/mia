# Natural Chat & Merged Agent

Mia chats clean, short, and human—**no unsolicited suggestions, menus, or filler questions**—while keeping her full agent loop active underneath.

## Built-in Toggleable Skill Modes (`ON` / `OFF`)

- **Web Search** (`web_search`)
- **Social Media** (`social_media`)
- **Reverse Engineering** (`reverse_engineering`)
- **Coding & Systems** (`coding_systems`)
- **Device & IoT** (`device_control`)
- **Security & Safety** (`security_safety`)
- **Writing & Design** (`writing_design`)
- **Analytics & Strategy** (`analytics_strategy`)

## Strong Memory (`ON` / `OFF`)

- **ON (default):** saves personal facts, recalls context naturally, and builds long-term episodes.
- **OFF:** pauses saving new personal facts and disables long-term recall in chat (existing memories stay untouched until switched back ON).

## Instagram-Style Mindset Graph (100% Local)

Mia tracks ranked topic affinities (`0–100%`) using frequency, recency decay, message depth, and positive/negative reaction cues (`🔥`, `love`, `meh`, `ugh`). Fully visible and resettable in the **Mindset** tab or via `GET /api/interests` & `POST /api/interests/reset`.
