import uuid

from fastapi.testclient import TestClient

from main import app

from backend.database.connection import SessionLocal
from backend.models.user import User

from backend.core.security import (
    hash_password,
    create_access_token
)


client = TestClient(app)


def create_inactive_user():

    db = SessionLocal()

    try:
        user = User(
            full_name="Inactive Test User",
            email=f"inactive_{uuid.uuid4().hex}@example.com",
            hashed_password=hash_password("TestPassword@123"),
            is_active=False
        )

        db.add(user)
        db.commit()
        db.refresh(user)

        return user.id, user.email

    finally:
        db.close()


def delete_test_user(user_id):

    db = SessionLocal()

    try:
        user = db.get(User, user_id)

        if user is not None:
            db.delete(user)
            db.commit()

    finally:
        db.close()


def test_inactive_user_cannot_login():

    user_id, email = create_inactive_user()

    try:
        response = client.post(
            "/api/auth/login",
            json={
                "email": email,
                "password": "TestPassword@123"
            }
        )

        assert response.status_code == 401

    finally:
        delete_test_user(user_id)


def test_inactive_user_cannot_access_profile():

    user_id, email = create_inactive_user()

    try:
        token = create_access_token(user_id)

        response = client.get(
            "/api/auth/me",
            headers={
                "Authorization": f"Bearer {token}"
            }
        )

        assert response.status_code == 401

    finally:
        delete_test_user(user_id)


def test_malformed_jwt_subject_rejected():

    from datetime import datetime, timedelta, timezone

    from jose import jwt

    from backend.core.config import settings

    from backend.core.security import (
        ALGORITHM,
        JWT_ISSUER,
        JWT_AUDIENCE
    )

    payload = {
        "sub": "not-a-valid-user-id",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=10),
        "iat": datetime.now(timezone.utc),
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE
    }

    token = jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM
    )

    response = client.get(
        "/api/auth/me",
        headers={
            "Authorization": f"Bearer {token}"
        }
    )

    assert response.status_code == 401


def test_unknown_email_performs_dummy_password_verification(monkeypatch):

    from backend.services import auth_service

    verification_calls = []

    def fake_verify_password(password, stored_hash):
        verification_calls.append((password, stored_hash))
        return False

    class FakeQuery:

        def filter(self, *args):
            return self

        def first(self):
            return None

    class FakeDB:

        def query(self, model):
            return FakeQuery()

    monkeypatch.setattr(
        auth_service,
        "verify_password",
        fake_verify_password
    )

    result = auth_service.authenticate_user(
        FakeDB(),
        "unknown@example.com",
        "TestPassword@123"
    )

    assert result is None
    assert len(verification_calls) == 1
    assert verification_calls[0][0] == "TestPassword@123"
    assert verification_calls[0][1].startswith("scrypt$")
