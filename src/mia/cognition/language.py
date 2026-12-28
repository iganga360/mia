"""Multilingual language detector (25+ languages, Indic-ready) and structured intent parser."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

# Unicode script block ranges for zero-dependency high-precision script detection.
_SCRIPT_RANGES: list[tuple[str, int, int]] = [
    ("kn", 0x0C80, 0x0CFF),  # Kannada
    ("hi", 0x0900, 0x097F),  # Devanagari (Hindi / Marathi default)
    ("ta", 0x0B80, 0x0BFF),  # Tamil
    ("te", 0x0C00, 0x0C7F),  # Telugu
    ("ml", 0x0D00, 0x0D7F),  # Malayalam
    ("bn", 0x0980, 0x09FF),  # Bengali
    ("gu", 0x0A80, 0x0AFF),  # Gujarati
    ("pa", 0x0A00, 0x0A7F),  # Gurmukhi (Punjabi)
    ("or", 0x0B00, 0x0B7F),  # Odia
    ("ar", 0x0600, 0x06FF),  # Arabic / Urdu
    ("ru", 0x0400, 0x04FF),  # Cyrillic (Russian)
    ("el", 0x0370, 0x03FF),  # Greek
    ("he", 0x0590, 0x05FF),  # Hebrew
    ("th", 0x0E00, 0x0E7F),  # Thai
    ("ko", 0xAC00, 0xD7AF),  # Hangul (Korean)
    ("ja", 0x3040, 0x30FF),  # Hiragana / Katakana (Japanese)
    ("zh", 0x4E00, 0x9FFF),  # CJK Unified Ideographs (Chinese)
]

_LATIN_MARKERS: dict[str, set[str]] = {
    "es": {"hola", "gracias", "buenos", "enciende", "apaga", "abre", "por", "favor", "luz", "mi", "nombre", "como"},
    "fr": {"bonjour", "merci", "salut", "allume", "éteins", "ouvre", "lumière", "mon", "nom", "comment"},
    "de": {"hallo", "danke", "guten", "licht", "öffne", "schalte", "mein", "wie", "bitte"},
    "pt": {"olá", "obrigado", "obrigada", "luz", "abre", "liga", "desliga", "meu", "nome"},
    "it": {"ciao", "grazie", "luce", "apri", "accendi", "spegni", "mio", "nome"},
    "nl": {"bedankt", "licht", "mijn", "naam", "alsjeblieft", "goedenmorgen"},
    "id": {"halo", "terima", "kasih", "lampu", "buka", "nama", "saya"},
    "sw": {"jambo", "asante", "habari", "jina", "langu"},
    "tr": {"merhaba", "teşekkürler", "ışık", "aç", "benim", "adım"},
}

LANGUAGE_NAMES: dict[str, str] = {
    "en": "English",
    "kn": "Kannada",
    "hi": "Hindi",
    "mr": "Marathi",
    "ta": "Tamil",
    "te": "Telugu",
    "ml": "Malayalam",
    "bn": "Bengali",
    "gu": "Gujarati",
    "pa": "Punjabi",
    "or": "Odia",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "pt": "Portuguese",
    "it": "Italian",
    "nl": "Dutch",
    "id": "Indonesian",
    "sw": "Swahili",
    "tr": "Turkish",
    "ar": "Arabic",
    "ru": "Russian",
    "el": "Greek",
    "he": "Hebrew",
    "th": "Thai",
    "ko": "Korean",
    "ja": "Japanese",
    "zh": "Chinese",
}

_GREETINGS = {
    "en": "Hey! What's up?",
    "kn": "ನಮಸ್ಕಾರ! ಹೇಳಿ.",
    "hi": "नमस्ते! बोलो।",
    "ta": "வணக்கம்! சொல்லுங்க.",
    "te": "నమస్కారం! చెప్పండి.",
    "ml": "നമസ്കാരം! പറയൂ.",
    "bn": "নমস্কার! বলো।",
    "es": "¡Hola! ¿Qué tal?",
    "fr": "Salut ! Ça va ?",
    "de": "Hey! Alles gut?",
    "ja": "やあ！どうしたの？",
    "zh": "嗨！怎么啦？",
    "ar": "أهلاً! كيف الحال؟",
}


@dataclass
class ParsedUtterance:
    """Structured perception produced by LanguageEngine.parse()."""

    raw_text: str
    language: str
    language_name: str
    intent: str
    entities: dict[str, Any] = field(default_factory=dict)
    candidate_facts: list[dict[str, Any]] = field(default_factory=list)
    confidence: float = 0.6


class LanguageEngine:
    """Detects 25+ languages, extracts intents, device targets, and personal semantic facts."""

    def detect_language(self, text: str) -> str:
        counts: dict[str, int] = {}
        for ch in text:
            cp = ord(ch)
            for lang, lo, hi in _SCRIPT_RANGES:
                if lo <= cp <= hi:
                    counts[lang] = counts.get(lang, 0) + 1
                    break
        if counts:
            top_lang = max(counts, key=lambda k: counts[k])
            if top_lang == "hi" and any(w in text for w in ("मराठी", "आहे", "मला", "तुम्ही")):
                return "mr"
            return top_lang

        words = set(re.findall(r"\w+", text.lower(), re.UNICODE))
        best_lang = "en"
        best_hits = 0
        for lang, markers in _LATIN_MARKERS.items():
            hits = len(words & markers)
            if hits > best_hits:
                best_hits = hits
                best_lang = lang
        return best_lang if best_hits >= 1 else "en"

    def greeting(self, language: str) -> str:
        return _GREETINGS.get(language, _GREETINGS["en"])

    def parse(self, text: str) -> ParsedUtterance:
        clean = text.strip()
        low = clean.lower()
        lang = self.detect_language(clean)
        lang_name = LANGUAGE_NAMES.get(lang, lang)
        entities: dict[str, Any] = {}
        facts: list[dict[str, Any]] = []

        # --- Semantic fact extraction (natural personal statements) ---
        name_match = re.search(
            r"(?:my name is|i am called|call me)\s+([A-Za-z][A-Za-z'-]*(?:\s+(?!and\b|but\b|from\b|in\b)[A-Za-z'-]+)?)",
            clean,
            re.I,
        )
        if name_match:
            val = name_match.group(1).strip().rstrip(".,;!?")
            facts.append({"subject": "user", "predicate": "name", "object": val, "confidence": 0.92})

        city_match = re.search(
            r"(?:i live in|i am in|i moved to)\s+([A-Za-z][A-Za-z'-]*(?:\s+(?!and\b|but\b|now\b)[A-Za-z'-]+)?)",
            clean,
            re.I,
        )
        if city_match:
            val = city_match.group(1).strip().rstrip(".,;!?")
            facts.append({"subject": "user", "predicate": "home_city", "object": val, "confidence": 0.88})

        lang_pref_match = re.search(
            r"(?:prefer(?:red)? language is|speak to me in|talk to me in)\s+([A-Za-z]{3,20})",
            clean,
            re.I,
        )
        if lang_pref_match:
            val = lang_pref_match.group(1).strip().lower()
            facts.append({"subject": "user", "predicate": "prefers_language", "object": val, "confidence": 0.92})

        bedtime_match = re.search(r"(?:bedtime is|i sleep at)\s+([0-9]{1,2}(?::[0-9]{2})?\s*(?:am|pm)?)", clean, re.I)
        if bedtime_match:
            val = bedtime_match.group(1).strip()
            facts.append({"subject": "user", "predicate": "bedtime", "object": val, "confidence": 0.85})

        like_match = re.search(
            r"(?:i love|i like|my favorite \w+ is)\s+([^.,;!?]{2,35})",
            clean,
            re.I,
        )
        if like_match and not name_match:
            val = re.split(r"\s+(?:and|but)\s+", like_match.group(1).strip(), maxsplit=1, flags=re.I)[0]
            facts.append({"subject": "user", "predicate": "likes", "object": val.strip(), "confidence": 0.78})

        # --- Intent classification ---
        if (
            low in {"sleep", "sleep!"}
            or any(p in low for p in ("go to sleep", "consolidate memory", "run sleep", "sleep now", "rest now"))
        ):
            return ParsedUtterance(clean, lang, lang_name, "sleep_consolidate", entities, facts, 0.92)

        if any(p in low for p in ("status", "how old are you", "your stage", "growth", "how are you growing", "ನಿಮ್ಮ ಸ್ಥಿತಿ")):
            return ParsedUtterance(clean, lang, lang_name, "status", entities, facts, 0.90)

        if any(p in low for p in ("what do you remember", "recall", "tell me about me", "my preferences", "what is my")):
            return ParsedUtterance(clean, lang, lang_name, "recall", entities, facts, 0.88)

        if any(p in low for p in ("list devices", "connected devices", "show devices", "what devices")):
            return ParsedUtterance(clean, lang, lang_name, "list_devices", entities, facts, 0.90)

        if any(p in low for p in ("emergency stop", "kill switch", "freeze all", "stop everything")):
            return ParsedUtterance(clean, lang, lang_name, "kill_switch", entities, facts, 0.95)

        if any(p in low for p in ("battery", "charge level", "ಬ್ಯಾಟರಿ", "बैटरी")):
            entities["device_id"] = "android-sim"
            return ParsedUtterance(clean, lang, lang_name, "device_battery", entities, facts, 0.88)

        if any(k in low for k in ("pay ", "transfer money", "send money", "buy ", "checkout")):
            entities["device_id"] = "android-sim"
            entities["summary"] = clean
            return ParsedUtterance(clean, lang, lang_name, "critical_payment", entities, facts, 0.85)

        if re.search(r"\bunlock\b.*\bdoor\b", low) or "open front door" in low:
            entities["device_id"] = "home-sim"
            entities["entity_id"] = "lock.front_door"
            return ParsedUtterance(clean, lang, lang_name, "iot_unlock_door", entities, facts, 0.90)

        if any(k in low for k in ("delete ", "factory reset", "wipe ")):
            entities["device_id"] = "android-sim"
            entities["summary"] = clean
            return ParsedUtterance(clean, lang, lang_name, "critical_delete", entities, facts, 0.85)

        msg_match = re.search(r"(?:send (?:a )?message|text|whatsapp)\s+(?:to\s+)?([A-Za-z]+)(?:\s*[:,-]?\s*(.+))?", clean, re.I)
        if msg_match:
            entities["device_id"] = "android-sim"
            entities["recipient"] = msg_match.group(1).strip()
            entities["text"] = (msg_match.group(2) or "Hi!").strip()
            return ParsedUtterance(clean, lang, lang_name, "send_message", entities, facts, 0.86)

        open_match = re.search(r"(?:open|launch|start)\s+(?:the\s+)?(?:app\s+)?([A-Za-z0-9_.]+)", clean, re.I)
        if open_match:
            app_name = open_match.group(1).strip().lower()
            entities["device_id"] = "android-sim"
            entities["app"] = app_name
            return ParsedUtterance(clean, lang, lang_name, "open_app", entities, facts, 0.88)

        # Smart home lights / fans / AC (multilingual keywords)
        if any(k in low for k in ("light", "lamp", "bulb", "lights", "luz", "lumière", "licht", "ದೀಪ", "लाइट", "बत्ती")):
            state = "off" if any(w in low for w in ("off", "dim", "apaga", "éteins", "aus", "ಆರಿಸು", "बंद")) else "on"
            room = "bedroom" if "bedroom" in low else "living_room"
            entities.update({"device_id": "home-sim", "entity_id": f"light.{room}", "state": state})
            return ParsedUtterance(clean, lang, lang_name, "iot_light", entities, facts, 0.88)

        vol_match = re.search(r"(?:volume|sound)\s+(?:to\s+)?(\d{1,3})", low)
        if vol_match:
            level = max(0, min(100, int(vol_match.group(1))))
            entities.update({"device_id": "android-sim", "level": level})
            return ParsedUtterance(clean, lang, lang_name, "set_volume", entities, facts, 0.88)

        if any(w in low for w in ("home screen", "go home", "press home")):
            entities.update({"device_id": "android-sim", "key": "HOME"})
            return ParsedUtterance(clean, lang, lang_name, "android_key", entities, facts, 0.85)

        if any(p in low for p in ("who are you", "introduce yourself", "what are you", "what can you do")):
            return ParsedUtterance(clean, lang, lang_name, "who_are_you", entities, facts, 0.90)

        if any(p in low for p in ("how are you", "how r u", "hru", "how's it going", "hows it going", "whats up", "what's up", "wyd", "hege idira", "kaise ho", "kya haal")):
            return ParsedUtterance(clean, lang, lang_name, "how_are_you", entities, facts, 0.90)

        if re.search(r"\b(thanks|thank you|tysm|thx|ty|gracias|merci)\b", low) or any(w in clean for w in ("ಧನ್ಯವಾದ", "धन्यवाद")):
            return ParsedUtterance(clean, lang, lang_name, "thanks", entities, facts, 0.90)

        if re.search(r"\b(bye|cya|see ya|gtg|good night|gn|goodnight|later|take care)\b", low):
            return ParsedUtterance(clean, lang, lang_name, "goodbye", entities, facts, 0.90)

        if re.search(r"\b(lol|lmao|haha|hehe|rofl)\b", low) or any(e in clean for e in ("😂", "🤣")):
            return ParsedUtterance(clean, lang, lang_name, "laugh", entities, facts, 0.88)

        if re.search(r"\b(good job|well done|awesome|amazing|nice one|love it|goat|fire)\b", low) or "🔥" in clean:
            return ParsedUtterance(clean, lang, lang_name, "praise", entities, facts, 0.86)

        if re.search(r"\b(ugh|oof|stressed|frustrated|exhausted|tired|sleepy|sad|bored|annoyed|stuck|rough day|bad day|sucks)\b", low):
            return ParsedUtterance(clean, lang, lang_name, "vent", entities, facts, 0.84)

        if facts:
            return ParsedUtterance(clean, lang, lang_name, "share_fact", entities, facts, 0.88)

        if re.fullmatch(r"(?:ok|okay|kk|k|cool|nice|bet|got it|alright|sure|yup|yep|yeah|haan|accha|sari|👍)[.!]*", low):
            return ParsedUtterance(clean, lang, lang_name, "ack", entities, facts, 0.88)

        if (
            re.search(r"\b(hi|hello|hey|yo|sup|gm|good morning|good afternoon|good evening|hola|bonjour|hallo|namaskara|namaste|vanakkam|namaskaram)\b", low)
            or any(w in clean for w in ("ನಮಸ್ಕಾರ", "नमस्ते", "வணக்கம்", "నమస్కారం", "你好", "こんにちは", "مرحبا"))
        ):
            return ParsedUtterance(clean, lang, lang_name, "greeting", entities, facts, 0.90)

        # Unknown / complex request -> low confidence triggers ZPD scaffolding if actionable.
        if any(w in low for w in ("configure", "deploy", "automate", "workflow", "routine", "macro", "setup", "schedule")):
            return ParsedUtterance(clean, lang, lang_name, "unknown_workflow", entities, facts, 0.30)

        return ParsedUtterance(clean, lang, lang_name, "conversation", entities, facts, 0.60)
