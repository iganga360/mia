from pathlib import Path

from mia.cognition.emotion import EmotionEngine
from mia.cognition.language import LanguageEngine
from mia.memory.store import MiaStore


def test_multilingual_script_and_latin_detection() -> None:
    lang = LanguageEngine()
    assert lang.detect_language("Hello Mia, how are you?") == "en"
    assert lang.detect_language("ನಮಸ್ಕಾರ ಮಿಯಾ") == "kn"
    assert lang.detect_language("नमस्ते मिया") == "hi"
    assert lang.detect_language("வணக்கம் மியா") == "ta"
    assert lang.detect_language("నమస్కారం మియా") == "te"
    assert lang.detect_language("Hola, enciende la luz por favor") == "es"
    assert lang.detect_language("Bonjour merci") == "fr"
    assert lang.detect_language("你好世界") == "zh"
    assert lang.detect_language("こんにちは") == "ja"
    assert lang.detect_language("مرحبا") == "ar"


def test_personal_fact_extraction() -> None:
    lang = LanguageEngine()
    parsed = lang.parse("My name is Ganga and I live in Bengaluru. Speak to me in Kannada.")
    preds = {f["predicate"]: f["object"] for f in parsed.candidate_facts}
    assert preds["name"] == "Ganga"
    assert preds["home_city"] == "Bengaluru"
    assert preds["prefers_language"] == "kannada"

    assert lang.detect_language("Open youtube") == "en"
    bed = lang.parse("I sleep at 11:00 pm")
    assert bed.intent == "share_fact"
    assert bed.candidate_facts[0]["predicate"] == "bedtime"


def test_pad_emotion_dynamics_and_empathy(tmp_path: Path) -> None:
    store = MiaStore(tmp_path / "mia.db")
    try:
        emo = EmotionEngine(store)
        happy = emo.detect_user_affect("I am so happy and excited! Awesome work! 😊")
        assert happy.pleasure > 0.5
        assert happy.arousal > 0.3

        upset = emo.detect_user_affect("I am really frustrated and angry, it is broken!")
        assert upset.pleasure < -0.4
        prefix = emo.tone_prefix(upset, "en")
        assert "help" in prefix.lower()

        updated = emo.update_mia_mood(upset, outcome="failure")
        assert -1.0 <= updated.pleasure <= 1.0
        assert updated.pleasure < emo.HOMEOS_P
    finally:
        store.close()
