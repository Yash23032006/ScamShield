
from datetime import datetime, timedelta, timezone

import pytest
from jose import jwt, JWTError

from backend.core.security import (
    create_access_token,
    decode_access_token,
    ALGORITHM,
    JWT_ISSUER,
    JWT_AUDIENCE
)
from backend.core.config import settings


def test_valid_token_accepted():
    token = create_access_token(123)

    payload = decode_access_token(token)

    assert payload["sub"] == "123"
    assert payload["iss"] == JWT_ISSUER
    assert payload["aud"] == JWT_AUDIENCE


def test_expired_token_rejected():
    payload = {
        "sub": "123",
        "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
        "iat": datetime.now(timezone.utc) - timedelta(minutes=10),
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM
    )

    with pytest.raises(JWTError):
        decode_access_token(token)


def test_tampered_token_rejected():
    token = create_access_token(123)

    parts = token.split(".")
    parts[1] = ("A" if parts[1][0] != "A" else "B") + parts[1][1:]
    tampered_token = ".".join(parts)

    with pytest.raises(JWTError):
        decode_access_token(tampered_token)


def test_wrong_issuer_rejected():
    payload = {
        "sub": "123",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
        "iat": datetime.now(timezone.utc),
        "iss": "untrusted-api",
        "aud": JWT_AUDIENCE
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM
    )

    with pytest.raises(JWTError):
        decode_access_token(token)


def test_wrong_audience_rejected():
    payload = {
        "sub": "123",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
        "iat": datetime.now(timezone.utc),
        "iss": JWT_ISSUER,
        "aud": "unauthorized-users"
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM
    )

    with pytest.raises(JWTError):
        decode_access_token(token)


def test_missing_required_claim_rejected():
    payload = {
        "sub": "123",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM
    )

    with pytest.raises(JWTError):
        decode_access_token(token)
