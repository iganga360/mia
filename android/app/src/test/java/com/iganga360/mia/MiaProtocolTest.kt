package com.iganga360.mia

import com.iganga360.mia.appfunctions.MiaAppFunctions
import com.iganga360.mia.appfunctions.RiskLevel
import com.iganga360.mia.protocol.BridgeMessage
import com.iganga360.mia.voice.MiaVoiceController
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test

class MiaProtocolTest {

    @Test
    fun bridgeUrlValidationRejectsInsecureSchemes() {
        assertTrue(BridgeMessage.isAllowedBridgeUrl("ws://192.168.1.5:8765/ws"))
        assertTrue(BridgeMessage.isAllowedBridgeUrl("wss://mia.example.com/ws"))
        assertFalse(BridgeMessage.isAllowedBridgeUrl("http://example.com"))
        assertFalse(BridgeMessage.isAllowedBridgeUrl("ws://"))
        assertFalse(BridgeMessage.isAllowedBridgeUrl("javascript:alert(1)"))
    }

    @Test
    fun appAliasesResolveStandardPackages() {
        assertEquals("com.google.android.youtube", BridgeMessage.resolveAppAlias("YouTube"))
        assertEquals("com.whatsapp", BridgeMessage.resolveAppAlias("whatsapp"))
        assertEquals("com.example.custom", BridgeMessage.resolveAppAlias("com.example.custom"))
    }

    @Test
    fun voiceLocaleMapsIndicAndGlobalLanguages() {
        assertEquals("kn-IN", MiaVoiceController.mapLocale("kn"))
        assertEquals("hi-IN", MiaVoiceController.mapLocale("hi"))
        assertEquals("ta-IN", MiaVoiceController.mapLocale("ta"))
        assertEquals("te-IN", MiaVoiceController.mapLocale("te"))
        assertEquals("es-ES", MiaVoiceController.mapLocale("es"))
        assertEquals("en-US", MiaVoiceController.mapLocale("unknown"))
    }

    @Test
    fun appFunctionsDeclareSafetyTiers() {
        val tap = MiaAppFunctions.registry.first { it.name == "tapCoordinate" }
        val swipe = MiaAppFunctions.registry.first { it.name == "swipeGesture" }
        val battery = MiaAppFunctions.registry.first { it.name == "readBattery" }
        val read = MiaAppFunctions.registry.first { it.name == "readScreenLabels" }
        assertEquals(RiskLevel.SENSITIVE, tap.riskLevel)
        assertEquals(RiskLevel.SENSITIVE, swipe.riskLevel)
        assertEquals(RiskLevel.READ_ONLY, battery.riskLevel)
        assertEquals(RiskLevel.READ_ONLY, read.riskLevel)
    }

    @Test
    fun protocolSerializationRoundTripsRegisterAndActionResult() {
        val reg = BridgeMessage.register("phone-1", "Pixel", mapOf("battery" to 88))
        val regJson = reg.toJsonString()
        assertTrue(regJson.contains("\"type\":\"register\""))
        assertTrue(regJson.contains("\"device_id\":\"phone-1\""))

        val res = BridgeMessage.actionResult("req_1", true, "ok", mapOf("labels" to listOf("Home", "Search")))
        val resJson = res.toJsonString()
        assertTrue(resJson.contains("\"request_id\":\"req_1\""))
        assertTrue(resJson.contains("\"Home\""))
    }
}
