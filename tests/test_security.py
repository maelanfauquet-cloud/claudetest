"""Tests des utilitaires de sécurité : clés d'API + chiffrement credentials."""

from app.security import (
    decrypt_credentials,
    encrypt_credentials,
    generate_api_key,
    hash_api_key,
)


def test_generate_api_key_has_prefix():
    gen = generate_api_key()
    assert gen.plaintext.startswith("sc_")
    assert gen.prefix == gen.plaintext[:10]
    assert gen.hash == hash_api_key(gen.plaintext)


def test_hash_is_deterministic():
    assert hash_api_key("same") == hash_api_key("same")
    assert hash_api_key("a") != hash_api_key("b")


def test_two_generations_differ():
    a = generate_api_key()
    b = generate_api_key()
    assert a.plaintext != b.plaintext
    assert a.hash != b.hash


def test_credential_round_trip():
    payload = {"instance_url": "https://x.salesforce.com", "access_token": "SECRET"}
    blob = encrypt_credentials(payload)
    assert b"SECRET" not in blob
    assert decrypt_credentials(blob) == payload
