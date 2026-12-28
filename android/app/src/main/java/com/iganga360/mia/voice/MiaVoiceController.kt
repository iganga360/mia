package com.iganga360.mia.voice

import android.content.Context
import android.speech.tts.TextToSpeech
import java.util.Locale

/**
 * Multilingual TextToSpeech wrapper matching Mia's detected language (English, Kannada, Hindi, Tamil, Telugu, etc.).
 */
class MiaVoiceController(context: Context) : TextToSpeech.OnInitListener {

    private var tts: TextToSpeech? = TextToSpeech(context.applicationContext, this)
    private var ready = false

    override fun onInit(status: Int) {
        ready = (status == TextToSpeech.SUCCESS)
        if (ready) {
            tts?.language = Locale.getDefault()
        }
    }

    fun speak(text: String, languageTag: String = "en") {
        if (!ready || text.isBlank()) return
        val locale = Locale.forLanguageTag(mapLocale(languageTag))
        tts?.language = locale
        tts?.speak(text, TextToSpeech.QUEUE_FLUSH, null, "mia_${System.currentTimeMillis()}")
    }

    fun shutdown() {
        tts?.stop()
        tts?.shutdown()
        tts = null
        ready = false
    }

    companion object {
        fun mapLocale(code: String): String = when (code.lowercase()) {
            "kn" -> "kn-IN"
            "hi" -> "hi-IN"
            "ta" -> "ta-IN"
            "te" -> "te-IN"
            "ml" -> "ml-IN"
            "bn" -> "bn-IN"
            "mr" -> "mr-IN"
            "gu" -> "gu-IN"
            "pa" -> "pa-IN"
            "es" -> "es-ES"
            "fr" -> "fr-FR"
            "de" -> "de-DE"
            "ja" -> "ja-JP"
            "zh" -> "zh-CN"
            else -> "en-US"
        }
    }
}
