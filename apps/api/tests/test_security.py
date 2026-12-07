from app.security import create_access_token, decode_access_token, hash_password, verify_password


def test_password_hash_verifies_and_does_not_store_plaintext():
    raw = "correct-horse-battery-staple"
    hashed = hash_password(raw)
    assert hashed != raw
    assert verify_password(raw, hashed)
    assert not verify_password("wrong-password", hashed)


def test_access_token_contains_user_and_organization_scope():
    token = create_access_token("user-123", "org-456")
    payload = decode_access_token(token)
    assert payload["sub"] == "user-123"
    assert payload["org"] == "org-456"


def test_model_api_key_is_encrypted_at_rest(monkeypatch):
    from cryptography.fernet import Fernet
    from app import security

    monkeypatch.setattr(security.settings, "model_encryption_key", Fernet.generate_key().decode("ascii"))
    secret = "sk-test-model-secret-123456"
    encrypted = security.encrypt_secret(secret)
    assert secret not in encrypted
    assert security.decrypt_secret(encrypted) == secret
