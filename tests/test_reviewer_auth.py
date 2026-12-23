from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from backend.core import reviewer_auth


def make_user(email):
    return SimpleNamespace(
        id=1,
        email=email,
        is_active=True,
    )


def test_authorized_reviewer_allowed(monkeypatch):
    monkeypatch.setattr(
        reviewer_auth.settings,
        "REVIEWER_EMAILS",
        "reviewer@example.com,admin@example.com",
    )

    user = make_user("Reviewer@Example.com")

    result = reviewer_auth.require_reviewer(current_user=user)

    assert result is user


def test_unauthorized_user_rejected(monkeypatch):
    monkeypatch.setattr(
        reviewer_auth.settings,
        "REVIEWER_EMAILS",
        "reviewer@example.com",
    )

    user = make_user("ordinary@example.com")

    with pytest.raises(HTTPException) as exc:
        reviewer_auth.require_reviewer(current_user=user)

    assert exc.value.status_code == 403
    assert "not authorized" in exc.value.detail.lower()


def test_empty_allowlist_rejects_everyone(monkeypatch):
    monkeypatch.setattr(
        reviewer_auth.settings,
        "REVIEWER_EMAILS",
        "",
    )

    user = make_user("reviewer@example.com")

    with pytest.raises(HTTPException) as exc:
        reviewer_auth.require_reviewer(current_user=user)

    assert exc.value.status_code == 403
    assert "not configured" in exc.value.detail.lower()


def test_email_whitespace_is_normalized(monkeypatch):
    monkeypatch.setattr(
        reviewer_auth.settings,
        "REVIEWER_EMAILS",
        " reviewer@example.com , admin@example.com ",
    )

    user = make_user(" reviewer@example.com ")

    result = reviewer_auth.require_reviewer(current_user=user)

    assert result is user


def test_empty_entries_are_ignored(monkeypatch):
    monkeypatch.setattr(
        reviewer_auth.settings,
        "REVIEWER_EMAILS",
        ",,reviewer@example.com,,",
    )

    assert reviewer_auth.get_reviewer_emails() == {
        "reviewer@example.com"
    }
