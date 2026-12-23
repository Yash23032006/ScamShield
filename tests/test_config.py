
import pytest
from pydantic import ValidationError

from backend.core.config import Settings


def test_valid_configuration():
    config = Settings(
        _env_file=None,
        SECRET_KEY="A" * 32,
        ACCESS_TOKEN_EXPIRE_MINUTES=30
    )

    assert config.ACCESS_TOKEN_EXPIRE_MINUTES == 30


def test_short_secret_key_rejected():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            SECRET_KEY="short"
        )


def test_zero_token_expiry_rejected():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            SECRET_KEY="A" * 32,
            ACCESS_TOKEN_EXPIRE_MINUTES=0
        )


def test_negative_token_expiry_rejected():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            SECRET_KEY="A" * 32,
            ACCESS_TOKEN_EXPIRE_MINUTES=-10
        )


def test_token_expiry_above_limit_rejected():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            SECRET_KEY="A" * 32,
            ACCESS_TOKEN_EXPIRE_MINUTES=1441
        )
