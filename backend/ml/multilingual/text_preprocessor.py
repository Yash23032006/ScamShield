import unicodedata
import regex


TOKEN_PATTERN = regex.compile(
    r"[\p{L}\p{M}]+|[0-9]+"
)


def normalize_text(message: str) -> str:
    """Normalize multilingual text without removing Unicode marks."""

    if not isinstance(message, str) or not message.strip():
        raise ValueError("Please provide a valid message.")

    normalized = unicodedata.normalize("NFC", message)

    normalized = normalized.casefold()

    return normalized.strip()


def tokenize_multilingual(message: str) -> list[str]:
    """Extract Unicode-aware words and numeric tokens."""

    normalized = normalize_text(message)

    return TOKEN_PATTERN.findall(normalized)
