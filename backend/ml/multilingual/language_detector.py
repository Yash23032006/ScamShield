import re
from collections import Counter


DEVANAGARI_PATTERN = re.compile(r"[\u0900-\u097F]")

HINDI_WORDS = {
    "आपका", "आपकी", "आपके", "खाता", "बैंक", "खाते",
    "बंद", "होगा", "होगी", "हैं", "कृपया", "अपना",
    "साझा", "करें", "तुरंत", "भेजें", "खोलें",
    "जीतें", "इनाम", "भुगतान", "राशि"
}

MARATHI_WORDS = {
    "तुमचे", "तुमचा", "तुमची", "तुमच्या", "आहे",
    "आहेत", "होईल", "होणार", "कृपया", "खाते",
    "बँक", "सांगा", "करा", "पाठवा", "मिळवा",
    "पैसे", "रक्कम", "बंद"
}

HINGLISH_WORDS = {
    "aapka", "aapki", "aapke", "khata", "khaata",
    "bank", "band", "hoga", "hogi", "hai", "hain",
    "kripya", "apna", "share", "karo", "kare",
    "bhejo", "turant", "paise", "otp", "khulega"
}


def detect_language(message: str) -> dict:
    """
    Identify likely English, Hindi, Marathi or Hinglish input.

    This is a lightweight heuristic detector, not a
    trained language identification model.
    """

    if not isinstance(message, str) or not message.strip():
        raise ValueError("Please provide a valid message.")

    text = message.strip()

    devanagari_words = DEVANAGARI_PATTERN.findall(text)

    if devanagari_words:
        tokens = set(re.findall(r"[\u0900-\u097F]+", text))

        hindi_matches = len(tokens & HINDI_WORDS)
        marathi_matches = len(tokens & MARATHI_WORDS)

        if hindi_matches > marathi_matches:
            language = "Hindi"
        elif marathi_matches > hindi_matches:
            language = "Marathi"
        else:
            language = "Hindi/Marathi"

        return {
            "language": language,
            "confidence": "heuristic",
            "script": "Devanagari"
        }

    tokens = set(
        re.findall(r"[a-zA-Z]+", text.lower())
    )

    hinglish_matches = len(tokens & HINGLISH_WORDS)

    if hinglish_matches >= 2:
        return {
            "language": "Hinglish",
            "confidence": "heuristic",
            "script": "Latin"
        }

    return {
        "language": "English",
        "confidence": "heuristic",
        "script": "Latin"
    }
