"""Demo logic: replace with real LLM / OCR backends in production."""

import re
from typing import Any

# Simple word replacements for "simplified" English
_SIMPLE_MAP = {
    "photosynthesis": "how plants make food using sunlight",
    "mitochondria": "the part of the cell that makes energy",
    "osmosis": "water moving through a thin wall to balance sides",
    "hypothesis": "a guess you can test with an experiment",
    "ecosystem": "all living things and their environment in one place",
    "numerator": "the top number in a fraction",
    "denominator": "the bottom number in a fraction",
}

_CURRICULUM_KEYWORDS: list[tuple[str, str]] = [
    (r"leaf|plant|chlorophyll|root|stem", "Science — Plant biology & photosynthesis"),
    (r"cell|nucleus|dna|gene|mitochondria", "Science — Cells & genetics"),
    (r"water|ice|steam|boil|freeze|temperature", "Science — States of matter & heat"),
    (r"triangle|angle|circle|radius|perimeter|algebra", "Mathematics — Geometry & algebra"),
    (r"battery|wire|current|circuit|light", "Science — Electricity & circuits"),
    (r"map|continent|ocean|latitude|climate", "Social studies — Geography & climate"),
]


def simplify_text(text: str, lang: str) -> str:
    text = (text or "").strip()
    if not text:
        return ""
    lowered = text.lower()
    out = text
    for hard, easy in _SIMPLE_MAP.items():
        pattern = re.compile(re.escape(hard), re.IGNORECASE)
        out = pattern.sub(easy, out)
    sentences = re.split(r"(?<=[.!?])\s+", out)
    bullets = "\n".join(f"• {s.strip()}" for s in sentences if s.strip())
    summary = bullets or out
    if lang == "kn":
        return (
            "ಸರಳ ವಿವರಣೆ (ಕನ್ನಡ ಸಾರಾಂಶ):\n"
            + summary
            + "\n\nಗಮನಿಸಿ: ಈ ಡೆಮೊ ಸಂಸ್ಕರಣೆಯು ಇಂಗ್ಲಿಷ್ ಮೂಲವನ್ನು ಉಳಿಸಿಕೊಂಡು ಸರಳ ಪದಗಳನ್ನು ಬಳಸುತ್ತದೆ. "
            "ಪೂರ್ಣ ಕನ್ನಡ ಅನುವಾದಕ್ಕಾಗಿ ನಿಮ್ಮ ಶಿಕ್ಷಕರು ಅಥವಾ ಭಾಷಾ ಮಾದರಿಯನ್ನು ಸಂಯೋಜಿಸಿ."
        )
    return "Simple explanation:\n" + summary


def map_concepts_from_text(ocr_or_caption: str) -> list[dict[str, Any]]:
    blob = (ocr_or_caption or "").lower()
    hits: list[dict[str, Any]] = []
    seen: set[str] = set()
    for pattern, topic in _CURRICULUM_KEYWORDS:
        if re.search(pattern, blob, re.IGNORECASE):
            if topic not in seen:
                seen.add(topic)
                hits.append({"topic": topic, "confidence": 0.72})
    if not hits:
        hits.append(
            {
                "topic": "General inquiry — Observation & questioning",
                "confidence": 0.35,
            }
        )
    return hits[:6]


def companion_reply(user_message: str) -> str:
    m = (user_message or "").strip().lower()
    if not m:
        return "I'm here with you. What's on your mind today?"
    if any(
        w in m
        for w in [
            "sad",
            "low",
            "depressed",
            "anxious",
            "worried",
            "scared",
            "nervous",
            "cry",
            "tired",
            "alone",
        ]
    ):
        return (
            "Thank you for telling me — that takes courage. "
            "It's okay to feel low sometimes; feelings come in waves. "
            "Try one small kind step: drink water, step outside for two minutes, "
            "or text someone you trust. You matter, and this moment does not define you. "
            "If you ever feel unsafe or stuck for a long time, please reach out to a trusted adult "
            "or local helpline right away."
        )
    if any(w in m for w in ["fail", "bad at", "can't", "cannot", "stupid", "hopeless"]):
        return (
            "Many students feel this way when things get hard — it usually means you're learning at your edge, "
            "not that you're not capable. Let's shrink the problem: what's one tiny step you could try in the next 10 minutes?"
        )
    if any(w in m for w in ["happy", "excited", "great", "good news"]):
        return (
            "I love hearing that! Celebrate the win, even if it feels small. "
            "What helped you most today? We can build on that."
        )
    return (
        "I'm listening. Learning is a long road, and you're allowed to go at your own pace. "
        "Tell me more — is this about school, friends, or something else?"
    )


def build_story_for_topic(topic: str) -> str:
    t = (topic or "").strip() or "curiosity"
    return (
        f"Once, a curious student named **You** found a map titled “{t}.”\n\n"
        f"Each chapter was a door: behind the first door, patterns appeared — like clues in a game. "
        f"You learned that “{t}” is not one giant fact, but a small set of ideas that connect.\n\n"
        f"When a riddle felt too hard, you slowed down, drew a picture, and told the idea in your own words. "
        f"That’s when the map brightened: understanding isn’t speed — it’s seeing the links.\n\n"
        f"**Moral:** If you can explain “{t}” to a friend in one minute, you've truly learned it."
    )


def tree_stage(progress_points: int) -> dict[str, Any]:
    p = max(0, min(100, int(progress_points)))
    if p < 15:
        stage, label = 0, "Seed"
    elif p < 35:
        stage, label = 1, "Sprout"
    elif p < 55:
        stage, label = 2, "Sapling"
    elif p < 75:
        stage, label = 3, "Young tree"
    elif p < 90:
        stage, label = 4, "Strong tree"
    else:
        stage, label = 5, "Full canopy"
    return {"percent": p, "stage": stage, "label": label, "max_stage": 5}
