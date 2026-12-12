import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from app.core.auth import encrypt_password, verify_password

# Ключ/IV — тестовые заглушки ТОЛЬКО для проверки структуры кода (НЕ настоящие).
# Настоящий алгоритм проверен отдельно, на реальных значениях тестовой базы (chat 2026-12-11).
KEY = bytes(range(32))
IV = bytes(range(16))


def test_roundtrip_consistency():
    enc1 = encrypt_password("123", KEY, IV)
    enc2 = encrypt_password("123", KEY, IV)
    assert enc1 == enc2  # детерминированность: один и тот же пароль -> одно и то же значение


def test_verify_true_and_false():
    stored = encrypt_password("qwertyuiopasdfg", KEY, IV)
    assert verify_password("qwertyuiopasdfg", stored, KEY, IV) is True
    assert verify_password("wrongpassword", stored, KEY, IV) is False


def test_verify_handles_garbage_without_raising():
    assert verify_password("x", "not-valid-base64!!", KEY, IV) is False


def test_different_passwords_differ():
    a = encrypt_password("123", KEY, IV)
    b = encrypt_password("1234", KEY, IV)
    assert a != b
