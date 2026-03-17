from app.core.config import settings
from app.core.security import create_access_token, create_refresh_token, verify_token


def test_access_and_refresh_tokens_round_trip(monkeypatch) -> None:
    monkeypatch.setattr(settings, "JWT_SECRET", "test-secret-with-recommended-length-1234567890")
    payload = {"sub": "user-1", "email": "test@example.com"}

    access_token = create_access_token(payload)
    refresh_token = create_refresh_token(payload)

    access_payload = verify_token(access_token, token_type="access")
    refresh_payload = verify_token(refresh_token, token_type="refresh")

    assert access_payload["sub"] == "user-1"
    assert refresh_payload["sub"] == "user-1"
    assert access_payload["type"] == "access"
    assert refresh_payload["type"] == "refresh"
