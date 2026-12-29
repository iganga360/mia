package com.iganga360.mia

import android.Manifest
import android.content.Intent
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.animation.core.Animatable
import androidx.compose.animation.core.FastOutSlowInEasing
import androidx.compose.animation.core.animateFloatAsState
import androidx.compose.animation.core.tween
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.key
import androidx.compose.runtime.remember
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.foundation.Image
import androidx.compose.foundation.background
import androidx.compose.foundation.horizontalScroll
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.FilterChip
import androidx.compose.material3.LinearProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Switch
import androidx.compose.material3.Tab
import androidx.compose.material3.TabRow
import androidx.compose.material3.Text
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableFloatStateOf
import androidx.compose.runtime.mutableIntStateOf
import androidx.compose.runtime.mutableStateListOf
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.res.painterResource
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import androidx.core.content.ContextCompat
import com.iganga360.mia.data.MiaPreferences
import com.iganga360.mia.network.MiaBridgeClient
import com.iganga360.mia.protocol.BridgeMessage
import com.iganga360.mia.service.MiaForegroundService
import com.iganga360.mia.system.MiaDeviceExecutor
import com.iganga360.mia.system.MiaPermissionsHelper
import com.iganga360.mia.voice.MiaVoiceController
import org.json.JSONObject

private val BgDark = Color(0xFF070B14)
private val CardDark = Color(0xFF101828)
private val CyanAccent = Color(0xFF22D3EE)
private val VioletAccent = Color(0xFFA78BFA)
private val EmeraldAccent = Color(0xFF34D399)
private val DangerRed = Color(0xFFEF4444)

private data class ChatBubble(val isUser: Boolean, val text: String, val meta: String = "")
private data class PendingTicket(val id: String, val reason: String)

class MainActivity : ComponentActivity() {

    private lateinit var prefs: MiaPreferences
    private lateinit var executor: MiaDeviceExecutor
    private var voice: MiaVoiceController? = null
    private var bridge: MiaBridgeClient? = null

    private var wsUrl by mutableStateOf("")
    private var token by mutableStateOf("")
    private var deviceId by mutableStateOf("")
    private var deviceName by mutableStateOf("")
    private var selectedLang by mutableStateOf("en")
    private var autoSpeak by mutableStateOf(true)
    private var isListening by mutableStateOf(false)
    private var statusText by mutableStateOf("Disconnected")
    private var connected by mutableStateOf(false)
    private var killActive by mutableStateOf(false)
    private var stageLabel by mutableStateOf("Stage 1 · Newborn")
    private var moodLabel by mutableStateOf("calm")
    private var xpValue by mutableIntStateOf(0)
    private var episodesCount by mutableIntStateOf(0)
    private var factsCount by mutableIntStateOf(0)
    private var skillsCount by mutableIntStateOf(0)
    private var sleepCycles by mutableIntStateOf(0)
    private var progressNext by mutableFloatStateOf(0f)
    private var pleasure by mutableFloatStateOf(0.25f)
    private var arousal by mutableFloatStateOf(0f)
    private var dominance by mutableFloatStateOf(0.25f)
    private val messages = mutableStateListOf<ChatBubble>()
    private val pendingTickets = mutableStateListOf<PendingTicket>()

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        prefs = MiaPreferences(this)
        executor = MiaDeviceExecutor(this)
        voice = MiaVoiceController(this)

        wsUrl = prefs.wsUrl
        token = prefs.bridgeToken
        deviceId = prefs.deviceId
        deviceName = prefs.deviceName
        selectedLang = prefs.preferredLang
        autoSpeak = prefs.autoSpeak

        messages.add(
            ChatBubble(
                isUser = false,
                text = "Hello! I'm Mia Companion v1.1. Connect to your Mia Brain to talk in 25+ languages, monitor growth, approve safety tickets, or control this phone safely.",
                meta = "Ready",
            ),
        )

        bridge = MiaBridgeClient(
            onConnected = {
                runOnUiThread {
                    connected = true
                    statusText = "Connected"
                    bridge?.send(BridgeMessage.register(deviceId, deviceName, executor.readBattery()))
                }
            },
            onMessage = { msg -> runOnUiThread { handleIncoming(msg) } },
            onDisconnected = { reason ->
                runOnUiThread {
                    connected = false
                    statusText = "Offline: $reason"
                }
            },
        )

