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
        assertFalse(BridgeMessage.isAllowedBridgeUrl("javascript:alert(1)"))
    }

    @Test
    fun voiceLocaleMapsIndicLanguages() {
        assertEquals("kn-IN", MiaVoiceController.mapLocale("kn"))
        assertEquals("hi-IN", MiaVoiceController.mapLocale("hi"))
        assertEquals("ta-IN", MiaVoiceController.mapLocale("ta"))
        assertEquals("en-US", MiaVoiceController.mapLocale("unknown"))
    }

    @Test
    fun appFunctionsDeclareSafetyTiers() {
        val tap = MiaAppFunctions.registry.first { it.name == "tapCoordinate" }
        val read = MiaAppFunctions.registry.first { it.name == "readScreenLabels" }
        assertEquals(RiskLevel.SENSITIVE, tap.riskLevel)
        assertEquals(RiskLevel.READ_ONLY, read.riskLevel)
    }
}
