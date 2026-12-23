import pytest

from backend.services.scan_history import save_scan


class FakeDB:

    def __init__(self, fail_commit=False):
        self.added = None
        self.committed = False
        self.refreshed = False
        self.rolled_back = False
        self.fail_commit = fail_commit

    def add(self, item):
        self.added = item

    def commit(self):
        if self.fail_commit:
            raise RuntimeError("Database commit failed.")

        self.committed = True

    def refresh(self, item):
        self.refreshed = True

    def rollback(self):
        self.rolled_back = True


def valid_result():
    return {
        "risk_score": 75,
        "risk_level": "High",
        "indicators": [
            {
                "source": "text",
                "description": "Urgent OTP request"
            }
        ],
        "recommendation": "Do not share your OTP."
    }


def test_save_scan_success():
    db = FakeDB()

    scan = save_scan(
        db=db,
        user_id=1,
        input_type="text",
        input_content="Suspicious payment message",
        risk_result=valid_result(),
        scam_type="Text Scam"
    )

    assert scan is db.added
    assert db.committed is True
    assert db.refreshed is True
    assert scan.risk_score == 75
    assert scan.risk_level == "High"


@pytest.mark.parametrize(
    "score",
    [
        True,
        False,
        -1,
        101,
        float("nan"),
        float("inf"),
        float("-inf"),
        "75"
    ]
)
def test_reject_invalid_risk_scores(score):
    db = FakeDB()
    result = valid_result()
    result["risk_score"] = score

    with pytest.raises(ValueError, match="risk score"):
        save_scan(
            db, 1, "text", "Test message", result
        )

    assert db.added is None


@pytest.mark.parametrize(
    "content",
    [
        "",
        "   ",
        None,
        123,
        "A" * 20001
    ]
)
def test_reject_invalid_scan_content(content):
    db = FakeDB()

    with pytest.raises(ValueError):
        save_scan(
            db, 1, "text", content, valid_result()
        )

    assert db.added is None


def test_reject_invalid_input_type():
    with pytest.raises(ValueError, match="input type"):
        save_scan(
            FakeDB(), 1, "unknown", "Test", valid_result()
        )


@pytest.mark.parametrize("user_id", [0, -1, True, "1"])
def test_reject_invalid_user_id(user_id):
    with pytest.raises(ValueError, match="user ID"):
        save_scan(
            FakeDB(), user_id, "text", "Test", valid_result()
        )


def test_allow_none_user_id():
    db = FakeDB()

    scan = save_scan(
        db, None, "text", "Test message", valid_result()
    )

    assert scan.user_id is None
    assert db.committed is True


def test_reject_invalid_risk_level():
    result = valid_result()
    result["risk_level"] = "Critical"

    with pytest.raises(ValueError, match="risk level"):
        save_scan(
            FakeDB(), 1, "text", "Test", result
        )


def test_reject_invalid_indicators():
    result = valid_result()
    result["indicators"] = "not a list"

    with pytest.raises(ValueError, match="indicators"):
        save_scan(
            FakeDB(), 1, "text", "Test", result
        )


def test_reject_too_many_indicators():
    result = valid_result()
    result["indicators"] = ["warning"] * 101

    with pytest.raises(ValueError, match="Too many"):
        save_scan(
            FakeDB(), 1, "text", "Test", result
        )


def test_reject_invalid_recommendation():
    result = valid_result()
    result["recommendation"] = ["not", "a", "string"]

    with pytest.raises(ValueError, match="recommendation"):
        save_scan(
            FakeDB(), 1, "text", "Test", result
        )


def test_database_failure_triggers_rollback():
    db = FakeDB(fail_commit=True)

    with pytest.raises(RuntimeError, match="commit failed"):
        save_scan(
            db, 1, "text", "Test", valid_result()
        )

    assert db.rolled_back is True
    assert db.committed is False
