import time

from app.config import Settings
from app.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    sign_webhook,
    verify_password,
    verify_webhook,
)


def test_password_hash_is_salted_and_verifiable() -> None:
    first = hash_password("correct horse battery staple")
    second = hash_password("correct horse battery staple")
    assert first != second
    assert verify_password("correct horse battery staple", first)
    assert not verify_password("wrong password", first)


def test_access_token_round_trip() -> None:
    settings = Settings(jwt_secret="x" * 32)
    assert decode_access_token(create_access_token(42, settings), settings) == 42


def test_webhook_signature_covers_timestamp_and_raw_body() -> None:
    body = b'{"event_id":"evt_1"}'
    timestamp = int(time.time())
    signature = sign_webhook(body, timestamp, "secret-long-enough-for-a-test")
    assert verify_webhook(body, timestamp, signature, "secret-long-enough-for-a-test")
    assert not verify_webhook(body + b" ", timestamp, signature, "secret-long-enough-for-a-test")
