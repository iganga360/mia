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
        AppFunctionDescriptor(
            id = "mia.device.read_screen",
            name = "readScreenLabels",
            description = "Read visible UI text labels from the current foreground window.",
            riskLevel = RiskLevel.READ_ONLY,
        ),
        AppFunctionDescriptor(
            id = "mia.device.global_nav",
            name = "globalNav",
            description = "Perform HOME, BACK, RECENTS, or NOTIFICATIONS navigation.",
            riskLevel = RiskLevel.LOW_IMPACT,
            parameters = listOf("action"),
        ),
        AppFunctionDescriptor(
            id = "mia.device.tap",
            name = "tapCoordinate",
            description = "Dispatch a tap gesture at validated screen coordinates.",
            riskLevel = RiskLevel.SENSITIVE,
            parameters = listOf("x", "y"),
        ),
        AppFunctionDescriptor(
            id = "mia.device.type",
            name = "typeIntoFocused",
            description = "Type text into the currently focused editable field.",
            riskLevel = RiskLevel.SENSITIVE,
            parameters = listOf("text"),
        ),
        AppFunctionDescriptor(
            id = "mia.safety.kill_switch",
            name = "activateKillSwitch",
            description = "Immediately freeze all remote device actuations.",
            riskLevel = RiskLevel.READ_ONLY,
        ),
    )
}
