package com.iganga360.mia.protocol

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
        payload.keys().forEach { key -> root.put(key, payload.get(key)) }
        return root.toString()
    }

    companion object {
        fun chat(message: String): BridgeMessage =
            BridgeMessage("chat", JSONObject().put("message", message))

        fun kill(): BridgeMessage = BridgeMessage("kill")

        fun status(): BridgeMessage = BridgeMessage("status")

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

        fun isAllowedBridgeUrl(url: String): Boolean =
            url.startsWith("ws://") || url.startsWith("wss://")
    }
}
