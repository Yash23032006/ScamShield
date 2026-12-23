import joblib
from pathlib import Path
from backend.ml.scam_classifier import classify_scam_type

# Project paths
BASE_DIR = Path(__file__).resolve().parents[2]

MODEL_PATH = (
    BASE_DIR
    / "backend/ml/saved_models/scam_detection_model_no_stopwords.joblib"
)

SCAM_THRESHOLD = 0.70
# Verify model availability
if not MODEL_PATH.exists():
    raise FileNotFoundError(
        f"Selected model not found: {MODEL_PATH}. "
        "Check that the no-stopwords model has been trained."
    )
# Load model once when application starts
model = joblib.load(MODEL_PATH)
# Validate model
EXPECTED_CLASSES = {"scam", "legitimate"}

if set(model.classes_) != EXPECTED_CLASSES:
    raise ValueError(
        "Invalid model classes. Expected: "
        f"{EXPECTED_CLASSES}, got: {set(model.classes_)}"
    )

if not hasattr(model, "predict_proba"):
    raise ValueError("Selected model must support predict_proba().")
SCAM_CLASS_INDEX = list(model.classes_).index("scam")

def predict_message(message: str) -> dict:
    """
    Detect scam versus legitimate and classify the
    likely scam category when a message is flagged.
    """

    if not isinstance(message, str) or not message.strip():
        raise ValueError("Please provide a valid message.")

    cleaned_message = message.strip()

    probabilities = model.predict_proba([cleaned_message])[0]

    scam_probability = float(
        probabilities[SCAM_CLASS_INDEX]
    )

    confidence = round(
    (
        scam_probability
        if scam_probability >= SCAM_THRESHOLD
        else 1 - scam_probability
    ) * 100,
    2
)

    if scam_probability >= SCAM_THRESHOLD:

        category_result = classify_scam_type(cleaned_message)

        scam_type = category_result["scam_type"]

        return {
            "prediction": "scam",
            "scam_type": scam_type,
            "risk_level": "High",
            "confidence": confidence,
            "scam_probability": round(scam_probability, 4),
            "matched_indicators": category_result[
                "matched_indicators"
            ],
            "message": (
                f"This message has suspicious characteristics. "
                f"Likely category: {scam_type}. "
                "Do not follow suspicious instructions."
            )
        }

    return {
        "prediction": "legitimate",
        "scam_type": None,
        "risk_level": "Not flagged",
        "confidence": confidence,
        "scam_probability": round(scam_probability, 4),
        "matched_indicators": [],
        "message": (
            "The model did not identify this message as a scam. "
            "This does not guarantee that the message is safe."
        )
    }

if __name__ == "__main__":
    print("Active model:", MODEL_PATH.name)
    print("Scam threshold:", SCAM_THRESHOLD)
    test_messages = [
        "Your bank account will be blocked. Share your OTP immediately.",
        "Update your KYC immediately to prevent account suspension.",
        "Pay a processing fee to claim your lottery prize.",
        "Install AnyDesk and share your screen to receive assistance.",
        "Guaranteed daily returns on your investment.",
        "Your monthly electricity bill payment was successful.",
        "Hey, are we meeting for lunch tomorrow?"
    ]

    for message in test_messages:
        print("\nInput:", message)
        print("Prediction:", predict_message(message))