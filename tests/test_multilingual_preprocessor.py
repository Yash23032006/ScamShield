import pytest

from backend.ml.multilingual.text_preprocessor import (
    normalize_text,
    tokenize_multilingual
)


@pytest.mark.parametrize(
    "message, expected",
    [
        ("YOUR Bank Account", "your bank account"),
        ("  HELLO WORLD  ", "hello world"),
        ("आपका बैंक खाता", "आपका बैंक खाता"),
        ("तुमचे बँक खाते", "तुमचे बँक खाते"),
    ],
)
def test_normalization(message, expected):
    assert normalize_text(message) == expected


def test_hindi_tokenization():
    tokens = tokenize_multilingual(
        "आपका बैंक खाता बंद हो जाएगा।"
    )

    assert "आपका" in tokens
    assert "बैंक" in tokens
    assert "खाता" in tokens


def test_marathi_tokenization():
    tokens = tokenize_multilingual(
        "तुमचे बँक खाते बंद होईल."
    )

    assert "तुमचे" in tokens
    assert "बँक" in tokens
    assert "खाते" in tokens


def test_hinglish_tokenization():
    tokens = tokenize_multilingual(
        "Aapka bank account band hoga OTP bhejo."
    )

    assert "aapka" in tokens
    assert "bank" in tokens
    assert "otp" in tokens
    assert "bhejo" in tokens


def test_numeric_tokenization():
    tokens = tokenize_multilingual(
        "Pay Rs 5000 immediately."
    )

    assert "5000" in tokens


@pytest.mark.parametrize("message", ["", "   ", None, 123])
def test_invalid_input(message):
    with pytest.raises(ValueError):
        tokenize_multilingual(message)
