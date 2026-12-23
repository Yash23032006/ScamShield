
import hashlib
import secrets

from datetime import datetime, timedelta, timezone

from jose import jwt

from backend.core.config import settings


ALGORITHM = "HS256"
JWT_ISSUER = "ft02-api"
JWT_AUDIENCE = "ft02-users"


# Password hashing
def hash_password(password: str) -> str:

    salt = secrets.token_bytes(16)

    hashed = hashlib.scrypt(
        password.encode("utf-8"),
        salt=salt,
        n=2**14,
        r=8,
        p=1,
        dklen=32
    )

    return f"scrypt${salt.hex()}${hashed.hex()}"


# Password verification
def verify_password(
    plain_password: str,
    stored_hash: str
) -> bool:

    try:

        algorithm, salt_hex, hash_hex = stored_hash.split("$")

        if algorithm != "scrypt":
            return False

        salt = bytes.fromhex(salt_hex)
        expected_hash = bytes.fromhex(hash_hex)

        actual_hash = hashlib.scrypt(
            plain_password.encode("utf-8"),
            salt=salt,
            n=2**14,
            r=8,
            p=1,
            dklen=32
        )

        return (
            len(expected_hash) == 32
            and secrets.compare_digest(actual_hash, expected_hash)
        )

    except (ValueError, TypeError):
        return False


# Generate JWT access token
def create_access_token(user_id: int):

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE
    }

    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM
    )


# Decode and validate JWT access token
def decode_access_token(token: str):

    return jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[ALGORITHM],
        issuer=JWT_ISSUER,
        audience=JWT_AUDIENCE,
        options={
            "require_sub": True,
            "require_exp": True,
            "require_iat": True,
            "require_iss": True,
            "require_aud": True
        }
    )
