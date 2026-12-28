"""Continuous PAD (Pleasure, Arousal, Dominance) emotion engine with multilingual cue detection."""

from __future__ import annotations

import re

from mia.memory.store import MiaStore
from mia.models import AffectState

# Lexical affect cues: (pleasure, arousal, dominance) deltas.
_AFFECT_LEXICON: dict[str, tuple[float, float, float]] = {
    # Positive / warm
    "happy": (0.7, 0.35, 0.3),
    "great": (0.65, 0.3, 0.3),
    "awesome": (0.8, 0.5, 0.4),
    "amazing": (0.8, 0.55, 0.35),
    "love": (0.85, 0.35, 0.25),
    "thanks": (0.6, 0.1, 0.2),
    "thank": (0.6, 0.1, 0.2),
    "good": (0.45, 0.1, 0.2),
    "perfect": (0.75, 0.3, 0.45),
    "nice": (0.5, 0.1, 0.2),
    "excited": (0.75, 0.8, 0.35),
    "proud": (0.7, 0.35, 0.6),
    # Social / casual chat positive cues
    "lol": (0.6, 0.35, 0.2),
    "lmao": (0.7, 0.5, 0.25),
    "haha": (0.6, 0.3, 0.2),
    "hehe": (0.55, 0.25, 0.2),
    "yay": (0.8, 0.7, 0.35),
    "woohoo": (0.85, 0.75, 0.4),
    "fire": (0.7, 0.55, 0.35),
    "lit": (0.7, 0.55, 0.35),
    "dope": (0.7, 0.4, 0.35),
    "cool": (0.45, 0.1, 0.25),
    "sweet": (0.55, 0.2, 0.2),
    "bet": (0.4, 0.2, 0.35),
    "ty": (0.55, 0.1, 0.2),
    "tysm": (0.7, 0.25, 0.2),
    "thx": (0.55, 0.1, 0.2),
    "luv": (0.8, 0.3, 0.2),
    "goat": (0.75, 0.45, 0.4),
    "peak": (0.7, 0.45, 0.35),
    "valid": (0.5, 0.15, 0.25),
    "vibes": (0.55, 0.2, 0.2),
    # Negative / frustrated / distressed
    "angry": (-0.75, 0.75, 0.35),
    "mad": (-0.65, 0.65, 0.25),
    "frustrated": (-0.65, 0.5, -0.3),
    "annoyed": (-0.5, 0.4, 0.1),
    "broken": (-0.55, 0.3, -0.25),
    "hate": (-0.8, 0.55, 0.1),
    "bad": (-0.45, 0.15, -0.15),
    "sad": (-0.7, -0.35, -0.45),
    "upset": (-0.6, 0.2, -0.3),
    "worried": (-0.5, 0.45, -0.45),
    "scared": (-0.65, 0.6, -0.65),
    "confused": (-0.25, 0.25, -0.45),
    "stuck": (-0.45, 0.3, -0.4),
    # Social / casual chat negative cues
    "oof": (-0.45, 0.25, -0.25),
    "ugh": (-0.55, 0.35, -0.2),
    "bruh": (-0.35, 0.25, -0.1),
    "smh": (-0.4, 0.2, -0.1),
    "yikes": (-0.45, 0.4, -0.2),
    "stressed": (-0.6, 0.55, -0.35),
    "anxious": (-0.55, 0.6, -0.45),
    "lonely": (-0.65, -0.3, -0.4),
    "bored": (-0.25, -0.45, -0.1),
    "sucks": (-0.6, 0.3, -0.2),
    "crashed": (-0.55, 0.45, -0.3),
    "fail": (-0.5, 0.25, -0.3),
    "failed": (-0.5, 0.25, -0.3),
    "meh": (-0.2, -0.25, -0.1),
    # Fatigue / calm
    "tired": (-0.25, -0.7, -0.35),
    "sleepy": (-0.1, -0.75, -0.25),
    "exhausted": (-0.45, -0.75, -0.5),
    "calm": (0.45, -0.45, 0.35),
    "relax": (0.5, -0.4, 0.3),
    # Urgency
    "urgent": (-0.25, 0.85, 0.1),
    "emergency": (-0.55, 0.95, -0.2),
    "asap": (-0.15, 0.75, 0.2),
    "quickly": (0.0, 0.6, 0.2),
    "now": (0.0, 0.35, 0.2),
    # Multilingual cues (Kannada, Hindi, Spanish, French)
    "ಸಂತೋಷ": (0.75, 0.35, 0.3),
    "ಧನ್ಯವಾದ": (0.65, 0.15, 0.25),
    "ಸುಸ್ತು": (-0.25, -0.7, -0.35),
    "ಕೋಪ": (-0.7, 0.7, 0.25),
    "खुश": (0.75, 0.35, 0.3),
    "धन्यवाद": (0.65, 0.15, 0.25),
    "थक": (-0.25, -0.7, -0.35),
    "गुस्सा": (-0.7, 0.7, 0.25),
    "gracias": (0.65, 0.15, 0.25),
    "feliz": (0.75, 0.35, 0.3),
    "triste": (-0.65, -0.35, -0.45),
    "merci": (0.65, 0.15, 0.25),
    "content": (0.6, 0.2, 0.25),
}

