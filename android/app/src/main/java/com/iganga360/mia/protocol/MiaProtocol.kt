package com.iganga360.mia.protocol

import org.json.JSONArray
import org.json.JSONObject

/**
 * Typed protocol contracts exchanged between the Android Companion App and Mia Brain WebSocket bridge.
 */
data class BridgeMessage(
    val type: String,
    val payload: JSONObject = JSONObject(),
) {
    fun toJsonString(): String {
        val root = JSONObject()
        root.put("type", type)
        payload.keys().forEach { key ->
            if (key != "type") root.put(key, payload.get(key))
        }
        return root.toString()
    }

    companion object {
        fun register(deviceId: String, deviceName: String, state: Map<String, Any> = emptyMap()): BridgeMessage {
            val stateJson = JSONObject()
            state.forEach { (k, v) -> stateJson.put(k, v) }
            return BridgeMessage(
                "register",
                JSONObject()
                    .put("device_id", deviceId)
                    .put("device_name", deviceName)
                    .put("state", stateJson),
            )
        }

        fun chat(message: String): BridgeMessage =
            BridgeMessage("chat", JSONObject().put("message", message))

        fun sleep(): BridgeMessage = BridgeMessage("sleep")

        fun kill(): BridgeMessage = BridgeMessage("kill")

        fun resume(): BridgeMessage = BridgeMessage("resume")

        fun status(): BridgeMessage = BridgeMessage("status")

        fun confirm(confirmationId: String, approved: Boolean): BridgeMessage =
            BridgeMessage(
                "confirm",
                JSONObject()
                    .put("confirmation_id", confirmationId)
                    .put("approved", approved),
            )

        fun actionResult(
            requestId: String,
            ok: Boolean,
            message: String,
            data: Map<String, Any?> = emptyMap(),
        ): BridgeMessage {
            val inner = JSONObject()
            data.forEach { (k, v) ->
                if (v is List<*>) {
                    inner.put(k, JSONArray(v))
                } else {
                    inner.put(k, v ?: JSONObject.NULL)
                }
            }
            return BridgeMessage(
                "action_result",
                JSONObject()
                    .put("request_id", requestId)
                    .put("ok", ok)
                    .put("message", message)
                    .put("data", inner),
            )
        }

        fun telemetry(deviceId: String, data: Map<String, Any>): BridgeMessage {
            val inner = JSONObject()
            data.forEach { (k, v) -> inner.put(k, v) }
            return BridgeMessage(
                "telemetry",
                JSONObject()
                    .put("device_id", deviceId)
                    .put("payload", inner),
            )
        }

        fun parse(raw: String): BridgeMessage {
            val json = JSONObject(raw)
            val type = json.optString("type", "unknown")
            return BridgeMessage(type, json)
        }

        fun isAllowedBridgeUrl(url: String): Boolean {
            val trimmed = url.trim()
            return (trimmed.startsWith("ws://") || trimmed.startsWith("wss://")) && trimmed.length > 6
        }

        fun resolveAppAlias(name: String): String = when (name.trim().lowercase()) {
            "youtube" -> "com.google.android.youtube"
            "maps", "google maps" -> "com.google.android.apps.maps"
            "chrome", "browser" -> "com.android.chrome"
            "gmail" -> "com.google.android.gm"
            "whatsapp" -> "com.whatsapp"
            "spotify" -> "com.spotify.music"
            "netflix" -> "com.netflix.mediaclient"
            "camera" -> "com.android.camera2"
            "settings" -> "com.android.settings"
            "calculator" -> "com.google.android.calculator"
            else -> name.trim()
        }
    }
}
