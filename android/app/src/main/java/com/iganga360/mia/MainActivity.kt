package com.iganga360.mia

import android.content.Intent
import android.os.Bundle
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.iganga360.mia.network.MiaBridgeClient
import com.iganga360.mia.protocol.BridgeMessage
import com.iganga360.mia.voice.MiaVoiceController

private val BgDark = Color(0xFF070B14)
private val CardDark = Color(0xFF101828)
private val CyanAccent = Color(0xFF22D3EE)
private val VioletAccent = Color(0xFFA78BFA)
private val DangerRed = Color(0xFFEF4444)

class MainActivity : ComponentActivity() {

    private var voice: MiaVoiceController? = null
    private var bridge: MiaBridgeClient? = null

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        voice = MiaVoiceController(this)

        setContent {
            var wsUrl by remember { mutableStateOf("ws://10.0.2.2:8765/ws") }
            var token by remember { mutableStateOf("") }
            var prompt by remember { mutableStateOf("") }
            var statusText by remember { mutableStateOf("Disconnected") }
            var lastReply by remember { mutableStateOf("Ready to connect to your Mia Brain.") }

            MiaCompanionScreen(
                wsUrl = wsUrl,
                token = token,
                prompt = prompt,
                statusText = statusText,
                lastReply = lastReply,
                onWsUrlChange = { wsUrl = it },
                onTokenChange = { token = it },
                onPromptChange = { prompt = it },
                onConnect = {
                    bridge?.disconnect()
                    bridge = MiaBridgeClient(
                        onConnected = { runOnUiThread { statusText = "Connected" } },
                        onMessage = { msg ->
                            runOnUiThread {
                                val data = msg.payload.optJSONObject("data")
                                val reply = data?.optString("reply").orEmpty()
                                val lang = data?.optString("language", "en").orEmpty()
                                if (reply.isNotBlank()) {
                                    lastReply = reply
                                    voice?.speak(reply, lang)
                                } else {
                                    lastReply = "Received: ${msg.type}"
                                }
                            }
                        },
                        onDisconnected = { reason ->
                            runOnUiThread { statusText = "Offline: $reason" }
                        },
                    )
                    bridge?.connect(wsUrl, token.ifBlank { null })
                },
                onSend = {
                    if (prompt.isNotBlank()) {
                        bridge?.send(BridgeMessage.chat(prompt))
                        prompt = ""
                    }
                },
                onKillSwitch = {
                    bridge?.send(BridgeMessage.kill())
                    lastReply = "Emergency Kill Switch triggered."
                },
                onOpenAccessibility = {
                    startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))
                },
            )
        }
    }

    override fun onDestroy() {
        bridge?.disconnect()
        voice?.shutdown()
        super.onDestroy()
    }
}

@Composable
private fun MiaCompanionScreen(
    wsUrl: String,
    token: String,
    prompt: String,
    statusText: String,
    lastReply: String,
    onWsUrlChange: (String) -> Unit,
    onTokenChange: (String) -> Unit,
    onPromptChange: (String) -> Unit,
    onConnect: () -> Unit,
    onSend: () -> Unit,
    onKillSwitch: () -> Unit,
    onOpenAccessibility: () -> Unit,
) {
    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(BgDark)
            .verticalScroll(rememberScrollState())
            .padding(20.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        Text("MIA", color = Color.White, fontSize = 32.sp, fontWeight = FontWeight.Bold, letterSpacing = 4.sp)
        Text("Developmental AI Companion · $statusText", color = CyanAccent, fontSize = 13.sp)

        Card(colors = CardDefaults.cardColors(containerColor = CardDark), shape = RoundedCornerShape(16.dp)) {
            Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text("Brain Connection", color = Color.White, fontWeight = FontWeight.SemiBold)
                OutlinedTextField(
                    value = wsUrl,
                    onValueChange = onWsUrlChange,
                    label = { Text("Mia WebSocket URL") },
                    modifier = Modifier.fillMaxWidth(),
                    singleLine = true,
                )
                OutlinedTextField(
                    value = token,
                    onValueChange = onTokenChange,
                    label = { Text("Optional Bridge Token") },
                    modifier = Modifier.fillMaxWidth(),
                    singleLine = true,
                )
                Row(horizontalArrangement = Arrangement.spacedBy(10.dp)) {
                    Button(
                        onClick = onConnect,
                        colors = ButtonDefaults.buttonColors(containerColor = CyanAccent, contentColor = BgDark),
                    ) { Text("Connect") }
                    OutlinedButton(onClick = onOpenAccessibility) {
                        Text("Permissions", color = VioletAccent)
                    }
                }
            }
        }

        Card(colors = CardDefaults.cardColors(containerColor = CardDark), shape = RoundedCornerShape(16.dp)) {
            Column(modifier = Modifier.padding(16.dp), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                Text("Talk to Mia (25+ Languages)", color = Color.White, fontWeight = FontWeight.SemiBold)
                Text(lastReply, color = Color(0xFFD1D5DB), fontSize = 14.sp)
                OutlinedTextField(
                    value = prompt,
                    onValueChange = onPromptChange,
                    label = { Text("Message Mia...") },
                    modifier = Modifier.fillMaxWidth(),
                )
                Button(
                    onClick = onSend,
                    colors = ButtonDefaults.buttonColors(containerColor = VioletAccent, contentColor = BgDark),
                    modifier = Modifier.fillMaxWidth(),
                ) { Text("Send") }
            }
        }

        Spacer(modifier = Modifier.height(6.dp))
        Button(
            onClick = onKillSwitch,
            colors = ButtonDefaults.buttonColors(containerColor = DangerRed, contentColor = Color.White),
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(12.dp),
        ) {
            Text("EMERGENCY KILL SWITCH", fontWeight = FontWeight.Bold)
        }
    }
}
