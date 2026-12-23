
from unittest.mock import patch

from backend.services.scan_recorder import record_analysis


def test_record_analysis_calls_save_scan():

    fake_db = object()

    fake_result = {
        "risk_score": 80,
        "risk_level": "High",
        "indicators": ["Suspicious payment request"],
        "recommendation": "Do not make the payment."
    }

    fake_scan = object()

    with patch(
        "backend.services.scan_recorder.save_scan",
        return_value=fake_scan
    ) as mock_save:

        result = record_analysis(
            db=fake_db,
            user_id=10,
            input_type="text",
            input_content="Suspicious message",
            result=fake_result,
            scam_type="Text Scam"
        )

    assert result is fake_scan

    mock_save.assert_called_once_with(
        db=fake_db,
        user_id=10,
        input_type="text",
        input_content="Text message scan",
        risk_result=fake_result,
        scam_type="Text Scam"
    )


def test_record_analysis_uses_default_scam_type():

    with patch(
        "backend.services.scan_recorder.save_scan"
    ) as mock_save:

        record_analysis(
            db=object(),
            user_id=5,
            input_type="url",
            input_content="https://example.com",
            result={
                "risk_score": 20,
                "risk_level": "Low"
            }
        )

    assert mock_save.call_args.kwargs["scam_type"] == "Unknown"
