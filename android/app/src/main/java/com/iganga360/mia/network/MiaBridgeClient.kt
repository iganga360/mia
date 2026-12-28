package com.iganga360.mia.network

import com.iganga360.mia.protocol.BridgeMessage
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import java.net.URLEncoder
import java.nio.charset.StandardCharsets
import java.util.concurrent.TimeUnit

/**
 * Authenticated OkHttp WebSocket client linking the Android device to Mia Brain.
 */
class MiaBridgeClient(
    private val onConnected: () -> Unit,
    private val onMessage: (BridgeMessage) -> Unit,
    private val onDisconnected: (String) -> Unit,
) {
    private val client = OkHttpClient.Builder()
        .pingInterval(25, TimeUnit.SECONDS)
        .build()

    private var socket: WebSocket? = null

    fun connect(baseWsUrl: String, token: String? = null) {
        disconnect()
        if (!BridgeMessage.isAllowedBridgeUrl(baseWsUrl)) {
            onDisconnected("Bridge URL must start with ws:// or wss://")
            return
        }
        val finalUrl = if (!token.isNullOrBlank()) {
            val sep = if (baseWsUrl.contains("?")) "&" else "?"
            val encoded = URLEncoder.encode(token.trim(), StandardCharsets.UTF_8.name())
            "$baseWsUrl${sep}token=$encoded"
        } else {
            baseWsUrl
        }

        val req = Request.Builder().url(finalUrl).build()
        socket = client.newWebSocket(
            req,
            object : WebSocketListener() {
                override fun onOpen(webSocket: WebSocket, response: Response) {
                    onConnected()
                }

                override fun onMessage(webSocket: WebSocket, text: String) {
                    runCatching { BridgeMessage.parse(text) }
                        .onSuccess(onMessage)
                }

                override fun onClosing(webSocket: WebSocket, code: Int, reason: String) {
                    webSocket.close(1000, null)
                    onDisconnected(reason.ifBlank { "Closed ($code)" })
                }

                override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
                    onDisconnected(t.message ?: "Connection failed")
                }
            },
        )
    }

    fun send(msg: BridgeMessage): Boolean = socket?.send(msg.toJsonString()) ?: false

    fun disconnect() {
        socket?.close(1000, "Client disconnected")
        socket = null
    }
}
