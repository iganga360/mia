# Safety, Privacy & Human-in-the-Loop Governance

Inspired by E.D.I.T.H.'s ownership transfer protocol and J.A.R.V.I.S.'s calm reliability, Mia enforces **safety structurally in code**, not merely in LLM prompts.

---

## 1. Four-Tier Risk Policy Gate

Every device or system action must declare a `RiskTier` before execution:

| Tier | Examples | Default Policy |
| --- | --- | --- |
| `READ_ONLY` | Battery level, screen hierarchy read, weather/status, list devices, sensor read | Auto-approved when kill switch is off |
| `LOW_IMPACT` | Toggle room light, adjust media volume, open allowlisted app, set local alarm, navigate Home | Auto-approved (or logged) |
| `SENSITIVE` | Send message/email, tap arbitrary coordinates on unknown app, modify files outside scratch, call phone number | **Requires explicit human confirmation ticket** (`MIA_REQUIRE_CONFIRMATION_SENSITIVE=true`) |
| `CRITICAL` | Financial payment/transfer, factory reset, delete user data, unlock smart door lock, arbitrary shell command | **ALWAYS requires explicit human confirmation ticket** + warning rationale |

## 2. Confirmation Ticket Protocol

1. Decision engine submits an `ActionRequest` to [`SafetyPolicyGate`](../src/mia/safety/policy.py).
2. If confirmation is required, Mia persists a `pending_confirmation` record with a unique UUID, action preview, target device, risk rationale, and TTL (default 10 minutes).
3. Mia replies politely in the user's language summarizing exactly what will happen and waits.
4. Only after the owner calls `/api/confirmations/{id}/approve` (CLI, Web HUD, or Android app biometric/tap prompt) does Mia execute the exact frozen payload. Denials feed negative feedback into reflection memory so Mia adapts.

## 3. Global Emergency Kill Switch

- Calling `POST /api/safety/kill` (or `mia kill`, or tapping the prominent **KILL SWITCH** in the Android app or Web HUD) immediately sets `kill_switch_active = true` in durable SQLite state.
- While active, **all device actuations are blocked** immediately (read-only status/audit remains accessible so the owner can inspect what happened).
- Re-enabling requires explicit `mia resume` / `POST /api/safety/resume`.

## 4. Local-First Privacy & Security Controls

- **All memories stay local** in `.mia/mia.db` (excluded from Git via `.gitignore`).
- **No hardcoded secrets**: LLM keys, Home Assistant tokens, and bridge tokens are read exclusively from environment variables.
- **Optional authenticated bridge**: set `MIA_BRIDGE_TOKEN` to require `Authorization: Bearer <token>` on API/WebSocket calls (including from the Android companion app).
- **Command injection protection**: ADB and Desktop drivers invoke subprocesses with argument arrays (`shell=False`), validate device serials, package names, and coordinate bounds, and enforce allowlists.
- **Immutable audit log**: every perception, action request, approval, denial, execution result, kill-switch toggle, and stage promotion is appended to SQLite `audit_log`.
