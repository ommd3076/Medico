"""Unit tests for password hashing and HS256 JWT token handling."""

import time

import pytest

from app.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_and_verify():
    hashed = hash_password("SecurePass!42")
    assert hashed.startswith("pbkdf2_sha256$")
    assert verify_password("SecurePass!42", hashed) is True
    assert verify_password("wrong-password", hashed) is False


def test_password_rejects_short_value():
    with pytest.raises(ValueError):
        hash_password("123")


def test_jwt_roundtrip_and_tamper_rejection():
    secret = "super-secret-test-key"
    token = create_access_token("usr_1", "doctor", "doc@medico.local", secret, ttl_minutes=5)
    payload = decode_access_token(token, secret)
    assert payload["sub"] == "usr_1"
    assert payload["role"] == "doctor"
    assert payload["exp"] > int(time.time())

    tampered = token[:-2] + ("AA" if token[-2:] != "AA" else "BB")
    with pytest.raises(ValueError):
        decode_access_token(tampered, secret)

    with pytest.raises(ValueError):
        decode_access_token(token, "wrong-secret")
