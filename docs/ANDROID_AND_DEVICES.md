# Android Companion App & Universal Device Control Guide

Mia controls devices through a **single capability abstraction** (`DeviceDriver`) and exposes them via both REST/WebSocket and **Model Context Protocol (MCP)**.

---

## 1. Control Channels Supported

| Device Class | Protocol / Driver | Status | Real Hardware Requirements |
| --- | --- | --- | --- |
| **Virtual Simulator** (`android-sim`, `desktop-sim`, `home-sim`) | Built-in `SimulatorDriver` | Ready out-of-the-box | None (enabled by default) |
| **Android (App + Screen + Voice)** | `android/` Kotlin Compose Companion App (WebSocket + `AccessibilityService` + `AppFunctions` + `NotificationListener` + Voice) | Full project included | Android 8.0+ (API 26+), user-granted Accessibility/Notification permissions |
| **Android (USB / Wi-Fi Direct)** | `AndroidAdbDriver` (phones, tablets, Android TV) | Ready | `adb` installed + USB/Wireless Debugging enabled + `MIA_ENABLE_ADB=true` |
| **Workstation / Desktop** | `DesktopDriver` (system info, allowlisted app launch, safe file listing) | Ready | `MIA_ENABLE_DESKTOP=true` + explicit `MIA_DESKTOP_ALLOWLIST` |
| **Smart Home & Matter IoT** | `HomeAssistantDriver` (REST API compatible with Home Assistant / Matter bridges) | Ready | `HOME_ASSISTANT_URL` + `HOME_ASSISTANT_TOKEN` |
| **Any MCP Tool / Device** | `MiaMcpServer` (JSON-RPC 2.0 stdio transport) | Ready | Any MCP host/client (`mia mcp`) |

---

## 2. Setting Up the Native Android Companion App (`android/`)

1. Open `/android` in Android Studio (or build from CLI with Gradle 8.8 + Android SDK 35).
2. Configure your Mia server URL (for example, `ws://<YOUR_LAN_IP>:8765/ws`) and optional `MIA_BRIDGE_TOKEN` in the app's **Connection** card.
3. Explicitly toggle the Android permissions you choose to grant:
   - **Accessibility Service** (`MiaAccessibilityService`) — enables UI hierarchy reading, tapping labeled buttons, scrolling, text input, and global Home/Back/Recents navigation.
   - **Notification Listener** (`MiaNotificationListener`) — optional opt-in perception of incoming notifications so Mia can summarize or alert you.
   - **Microphone** — multilingual speech-to-text input via Android `SpeechRecognizer` and spoken responses via `TextToSpeech`.
4. Tap **KILL SWITCH** inside the app at any moment to immediately freeze all remote actuations.

### Android AppFunctions (On-Device MCP)
The companion app includes [`MiaAppFunctions.kt`](../android/app/src/main/java/com/iganga360/mia/appfunctions/MiaAppFunctions.kt), defining typed, discoverable capability contracts aligned with Android's [AppFunctions](https://developer.android.com/ai/appfunctions) architecture so cooperating apps expose structured actions cleanly without brittle screen scraping.

---

## 3. Running Mia via ADB (No Companion App Needed)

```bash
export MIA_ENABLE_ADB=true
export MIA_ADB_SERIAL=emulator-5554  # optional if only one device attached
mia devices
```

Supported safe actions: `status`, `battery`, `open_app`, `tap`, `swipe`, `input_text`, `keyevent` (Home, Back, Recents, Volume, Media).
All package names, serials, coordinates, and keyevents are strictly validated and executed with `subprocess.run([...], shell=False)`.

---

## 4. Connecting as an MCP Server

```bash
mia mcp
```

Standard JSON-RPC 2.0 methods supported:
- `initialize`
- `tools/list` (`mia_chat`, `mia_status`, `mia_sleep_consolidate`, `mia_list_devices`, `mia_execute_device_action`, `mia_recall_memory`, `mia_teach_skill`, `mia_safety_toggle`)
- `tools/call`
- `resources/list` / `resources/read` (`mia://state/growth`, `mia://state/affect`, `mia://devices/inventory`)

---

## 5. Connecting Home Assistant / Matter IoT

```bash
export HOME_ASSISTANT_URL=http://homeassistant.local:8123
export HOME_ASSISTANT_TOKEN=your_long_lived_token
```

Mia auto-discovers controllable entities (`light.*`, `switch.*`, `climate.*`, `fan.*`, `media_player.*`, `cover.*`, `lock.*`). Note that `lock.*` operations are automatically classified as `CRITICAL` and always require human confirmation before execution.
