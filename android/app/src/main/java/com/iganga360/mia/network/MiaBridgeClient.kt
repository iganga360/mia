package com.iganga360.mia.network

import android.os.Handler
import android.os.Looper
import com.iganga360.mia.protocol.BridgeMessage
import okhttp3.OkHttpClient
import okhttp3.Request
import okhttp3.Response
import okhttp3.WebSocket
import okhttp3.WebSocketListener
import java.net.URLEncoder
import java.nio.charset.StandardCharsets
import java.util.concurrent.TimeUnit
import kotlin.math.min

/**
 * Reusable OkHttp WebSocket bridge client with exponential-backoff auto-reconnect
 * and clean shutdown (fixes thread-pool leak on repeated connects).
 */
class MiaBridgeClient(
    private val onConnected: () -> Unit,
    private val onMessage: (BridgeMessage) -> Unit,
    private val onDisconnected: (String) -> Unit,
) {
    private val client = OkHttpClient.Builder()
        .pingInterval(25, TimeUnit.SECONDS)
        .connectTimeout(10, TimeUnit.SECONDS)
        .readTimeout(0, TimeUnit.MILLISECONDS)
        .build()

    private val handler = Handler(Looper.getMainLooper())
    private var socket: WebSocket? = null
    private var manualDisconnect = false
    private var lastUrl: String? = null
    private var lastToken: String? = null
    private var retryAttempt = 0
    private var reconnectRunnable: Runnable? = null

    fun connect(baseWsUrl: String, token: String? = null) {
        val cleanUrl = baseWsUrl.trim()
        if (!BridgeMessage.isAllowedBridgeUrl(cleanUrl)) {
            onDisconnected("URL must start with ws:// or wss://")
            return
        }
        cancelReconnect()
        manualDisconnect = false
        lastUrl = cleanUrl
        lastToken = token
        retryAttempt = 0
        openSocket(cleanUrl, token)
    }

    private fun openSocket(baseWsUrl: String, token: String?) {
        socket?.close(1000, "Reconnecting")
        socket = null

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
                    retryAttempt = 0
                    onConnected()
                }

                override fun onMessage(webSocket: WebSocket, text: String) {
                    runCatching { BridgeMessage.parse(text) }
                        .onSuccess(onMessage)
                }

                override fun onClosing(webSocket: WebSocket, code: Int, reason: String) {
                    webSocket.close(1000, null)
                    onDisconnected(reason.ifBlank { "Closed ($code)" })
                    scheduleReconnect()
                }

                override fun onFailure(webSocket: WebSocket, t: Throwable, response: Response?) {
                    onDisconnected(t.message ?: "Connection failed")
                    scheduleReconnect()
                }
            },
        )
    }

    private fun scheduleReconnect() {
        if (manualDisconnect) return
        val url = lastUrl ?: return
        cancelReconnect()
        val delayMs = min(30_000L, 1_500L shl min(retryAttempt, 4))
        retryAttempt += 1
        val task = Runnable {
            if (!manualDisconnect) openSocket(url, lastToken)
        }
        reconnectRunnable = task
        handler.postDelayed(task, delayMs)
    }

    private fun cancelReconnect() {
        reconnectRunnable?.let { handler.removeCallbacks(it) }
        reconnectRunnable = null
    }

    fun send(msg: BridgeMessage): Boolean = socket?.send(msg.toJsonString()) ?: false

    fun disconnect() {
        manualDisconnect = true
        cancelReconnect()
        socket?.close(1000, "Client disconnected")
        socket = null
    }

    fun shutdown() {
        disconnect()
        client.dispatcher.executorService.shutdown()
        client.connectionPool.evictAll()
    }
}
