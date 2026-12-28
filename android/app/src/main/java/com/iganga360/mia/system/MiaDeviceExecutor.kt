package com.iganga360.mia.system

import android.content.Context
import android.content.Intent
import android.media.AudioManager
import android.os.BatteryManager
import com.iganga360.mia.protocol.BridgeMessage
import com.iganga360.mia.service.MiaAccessibilityService
import com.iganga360.mia.service.MiaNotificationListener
import org.json.JSONObject

/**
 * Executes Mia Brain commands safely on this Android device while enforcing the local kill switch.
 */
class MiaDeviceExecutor(private val context: Context) {

    @Volatile
    var localKillSwitchActive: Boolean = false

    fun readBattery(): Map<String, Any> {
        val bm = context.getSystemService(Context.BATTERY_SERVICE) as BatteryManager
        val pct = bm.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY)
        val charging = bm.isCharging
        return mapOf("battery" to pct, "charging" to charging)
    }

    fun execute(requestId: String, action: String, params: JSONObject): BridgeMessage {
        val readOnly = action in setOf("battery", "read_screen", "notifications")
        if (localKillSwitchActive && !readOnly) {
            return BridgeMessage.actionResult(
                requestId,
                ok = false,
                message = "Blocked by local Android Kill Switch.",
            )
        }

        return when (action) {
            "battery" -> {
                val info = readBattery()
                val pct = info["battery"]
                val charging = info["charging"] as Boolean
                BridgeMessage.actionResult(
                    requestId,
                    ok = true,
                    message = "Android battery is $pct% (${if (charging) "charging" else "discharging"}).",
                    data = info,
                )
            }

            "read_screen" -> {
                val acc = MiaAccessibilityService.instance
                    ?: return BridgeMessage.actionResult(requestId, false, "Enable Mia Accessibility Service first.")
                val labels = acc.snapshotVisibleLabels(40)
                BridgeMessage.actionResult(
                    requestId,
                    ok = true,
                    message = "Captured ${labels.size} visible screen label(s).",
                    data = mapOf("labels" to labels),
                )
            }

            "notifications" -> {
                val nl = MiaNotificationListener.instance
                    ?: return BridgeMessage.actionResult(requestId, false, "Enable Mia Notification Access first.")
                val items = nl.recentSummaries(10).map { "${it["package"]}: ${it["title"]}" }
                BridgeMessage.actionResult(
                    requestId,
                    ok = true,
                    message = "${items.size} active notification(s).",
                    data = mapOf("notifications" to items),
                )
            }

            "global_nav" -> {
                val acc = MiaAccessibilityService.instance
                    ?: return BridgeMessage.actionResult(requestId, false, "Enable Mia Accessibility Service first.")
                val nav = params.optString("action", "HOME")
                val ok = acc.globalNav(nav)
                BridgeMessage.actionResult(requestId, ok, if (ok) "Performed $nav." else "Could not perform $nav.")
            }

            "tap" -> {
                val acc = MiaAccessibilityService.instance
                    ?: return BridgeMessage.actionResult(requestId, false, "Enable Mia Accessibility Service first.")
                val x = params.optDouble("x", -1.0).toFloat()
                val y = params.optDouble("y", -1.0).toFloat()
                val ok = acc.tap(x, y)
                BridgeMessage.actionResult(requestId, ok, if (ok) "Tapped ($x, $y)." else "Tap out of bounds or rejected.")
            }

            "swipe" -> {
                val acc = MiaAccessibilityService.instance
                    ?: return BridgeMessage.actionResult(requestId, false, "Enable Mia Accessibility Service first.")
                val ok = acc.swipe(
                    params.optDouble("x1", 500.0).toFloat(),
                    params.optDouble("y1", 1400.0).toFloat(),
                    params.optDouble("x2", 500.0).toFloat(),
                    params.optDouble("y2", 400.0).toFloat(),
                )
                BridgeMessage.actionResult(requestId, ok, if (ok) "Swipe gesture dispatched." else "Swipe failed.")
            }

            "type" -> {
                val acc = MiaAccessibilityService.instance
                    ?: return BridgeMessage.actionResult(requestId, false, "Enable Mia Accessibility Service first.")
                val text = params.optString("text", "")
                val ok = acc.typeIntoFocused(text)
                BridgeMessage.actionResult(requestId, ok, if (ok) "Entered text into focused field." else "No editable field focused.")
            }

            "set_volume" -> {
                val level = params.optInt("level", 50).coerceIn(0, 100)
                val audio = context.getSystemService(Context.AUDIO_SERVICE) as AudioManager
                val max = audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC)
                val target = ((level / 100f) * max).toInt().coerceIn(0, max)
                audio.setStreamVolume(AudioManager.STREAM_MUSIC, target, 0)
                BridgeMessage.actionResult(requestId, true, "Set media volume to $level%.", mapOf("volume" to level))
            }

            "open_app" -> {
                val rawApp = params.optString("app", "")
                val pkg = BridgeMessage.resolveAppAlias(rawApp)
                val launch = context.packageManager.getLaunchIntentForPackage(pkg)
                if (launch == null) {
                    BridgeMessage.actionResult(requestId, false, "App '$rawApp' ($pkg) is not installed.")
                } else {
                    launch.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    context.startActivity(launch)
                    BridgeMessage.actionResult(requestId, true, "Launched '$rawApp'.", mapOf("package" to pkg))
                }
            }

            else -> BridgeMessage.actionResult(requestId, false, "Unsupported Android action '$action'.")
        }
    }
}
