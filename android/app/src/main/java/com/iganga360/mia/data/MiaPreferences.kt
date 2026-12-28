package com.iganga360.mia.data

import android.content.Context

/**
 * Persistent local preferences for Mia Companion settings (non-secret defaults + optional token).
 */
class MiaPreferences(context: Context) {
    private val prefs = context.getSharedPreferences("mia_companion_prefs", Context.MODE_PRIVATE)

    var wsUrl: String
        get() = prefs.getString("ws_url", "ws://10.0.2.2:8765/ws") ?: "ws://10.0.2.2:8765/ws"
        set(value) = prefs.edit().putString("ws_url", value.trim()).apply()

    var bridgeToken: String
        get() = prefs.getString("bridge_token", "") ?: ""
        set(value) = prefs.edit().putString("bridge_token", value.trim()).apply()

    var deviceId: String
        get() = prefs.getString("device_id", "android-companion") ?: "android-companion"
        set(value) = prefs.edit().putString("device_id", value.trim().ifBlank { "android-companion" }).apply()

    var deviceName: String
        get() = prefs.getString("device_name", "Mia Android Phone") ?: "Mia Android Phone"
        set(value) = prefs.edit().putString("device_name", value.trim().ifBlank { "Mia Android Phone" }).apply()

    var preferredLang: String
        get() = prefs.getString("preferred_lang", "en") ?: "en"
        set(value) = prefs.edit().putString("preferred_lang", value).apply()

    var autoSpeak: Boolean
        get() = prefs.getBoolean("auto_speak", true)
        set(value) = prefs.edit().putBoolean("auto_speak", value).apply()
}
