# Android Companion APK Guide

Mia's Android companion app (`com.iganga360.mia`, Kotlin + Jetpack Compose, API 26–35) connects directly to Mia's FastAPI + WebSocket bridge with voice STT, multilingual TTS, device executor, and an emergency kill switch.

## Verified Debug APK Artifact (`v1.1.0`)

- **File**: `MiaCompanion-v1.1.0-debug.apk` (`8.3 MB`)
- **SHA-256**: `c2ecd03b114f96be741052481d6070e966c1520425e4393c81a0d7995d576654`
- **Verified CI Build**: GitHub Actions run [`#52243869205`](https://github.com/iganga360/mia/actions/runs/52243869205) (`android` job, artifact `MiaCompanion-v1.1.0-debug-apk`)
- **PR #3 Build**: Run [`#52245487501`](https://github.com/iganga360/mia/actions/runs/52245487501) (`android` job)

## Build Locally

```bash
cd android
gradle --no-daemon testDebugUnitTest assembleDebug
# Output: android/app/build/outputs/apk/debug/app-debug.apk
```

## Install via ADB

```bash
adb install -r MiaCompanion-v1.1.0-debug.apk
```
