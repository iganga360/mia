package com.iganga360.mia.appfunctions

/**
 * Typed capability contract aligned with Android AppFunctions (on-device MCP).
 * Cooperating apps declare structured, risk-tagged tools here so Mia can invoke
 * actions directly without brittle screen scraping.
 */
enum class RiskLevel {
    READ_ONLY,
    LOW_IMPACT,
    SENSITIVE,
    CRITICAL,
}

data class AppFunctionDescriptor(
    val id: String,
    val name: String,
    val description: String,
    val riskLevel: RiskLevel,
    val parameters: List<String> = emptyList(),
)

object MiaAppFunctions {
    val registry: List<AppFunctionDescriptor> = listOf(
        AppFunctionDescriptor("mia.device.battery", "readBattery", "Read Android battery level and charging state.", RiskLevel.READ_ONLY),
        AppFunctionDescriptor("mia.device.read_screen", "readScreenLabels", "Read visible UI text labels from the foreground window.", RiskLevel.READ_ONLY),
        AppFunctionDescriptor("mia.device.notifications", "readNotifications", "Summarize active notifications (opt-in).", RiskLevel.READ_ONLY),
        AppFunctionDescriptor("mia.device.global_nav", "globalNav", "Perform HOME, BACK, RECENTS, or NOTIFICATIONS navigation.", RiskLevel.LOW_IMPACT, listOf("action")),
        AppFunctionDescriptor("mia.device.open_app", "openApp", "Launch installed app by package or alias.", RiskLevel.LOW_IMPACT, listOf("app")),
        AppFunctionDescriptor("mia.device.set_volume", "setVolume", "Set media stream volume (0-100).", RiskLevel.LOW_IMPACT, listOf("level")),
        AppFunctionDescriptor("mia.device.tap", "tapCoordinate", "Dispatch a tap gesture at validated screen coordinates.", RiskLevel.SENSITIVE, listOf("x", "y")),
        AppFunctionDescriptor("mia.device.swipe", "swipeGesture", "Dispatch a swipe gesture between coordinates.", RiskLevel.SENSITIVE, listOf("x1", "y1", "x2", "y2")),
        AppFunctionDescriptor("mia.device.type", "typeIntoFocused", "Type text into the currently focused editable field.", RiskLevel.SENSITIVE, listOf("text")),
        AppFunctionDescriptor("mia.safety.kill_switch", "activateKillSwitch", "Immediately freeze all remote device actuations.", RiskLevel.READ_ONLY),
    )
}