_EMOJI_CUES: dict[str, tuple[float, float, float]] = {
    "😊": (0.7, 0.25, 0.25),
    "😄": (0.8, 0.5, 0.3),
    "😂": (0.75, 0.6, 0.3),
    "🤣": (0.8, 0.65, 0.3),
    "😍": (0.85, 0.55, 0.3),
    "🥰": (0.85, 0.35, 0.25),
    "😎": (0.65, 0.3, 0.55),
    "❤️": (0.85, 0.35, 0.25),
    "🔥": (0.8, 0.65, 0.45),
    "💯": (0.75, 0.45, 0.45),
    "🙌": (0.8, 0.6, 0.35),
    "✨": (0.65, 0.35, 0.25),
    "🫡": (0.4, 0.2, 0.45),
    "🤝": (0.6, 0.15, 0.35),
    "👍": (0.55, 0.15, 0.3),
    "🎉": (0.85, 0.75, 0.4),
    "😅": (0.15, 0.25, -0.1),
    "💀": (0.25, 0.45, 0.0),
    "😭": (-0.45, 0.5, -0.35),
    "😢": (-0.7, -0.3, -0.45),
    "😔": (-0.6, -0.35, -0.4),
    "😤": (-0.55, 0.6, 0.2),
    "😩": (-0.55, 0.2, -0.35),
    "😡": (-0.8, 0.85, 0.3),
    "😰": (-0.6, 0.65, -0.55),
    "😴": (0.0, -0.75, -0.2),
    "🙏": (0.55, 0.1, 0.1),
}

_WORD_RE = re.compile(r"[^\s,.!?;:()\[\]{}\"']+", re.UNICODE)


def _clip(v: float) -> float:
    return round(max(-1.0, min(1.0, v)), 3)


def label_mood(p: float, a: float, d: float) -> str:
    """Map continuous PAD coordinates to a human-readable mood label."""
    if p <= -0.35 and a >= 0.3:
        return "concerned"
    if p <= -0.35 and a < 0.0:
        return "empathetic"
    if a <= -0.4:
        return "tired" if p < 0.1 else "calm"
    if p >= 0.45 and a >= 0.45:
        return "excited"
    if p >= 0.35:
        return "happy"
    if a >= 0.35 and d >= 0.2:
        return "focused"
    if a >= 0.15 and d < 0.1:
        return "curious"
    return "calm"