        MiaForegroundService.onEmergencyStop = {
            runOnUiThread { triggerKillSwitch() }
        }

        setContent {
            val micLauncher = rememberLauncherForActivityResult(
                ActivityResultContracts.RequestPermission(),
            ) { granted ->
                if (granted) startVoiceInput()
                else messages.add(ChatBubble(false, "Microphone permission is needed for voice input.", "Permissions"))
            }

            MaterialTheme(
                colorScheme = darkColorScheme(
                    primary = CyanAccent,
                    secondary = VioletAccent,
                    background = BgDark,
                    surface = CardDark,
                ),
            ) {
                MiaCompanionApp(
                    wsUrl = wsUrl,
                    token = token,
                    deviceId = deviceId,
                    deviceName = deviceName,
                    selectedLang = selectedLang,
                    autoSpeak = autoSpeak,
                    isListening = isListening,
                    connected = connected,
                    statusText = statusText,
                    killActive = killActive,
                    stageLabel = stageLabel,
                    moodLabel = moodLabel,
                    xpValue = xpValue,
                    episodesCount = episodesCount,
                    factsCount = factsCount,
                    skillsCount = skillsCount,
                    sleepCycles = sleepCycles,
                    progressNext = progressNext,
                    pleasure = pleasure,
                    arousal = arousal,
                    dominance = dominance,
                    messages = messages,
                    pendingTickets = pendingTickets,
                    permissions = MiaPermissionsHelper.check(this),
                    onWsUrlChange = { wsUrl = it; prefs.wsUrl = it },
                    onTokenChange = { token = it; prefs.bridgeToken = it },
                    onDeviceIdChange = { deviceId = it; prefs.deviceId = it },
                    onDeviceNameChange = { deviceName = it; prefs.deviceName = it },
                    onLangSelect = { selectedLang = it; prefs.preferredLang = it },
                    onAutoSpeakToggle = { autoSpeak = it; prefs.autoSpeak = it },
                    onConnect = {
                        prefs.wsUrl = wsUrl
                        prefs.bridgeToken = token
                        prefs.deviceId = deviceId
                        prefs.deviceName = deviceName
                        statusText = "Connecting..."
                        bridge?.connect(wsUrl, token.ifBlank { null })
                    },
                    onDisconnect = {
                        bridge?.disconnect()
                        connected = false
                        statusText = "Disconnected"
                    },
                    onSendChat = { text ->
                        messages.add(ChatBubble(true, text))
                        val sent = bridge?.send(BridgeMessage.chat(text)) ?: false
                        if (!sent) {
                            messages.add(ChatBubble(false, "Not connected to Mia Brain yet. Open Bridge tab to connect.", "Offline"))
                        }
                    },
                    onVoiceClick = {
                        if (isListening) {
                            voice?.stopListening()
                            isListening = false
                        } else {
                            micLauncher.launch(Manifest.permission.RECORD_AUDIO)
                        }
                    },
                    onSleep = { bridge?.send(BridgeMessage.sleep()) },
                    onSendTelemetry = {
                        val info = executor.readBattery()
                        val sent = bridge?.send(BridgeMessage.telemetry(deviceId, info)) ?: false
                        messages.add(ChatBubble(false, if (sent) "Sent telemetry: $info" else "Connect first to send telemetry.", "Telemetry"))
                    },
                    onToggleService = {
                        val intent = Intent(this, MiaForegroundService::class.java)
                        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.O) {
                            ContextCompat.startForegroundService(this, intent)
                        } else {
                            startService(intent)
                        }
                        messages.add(ChatBubble(false, "Foreground bridge notification enabled.", "Service"))
                    },
                    onResolveTicket = { id, approved ->
                        bridge?.send(BridgeMessage.confirm(id, approved))
                        pendingTickets.removeAll { it.id == id }
                    },
                    onKillToggle = {
                        if (killActive) {
                            killActive = false
                            executor.localKillSwitchActive = false
                            bridge?.send(BridgeMessage.resume())
                            messages.add(ChatBubble(false, "Mia resumed by owner.", "Safety"))
                        } else {
                            triggerKillSwitch()
                        }
                    },
                    onOpenAccessibility = { startActivity(Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)) },
                    onOpenNotifications = { startActivity(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS)) },
                )
            }
        }
    }

    private fun triggerKillSwitch() {
        killActive = true
        executor.localKillSwitchActive = true
        bridge?.send(BridgeMessage.kill())
        messages.add(ChatBubble(false, "EMERGENCY KILL SWITCH ACTIVE — device actuations frozen locally and on brain.", "Safety"))
    }

    private fun startVoiceInput() {
        voice?.startListening(
            languageTag = selectedLang,
            onResult = { spoken ->
                messages.add(ChatBubble(true, spoken, "Voice ($selectedLang)"))
                bridge?.send(BridgeMessage.chat(spoken))
            },
            onError = { err -> messages.add(ChatBubble(false, err, "Voice")) },
            onListeningChanged = { listening -> isListening = listening },
        )
    }

    private fun handleIncoming(msg: BridgeMessage) {
        msg.payload.optJSONObject("status")?.let { applyStatus(it) }

        when (msg.type) {
            "welcome", "registered", "status" -> {
                val st = msg.payload.optJSONObject("data") ?: msg.payload.optJSONObject("status")
                if (st != null) applyStatus(st)
            }
            "chat_response" -> {
                val data = msg.payload.optJSONObject("data") ?: return
                val reply = data.optString("reply")
                val lang = data.optString("language", "en")
                val thought = data.optJSONObject("thought")
                val meta = "lang=$lang · mode=${thought?.optString("mode")} · mood=${thought?.optJSONObject("mia_affect")?.optString("mood_label")}"
                if (reply.isNotBlank()) {
                    messages.add(ChatBubble(false, reply, meta))
                    if (autoSpeak) voice?.speak(reply, lang)
                }
            }
            "sleep_report" -> {
                val d = msg.payload.optJSONObject("data") ?: return
                messages.add(
                    ChatBubble(
                        false,
                        "Sleep #${d.optInt("cycle_number")}: reviewed ${d.optInt("episodes_reviewed")}, pruned ${d.optInt("episodes_pruned")}, stage → ${d.optString("stage_after")}.",
                        if (d.optBoolean("promoted")) "★ Promoted" else "Sleep",
                    ),
                )
            }
            "confirmation_update" -> {
                val d = msg.payload.optJSONObject("data") ?: return
                messages.add(ChatBubble(false, d.optString("message", "Confirmation updated."), "Safety"))
            }
            "execute_action" -> {
                val reqId = msg.payload.optString("request_id")
                val action = msg.payload.optString("action")
                val params = msg.payload.optJSONObject("params") ?: JSONObject()
                val res = executor.execute(reqId, action, params)
                bridge?.send(res)
                messages.add(ChatBubble(false, "Executed '$action': ${res.payload.optString("message")}", "Device"))
            }
            "safety" -> {
                val d = msg.payload.optJSONObject("data") ?: return
                val killed = d.optBoolean("kill_switch_active", killActive)
                killActive = killed
                executor.localKillSwitchActive = killed
            }
        }
    }

    private fun applyStatus(st: JSONObject) {
        st.optJSONObject("growth")?.let { g ->
            stageLabel = "Stage ${g.optInt("stage")} · ${g.optString("stage_name")}"
            xpValue = g.optInt("experience_points")
            episodesCount = g.optInt("episodes_total")
            factsCount = g.optInt("semantic_facts_active")
            skillsCount = g.optInt("skills_verified")
            sleepCycles = g.optInt("sleep_cycles")
            progressNext = g.optDouble("progress_to_next", 0.0).toFloat()
        }
        st.optJSONObject("mood")?.let { m ->
            moodLabel = m.optString("mood_label", "calm")
            pleasure = m.optDouble("pleasure", 0.25).toFloat()
            arousal = m.optDouble("arousal", 0.0).toFloat()
            dominance = m.optDouble("dominance", 0.25).toFloat()
        }
        st.optJSONObject("safety")?.let { sf ->
            val killed = sf.optBoolean("kill_switch_active", false)
            killActive = killed
            executor.localKillSwitchActive = killed
        }
        pendingTickets.clear()
        val arr = st.optJSONArray("pending_confirmations")
        if (arr != null) {
            for (i in 0 until arr.length()) {
                val obj = arr.optJSONObject(i) ?: continue
                pendingTickets.add(PendingTicket(obj.optString("id"), obj.optString("reason")))
            }
        }
    }

    override fun onDestroy() {
        MiaForegroundService.onEmergencyStop = null
        bridge?.shutdown()
        voice?.shutdown()
        super.onDestroy()
    }
}

