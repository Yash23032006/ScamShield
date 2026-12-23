import pytest

from backend.ml.multilingual.language_detector import detect_language


@pytest.mark.parametrize(
    "message, expected_language",
    [
        ("Your bank account has been credited.", "English"),
        ("आपका बैंक खाता बंद हो जाएगा।", "Hindi"),
        ("तुमचे बँक खाते बंद होईल.", "Marathi"),
        ("Aapka bank account band hoga, OTP bhejo.", "Hinglish"),
    ],
)
def test_language_detection(message, expected_language):
    result = detect_language(message)

    assert result["language"] == expected_language
    assert result["confidence"] == "heuristic"


@pytest.mark.parametrize("message", ["", "   ", None, 123])
def test_invalid_input(message):
    with pytest.raises(ValueError):
        detect_language(message)


def test_devanagari_script_detection():
    result = detect_language("आपका खाता सुरक्षित रखें।")

    assert result["script"] == "Devanagari"


def test_latin_script_detection():
    result = detect_language("Your account is safe.")

    assert result["script"] == "Latin"