class EmotionEngine:
    """Perceives user affect and maintains Mia's persistent homeostatic PAD mood."""

    HOMEOS_P = 0.25
    HOMEOS_A = 0.0
    HOMEOS_D = 0.25

    def __init__(self, store: MiaStore) -> None:
        self.store = store

    def current_mood(self) -> AffectState:
        raw = self.store.get_state("mia_mood")
        if raw:
            return AffectState.model_validate(raw)
        return AffectState(
            pleasure=self.HOMEOS_P,
            arousal=self.HOMEOS_A,
            dominance=self.HOMEOS_D,
            mood_label="calm",
            confidence=0.8,
        )

    def detect_user_affect(self, text: str) -> AffectState:
        cues: list[str] = []
        p_sum = a_sum = d_sum = 0.0
        hits = 0

        low = text.lower()
        for word in _WORD_RE.findall(low):
            if word in _AFFECT_LEXICON:
                dp, da, dd = _AFFECT_LEXICON[word]
                p_sum += dp
                a_sum += da
                d_sum += dd
                hits += 1
                cues.append(word)
            else:
                # Substring check for Indic stems like "थक" inside "थका".
                for key, (dp, da, dd) in _AFFECT_LEXICON.items():
                    if not key.isascii() and key in word:
                        p_sum += dp
                        a_sum += da
                        d_sum += dd
                        hits += 1
                        cues.append(key)
                        break

        for emoji, (dp, da, dd) in _EMOJI_CUES.items():
            if emoji in text:
                p_sum += dp
                a_sum += da
                d_sum += dd
                hits += 1
                cues.append(emoji)

        exclamations = text.count("!")
        questions = text.count("?")
        if exclamations:
            a_sum += min(0.5, exclamations * 0.2)
            cues.append("exclamation")
        if questions:
            a_sum += min(0.3, questions * 0.1)
            d_sum -= min(0.25, questions * 0.1)

        if hits == 0:
            p, a, d = 0.1, min(0.4, max(0.0, a_sum)), max(-0.3, 0.1 + d_sum)
            conf = 0.45
        else:
            p = p_sum / hits
            a = a_sum / hits
            d = d_sum / hits
            conf = min(0.95, 0.55 + 0.12 * hits)

        p, a, d = _clip(p), _clip(a), _clip(d)
        return AffectState(
            pleasure=p,
            arousal=a,
            dominance=d,
            mood_label=label_mood(p, a, d),
            confidence=round(conf, 3),
            detected_cues=list(dict.fromkeys(cues))[:8],
        )

    def update_mia_mood(self, user_affect: AffectState, outcome: str = "neutral") -> AffectState:
        """Apply homeostatic PAD dynamics with empathy & outcome coupling."""
        prev = self.current_mood()
        outcome_map = {
            "success": (0.25, 0.08, 0.20),
            "failure": (-0.25, 0.15, -0.25),
            "scaffold": (0.05, 0.20, -0.05),
            "pending_confirmation": (0.0, 0.18, 0.12),
            "neutral": (0.0, 0.0, 0.0),
        }
        op, oa, od = outcome_map.get(outcome, (0.0, 0.0, 0.0))
        alpha, beta, gamma = 0.55, 0.30, 0.20
        base_w = 1.0 - alpha - beta

        new_p = _clip(base_w * self.HOMEOS_P + alpha * prev.pleasure + beta * user_affect.pleasure + gamma * op)
        new_a = _clip(base_w * self.HOMEOS_A + alpha * prev.arousal + beta * user_affect.arousal + gamma * oa)
        new_d = _clip(base_w * self.HOMEOS_D + alpha * prev.dominance + beta * user_affect.dominance + gamma * od)

        state = AffectState(
            pleasure=new_p,
            arousal=new_a,
            dominance=new_d,
            mood_label=label_mood(new_p, new_a, new_d),
            confidence=0.85,
            detected_cues=user_affect.detected_cues[:4],
        )
        self.store.set_state("mia_mood", state.model_dump())
        return state

    @staticmethod
    def tone_prefix(user_affect: AffectState, language: str = "en") -> str:
        """Return a subtle empathetic lead-in tailored to detected emotion and language."""
        if user_affect.pleasure <= -0.35:
            prefixes = {
                "kn": "ನನಗೆ ಅರ್ಥವಾಗುತ್ತದೆ — ನಾನು ಸಹಾಯ ಮಾಡುತ್ತೇನೆ. ",
                "hi": "मैं समझती हूँ — मैं अभी मदद करती हूँ। ",
                "ta": "எனக்குப் புரிகிறது — நான் உதவுகிறேன். ",
                "te": "నాకు అర్థమైంది — నేను సహాయం చేస్తాను. ",
                "es": "Te entiendo, estoy aquí para ayudarte. ",
                "fr": "Je comprends, je suis là pour t'aider. ",
            }
            return prefixes.get(language, "Oof, I got you — happy to help. ")
        if user_affect.arousal <= -0.45 and user_affect.pleasure < 0.15:
            return "Sounds exhausting — keeping it quick. " if language == "en" else ""
        return ""
