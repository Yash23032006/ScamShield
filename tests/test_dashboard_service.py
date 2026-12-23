import pytest

from backend.services.dashboard_service import (
    validate_user_id,
    validate_limit
)


@pytest.mark.parametrize(
    "user_id",
    [0, -1, True, False, "1", None]
)
def test_reject_invalid_user_id(user_id):
    with pytest.raises(ValueError, match="user ID"):
        validate_user_id(user_id)


def test_accept_valid_user_id():
    validate_user_id(1)


@pytest.mark.parametrize(
    "limit",
    [0, -1, 51, True, False, "10", None]
)
def test_reject_invalid_limit(limit):
    with pytest.raises(ValueError, match="Limit"):
        validate_limit(limit)


@pytest.mark.parametrize(
    "limit",
    [1, 10, 50]
)
def test_accept_valid_limit(limit):
    validate_limit(limit)
