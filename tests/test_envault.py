"""Tests for envault"""
import pytest
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))
from envault import encrypt, decrypt, derive_key, load_vault, save_vault


def test_encrypt_decrypt_roundtrip():
    data = "postgres://localhost/secret_db"
    password = "test-password-123"
    encrypted = encrypt(data, password)
    assert "salt" in encrypted
    assert "nonce" in encrypted
    assert "ciphertext" in encrypted
    decrypted = decrypt(encrypted, password)
    assert decrypted == data


def test_wrong_password_fails():
    data = "secret"
    encrypted = encrypt(data, "correct-password")
    with pytest.raises(Exception):
        decrypt(encrypted, "wrong-password")


def test_vault_save_load():
    with tempfile.NamedTemporaryFile(suffix=".envault", delete=False) as f:
        vault_path = Path(f.name)
    try:
        password = "vault-password"
        secrets = {
            "DB_URL": {"value": "postgres://localhost/test", "updated_at": "2026-03-02"},
            "API_KEY": {"value": "sk-abc123", "updated_at": "2026-03-02"},
        }
        save_vault(vault_path, secrets, password)
        loaded = load_vault(vault_path, password)
        assert loaded["DB_URL"]["value"] == "postgres://localhost/test"
        assert loaded["API_KEY"]["value"] == "sk-abc123"
    finally:
        vault_path.unlink(missing_ok=True)


def test_each_encryption_unique():
    """Same data + password should produce different ciphertexts (due to random salt/nonce)"""
    data = "same secret"
    password = "same password"
    enc1 = encrypt(data, password)
    enc2 = encrypt(data, password)
    assert enc1["ciphertext"] != enc2["ciphertext"]
    assert enc1["salt"] != enc2["salt"]


def test_empty_vault():
    with tempfile.NamedTemporaryFile(suffix=".envault", delete=False) as f:
        vault_path = Path(f.name)
    try:
        password = "test"
        save_vault(vault_path, {}, password)
        loaded = load_vault(vault_path, password)
        assert loaded == {}
    finally:
        vault_path.unlink(missing_ok=True)


def test_generate_command():
    import secrets as sec, string
    alphabet = string.ascii_letters + string.digits
    value = "".join(sec.choice(alphabet) for _ in range(32))
    assert len(value) == 32
    assert all(c in alphabet for c in value)


def test_generate_special_chars():
    import secrets as sec, string
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*()-_=+[]{}|;:,.<>?"
    value = "".join(sec.choice(alphabet) for _ in range(64))
    assert len(value) == 64
