from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from backend.models.user import User

from backend.core.security import (
    hash_password,
    verify_password
)


# Used to perform password verification when an email does not exist.
# This reduces timing differences during authentication.
DUMMY_PASSWORD_HASH = hash_password(
    "FT02-DUMMY-PASSWORD-VERIFICATION-ONLY"
)


def register_user(
    db: Session,
    full_name: str,
    email: str,
    password: str
):

    existing_user = db.query(User).filter(
        User.email == email
    ).first()

    if existing_user:
        return None

    new_user = User(
        full_name=full_name,
        email=email,
        hashed_password=hash_password(password)
    )

    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)

        return new_user

    except IntegrityError:
        db.rollback()

        # Check whether another request registered this email.
        existing_user = db.query(User).filter(
            User.email == email
        ).first()

        if existing_user:
            return None

        # Do not hide unrelated database integrity errors.
        raise


def authenticate_user(
    db: Session,
    email: str,
    password: str
):

    user = db.query(User).filter(
        User.email == email
    ).first()

    if user is None:
        # Perform equivalent password-hashing work for unknown emails.
        verify_password(password, DUMMY_PASSWORD_HASH)
        return None

    # Verify even if the account is inactive to reduce timing differences.
    password_valid = verify_password(
        password,
        user.hashed_password
    )

    if not user.is_active or not password_valid:
        return None

    return user