@Composable
private fun Modifier.enterSoftly(animate: Boolean, offset: Int = 0): Modifier {
    val progress = remember { Animatable(if (animate) 0f else 1f) }
    LaunchedEffect(Unit) {
        if (animate) progress.animateTo(1f, tween(240, easing = FastOutSlowInEasing))
    }
    return graphicsLayer {
        val remaining = 1f - progress.value
        alpha = progress.value
        translationX = offset.dp.toPx() * remaining
        translationY = if (offset == 0) 8.dp.toPx() * remaining else 0f
    }
}

@Composable
private fun MiaCompanionApp(
    wsUrl: String,
    token: String,
    deviceId: String,
    deviceName: String,
    selectedLang: String,
    autoSpeak: Boolean,
    isListening: Boolean,
    connected: Boolean,
    statusText: String,
    killActive: Boolean,
    stageLabel: String,
    moodLabel: String,
    xpValue: Int,
    episodesCount: Int,
    factsCount: Int,
    skillsCount: Int,
    sleepCycles: Int,
    progressNext: Float,
    pleasure: Float,
    arousal: Float,
    dominance: Float,
    messages: List<ChatBubble>,
    pendingTickets: List<PendingTicket>,
    permissions: com.iganga360.mia.system.PermissionStatus,
    onWsUrlChange: (String) -> Unit,
    onTokenChange: (String) -> Unit,
    onDeviceIdChange: (String) -> Unit,
    onDeviceNameChange: (String) -> Unit,
    onLangSelect: (String) -> Unit,
    onAutoSpeakToggle: (Boolean) -> Unit,
    onConnect: () -> Unit,
    onDisconnect: () -> Unit,
    onSendChat: (String) -> Unit,
    onVoiceClick: () -> Unit,
    onSleep: () -> Unit,
    onSendTelemetry: () -> Unit,
    onToggleService: () -> Unit,
    onResolveTicket: (String, Boolean) -> Unit,
    onKillToggle: () -> Unit,
    onOpenAccessibility: () -> Unit,
    onOpenNotifications: () -> Unit,
) {
    var tabIndex by androidx.compose.runtime.remember { mutableIntStateOf(0) }
    var direction by remember { mutableIntStateOf(16) }
    var prompt by androidx.compose.runtime.remember { mutableStateOf("") }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .background(BgDark)
            .padding(14.dp),
        verticalArrangement = Arrangement.spacedBy(10.dp),
    ) {
        // Header
        Row(
            modifier = Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.SpaceBetween,
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Image(
                painter = painterResource(R.mipmap.ic_launcher),
                contentDescription = null,
                modifier = Modifier.size(44.dp).clip(RoundedCornerShape(22.dp)),
            )
            Column(modifier = Modifier.weight(1f).padding(start = 8.dp)) {
                Text("MIA", color = Color.White, fontSize = 26.sp, fontWeight = FontWeight.Bold, letterSpacing = 4.sp)
                Text("$stageLabel · $xpValue XP", color = CyanAccent, fontSize = 12.sp)
            }
            Column(modifier = Modifier.weight(1f), horizontalAlignment = Alignment.End) {
                Text(if (connected) "● $statusText" else "○ $statusText", color = if (connected) EmeraldAccent else Color(0xFF94A3B8), fontSize = 12.sp)
                Text("Mood: $moodLabel", color = VioletAccent, fontSize = 11.sp)
            }
        }
        val stageProgress = animateFloatAsState(
            targetValue = progressNext.coerceIn(0f, 1f),
            animationSpec = tween(400),
            label = "Stage progress",
        )
        LinearProgressIndicator(
            progress = { stageProgress.value },
            modifier = Modifier.fillMaxWidth().height(6.dp),
            color = CyanAccent,
            trackColor = CardDark,
        )

        TabRow(selectedTabIndex = tabIndex, containerColor = CardDark, contentColor = CyanAccent) {
            listOf("Chat & Voice", "Growth & Safety", "Bridge").forEachIndexed { idx, title ->
                Tab(selected = tabIndex == idx, onClick = {
                    direction = if (idx > tabIndex) 16 else -16
                    tabIndex = idx
                }, text = { Text(title, fontSize = 12.sp) })
            }
        }

        val scrollStates = listOf(rememberScrollState(), rememberScrollState(), rememberScrollState())
        key(tabIndex) {
            Column(modifier = Modifier.weight(1f).enterSoftly(true, direction).verticalScroll(scrollStates[tabIndex]), verticalArrangement = Arrangement.spacedBy(10.dp)) {
                when (tabIndex) {
                    0 -> {
                        Row(modifier = Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                            MiaVoiceController.supportedLanguages.forEach { (code, label) ->
                                FilterChip(selected = selectedLang == code, onClick = { onLangSelect(code) }, label = { Text(label) })
                            }
                        }
                        Row(modifier = Modifier.fillMaxWidth(), horizontalArrangement = Arrangement.SpaceBetween, verticalAlignment = Alignment.CenterVertically) {
                            Text("Auto-Speak Replies (TTS)", color = Color(0xFFCBD5E1), fontSize = 12.sp)
                            Switch(checked = autoSpeak, onCheckedChange = onAutoSpeakToggle)
                        }
                        val initialCount = remember { messages.size }
                        for (index in (messages.size - 16).coerceAtLeast(0) until messages.size) {
                            val bubble = messages[index]
                            key(index) {
                                Card(
                                    colors = CardDefaults.cardColors(containerColor = if (bubble.isUser) Color(0xFF1A2540) else CardDark),
                                    shape = RoundedCornerShape(12.dp),
                                    modifier = Modifier.fillMaxWidth().enterSoftly(index >= initialCount),
                                ) {
                                    Column(modifier = Modifier.padding(10.dp)) {
                                        Text(bubble.text, color = Color.White, fontSize = 13.sp)
                                        if (bubble.meta.isNotBlank()) {
                                            Text(bubble.meta, color = CyanAccent, fontSize = 10.sp)
                                        }
                                    }
                                }
                            }
                        }
                        Row(modifier = Modifier.horizontalScroll(rememberScrollState()), horizontalArrangement = Arrangement.spacedBy(6.dp)) {
                            listOf("Check my battery", "Turn on living room light", "Unlock front door", "What do you remember?", "Status").forEach { q ->
                                OutlinedButton(onClick = { onSendChat(q) }) { Text(q, fontSize = 11.sp, color = CyanAccent) }
                            }
                        }
                        OutlinedTextField(
                            value = prompt,
                            onValueChange = { prompt = it },
                            label = { Text("Message Mia...") },
                            modifier = Modifier.fillMaxWidth(),
                        )
                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp), modifier = Modifier.fillMaxWidth()) {
                            Button(
                                onClick = {
                                    if (prompt.isNotBlank()) {
                                        onSendChat(prompt.trim())
                                        prompt = ""
                                    }
                                },
                                modifier = Modifier.weight(1f),
                                colors = ButtonDefaults.buttonColors(containerColor = CyanAccent, contentColor = BgDark),
                            ) { Text("Send") }
                            Button(
                                onClick = onVoiceClick,
                                colors = ButtonDefaults.buttonColors(containerColor = if (isListening) DangerRed else VioletAccent, contentColor = BgDark),
                            ) { Text(if (isListening) "Stop Mic" else "Speak") }
                        }
                    }

                    1 -> {
                        Card(colors = CardDefaults.cardColors(containerColor = CardDark), shape = RoundedCornerShape(14.dp)) {
                            Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                Text("Developmental Metrics", color = Color.White, fontWeight = FontWeight.SemiBold)
                                Text("Episodes: $episodesCount  ·  Facts: $factsCount  ·  Verified Skills: $skillsCount  ·  Sleeps: $sleepCycles", color = Color(0xFFCBD5E1), fontSize = 12.sp)
                                Text("PAD Affect  →  P=${"%.2f".format(pleasure)}  A=${"%.2f".format(arousal)}  D=${"%.2f".format(dominance)}", color = VioletAccent, fontSize = 12.sp)
                                Button(onClick = onSleep, colors = ButtonDefaults.buttonColors(containerColor = VioletAccent, contentColor = BgDark)) {
                                    Text("Run Sleep Consolidation")
                                }
                            }
                        }

                        Card(colors = CardDefaults.cardColors(containerColor = CardDark), shape = RoundedCornerShape(14.dp)) {
                            Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                Text("Pending Safety Confirmations (${pendingTickets.size})", color = Color.White, fontWeight = FontWeight.SemiBold)
                                if (pendingTickets.isEmpty()) {
                                    Text("All clear — no high-risk actions awaiting approval.", color = EmeraldAccent, fontSize = 12.sp)
                                } else {
                                    pendingTickets.forEach { t ->
                                        Text("${t.id}: ${t.reason}", color = Color(0xFFFCA5A5), fontSize = 12.sp)
                                        Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                            OutlinedButton(onClick = { onResolveTicket(t.id, false) }) { Text("Deny") }
                                            Button(onClick = { onResolveTicket(t.id, true) }, colors = ButtonDefaults.buttonColors(containerColor = DangerRed, contentColor = Color.White)) { Text("Approve") }
                                        }
                                    }
                                }
                            }
                        }

                        Card(colors = CardDefaults.cardColors(containerColor = CardDark), shape = RoundedCornerShape(14.dp)) {
                            Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(6.dp)) {
                                Text("Android Permissions", color = Color.White, fontWeight = FontWeight.SemiBold)
                                Text("Accessibility Control: ${if (permissions.accessibilityEnabled) "ON" else "OFF"}", color = if (permissions.accessibilityEnabled) EmeraldAccent else Color(0xFFFBBF24), fontSize = 12.sp)
                                Text("Notification Context: ${if (permissions.notificationListenerEnabled) "ON" else "OFF"}", color = if (permissions.notificationListenerEnabled) EmeraldAccent else Color(0xFFFBBF24), fontSize = 12.sp)
                                Text("Microphone (Voice STT): ${if (permissions.microphoneGranted) "GRANTED" else "ASK ON USE"}", color = Color(0xFFCBD5E1), fontSize = 12.sp)
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    OutlinedButton(onClick = onOpenAccessibility) { Text("Accessibility", fontSize = 11.sp) }
                                    OutlinedButton(onClick = onOpenNotifications) { Text("Notifications", fontSize = 11.sp) }
                                }
                            }
                        }
                    }

                    2 -> {
                        Card(colors = CardDefaults.cardColors(containerColor = CardDark), shape = RoundedCornerShape(14.dp)) {
                            Column(modifier = Modifier.padding(14.dp), verticalArrangement = Arrangement.spacedBy(8.dp)) {
                                Text("Mia Brain WebSocket Bridge", color = Color.White, fontWeight = FontWeight.SemiBold)
                                OutlinedTextField(value = wsUrl, onValueChange = onWsUrlChange, label = { Text("Server WebSocket URL") }, modifier = Modifier.fillMaxWidth(), singleLine = true)
                                OutlinedTextField(value = token, onValueChange = onTokenChange, label = { Text("Optional Bridge Token") }, modifier = Modifier.fillMaxWidth(), singleLine = true)
                                OutlinedTextField(value = deviceId, onValueChange = onDeviceIdChange, label = { Text("Device ID") }, modifier = Modifier.fillMaxWidth(), singleLine = true)
                                OutlinedTextField(value = deviceName, onValueChange = onDeviceNameChange, label = { Text("Device Name") }, modifier = Modifier.fillMaxWidth(), singleLine = true)
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    Button(onClick = onConnect, colors = ButtonDefaults.buttonColors(containerColor = CyanAccent, contentColor = BgDark)) { Text("Connect") }
                                    OutlinedButton(onClick = onDisconnect) { Text("Disconnect") }
                                }
                                Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                                    OutlinedButton(onClick = onSendTelemetry) { Text("Send Telemetry", fontSize = 11.sp) }
                                    OutlinedButton(onClick = onToggleService) { Text("Keep Alive Notif", fontSize = 11.sp) }
                                }
                            }
                        }
                    }
                }
            }
        }

        Spacer(modifier = Modifier.height(2.dp))
        Button(
            onClick = onKillToggle,
            colors = ButtonDefaults.buttonColors(containerColor = if (killActive) EmeraldAccent else DangerRed, contentColor = if (killActive) BgDark else Color.White),
            modifier = Modifier.fillMaxWidth(),
            shape = RoundedCornerShape(12.dp),
        ) {
            Text(if (killActive) "RESUME MIA OPERATIONS" else "EMERGENCY KILL SWITCH", fontWeight = FontWeight.Bold)
        }
    }
}
