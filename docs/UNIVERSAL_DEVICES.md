# Universal Cross-Device Setup Guide

Mia is designed to run on **every device you own** from a single local-first cognitive core (`mia-agent`).

## Compatibility Matrix

| Device / Platform | Mode | How It Connects | Status |
| --- | --- | --- | :---: |
| **Android Phone / Tablet** | Native Kotlin Companion App (`android/`) | WebSocket `/ws` + Accessibility + AppFunctions + Voice STT/TTS | Full |
| **Android (USB / Wireless)** | `AndroidAdbDriver` | Safe `adb` subprocess (`shell=False`) | Full |
| **iOS / iPadOS (iPhone, iPad)** | Installable **PWA** + Web Speech + Siri Shortcuts (`POST /api/chat`) | Safari → *Share → Add to Home Screen* | Full |
| **macOS** | Python Wheel / CLI + `DesktopDriver` + Installable PWA | `pip install` / `osascript` notify / `pbcopy` / `pmset` | Full |
| **Windows 10 / 11** | Python Wheel / CLI + `DesktopDriver` + Installable PWA | `pip install` / `clip` / `webbrowser` / Edge or Chrome App | Full |
| **Linux Desktop / Server** | Python Wheel / CLI + `DesktopDriver` + systemd / Docker | `pip install` / `notify-send` / `wl-copy` / `/sys/class/power_supply` | Full |
| **Raspberry Pi / Homelab (ARM64)** | Multi-arch Docker Compose | `docker compose up -d` | Full |
| **Smart Home (Matter / Zigbee / Z-Wave)** | `HomeAssistantDriver` | Home Assistant REST API (lights, climate, fan, media, scenes, locks) | Full |
| **Wear OS / Watch / Smart TV / Custom** | `UniversalCompanionHub` | WebSocket `/ws` `register` with custom `kind` & `capabilities` | Full |
| **Any AI Host / IDE / Agent** | MCP JSON-RPC 2.0 | `mia mcp` (stdio) or `POST /api/mcp` (remote HTTP) | Full |

---

## 1. Quick LAN Pairing (Phones, Tablets & Browsers)

Always set a strong `MIA_BRIDGE_TOKEN` before exposing Mia on your Wi-Fi:

```bash
export MIA_BRIDGE_TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
mia serve --lan
```

Check your exact device URLs anytime with:

```bash
mia pair
```

Or click **Pair Device** in the Web Command Center HUD.

## 2. Installable PWA (iOS, iPadOS, Android, macOS, Windows, Linux)

1. Open `http://<your-lan-ip>:8765/?token=<MIA_BRIDGE_TOKEN>` (or `http://127.0.0.1:8765` locally).
2. **iOS / iPadOS (Safari)**: Tap *Share* → **Add to Home Screen**.
3. **Android / ChromeOS / Windows / macOS / Linux (Chrome or Edge)**: Click **Install App** in the Mia header (or the browser install icon).

The HUD adapts cleanly down to 320px viewports, respects device safe-area notches (`viewport-fit=cover`), provides 44×44 touch targets on touchscreens, syncs live across devices over WebSocket, and optionally uses Web Speech API for voice input and spoken replies.

## 3. Universal WebSocket Device Registration

Any custom client (Android, iOS, macOS, Windows, Linux, Wear OS, TV, Raspberry Pi) can register over `ws://<host>:8765/ws`:

```json
{
  "type": "register",
  "device_id": "ipad-studio",
  "device_name": "Studio iPad Pro",
  "kind": "ipados",
  "platform": "iPadOS",
  "state": { "battery": 88 },
  "capabilities": [
    { "name": "notify", "description": "Display alert", "risk_tier": "low_impact" },
    { "name": "open_url", "description": "Open link", "risk_tier": "low_impact" }
  ]
}
```

Every `kill`, `resume`, `sleep`, `confirm`, and `chat` update broadcasts live to all connected devices and HUD tabs.

## 4. Docker / Raspberry Pi Deployment

```bash
cp .env.example .env
# Edit .env and set MIA_BRIDGE_TOKEN + optional LLM or Home Assistant keys
docker compose up -d
```

Persistent memory lives in the `mia-data` volume (`/data/mia.db`).

## 5. Portable Memory Backup & Restore Across Devices

```bash
# Export from laptop / server
mia export -o mia-backup.json

# Restore on a new PC, Raspberry Pi, or container
mia import mia-backup.json
```

You can also click **Export Memory** in the Web HUD or call `GET /api/export` and `POST /api/import`.

## 6. Environment Diagnostics

```bash
mia doctor
```

Inspects Python version, OS, writable memory directory, installed drivers (`adb`, desktop notification & clipboard tools, Home Assistant), LLM provider, auth status, and LAN IP.
