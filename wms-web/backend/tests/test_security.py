import base64

from app.core.security import _vendor_base64_encode, encrypt_lv_password, verify_lv_password

# Тестовый ключ/IV — НЕ настоящие значения вендора, только для проверки логики.
_DUMMY_KEY = bytes(range(32))
_DUMMY_IV = bytes(range(16))


def test_vendor_base64_matches_standard_for_full_triplets():
    data = bytes(range(9))  # 3 полные тройки, хвоста нет — баг не проявляется
    assert _vendor_base64_encode(data) == base64.b64encode(data).decode()


def test_vendor_base64_bug_one_tail_byte():
    assert _vendor_base64_encode(b"\xff") == "/A=="


def test_vendor_base64_bug_two_tail_bytes():
    assert _vendor_base64_encode(b"\xff\xff") == "/P8="


def test_encrypt_is_deterministic():
    a = encrypt_lv_password("secret123", _DUMMY_KEY, _DUMMY_IV)
    b = encrypt_lv_password("secret123", _DUMMY_KEY, _DUMMY_IV)
    assert a == b


def test_verify_accepts_correct_password():
    stored = encrypt_lv_password("secret123", _DUMMY_KEY, _DUMMY_IV)
    assert verify_lv_password("secret123", stored, _DUMMY_KEY, _DUMMY_IV) is True


def test_verify_rejects_wrong_password():
    stored = encrypt_lv_password("secret123", _DUMMY_KEY, _DUMMY_IV)
    assert verify_lv_password("wrong", stored, _DUMMY_KEY, _DUMMY_IV) is False
