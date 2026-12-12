"""Проверка пароля LV_Users: AES-256-CBC (PKCS7) + собственный Base64 вендора с багом.

Алгоритм подтверждён экспериментально (chat 2026-12-11) на двух реальных парах
пароль→LV_Users.usr_Password на тестовой базе. Источник алгоритма: приватный репозиторий
LVision-decompiled, Mantis.LVision.DBAccess.Users.dll/.../CCrypto.cs. Сами значения ключа/IV здесь
не приводятся: они читаются из переменных окружения (core/config.py), настоящие значения —
вне репозитория.

Вендорская хранимая процедура проверки входа (dt_validateloginparams /
 dt_validateloginparams_u) не используется: она зависит от sp_OACreate/sp_OAMethod (OLE
Automation), отключённого на сервере по соображениям безопасности; включать его ради
этого не стоит (см. docs/modules/00-auth.md, раздел 3).
"""
from __future__ import annotations

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding

_B64 = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/="


def _shift_left(i: int, places: int) -> int:
    return (i * (2 ** places)) & 0xFF


def _shift_right(i: int, places: int) -> int:
    return (i // (2 ** places)) & 0xFF


def _vendor_b64encode(data: bytes) -> str:
    """Точное воспроизведение CCrypto.ConvertToBase64String, включая баг со сдвигом."""
    out = []
    i, n = 0, len(data)
    while i + 2 < n:
        b0, b1, b2 = data[i], data[i + 1], data[i + 2]
        c0 = _shift_right(b0 & 0xFC, 2)
        c1 = _shift_left(b0 & 3, 4) | _shift_right(b1 & 0xF0, 4)
        c2 = _shift_left(b1 & 0xF, 2) | _shift_right(b2 & 0xC0, 6)
        c3 = b2 & 0x3F
        out += [_B64[c0], _B64[c1], _B64[c2], _B64[c3]]
        i += 3
    if i < n:
        rem = n - i
        b0 = data[i]
        if rem == 2:
            b1 = data[i + 1]
            c2 = _shift_left(b1 & 0xF, 2)
        else:
            b1 = 0
            c2 = 64
        c0 = _shift_right(b0 & 0xFC, 2)
        # баг вендора сохранён намеренно: должно быть shift_left, но в исходнике shift_right
        c1 = _shift_right(b0 & 3, 4) | _shift_right(b1 & 0xF0, 4)
        c3 = 64
        out += [_B64[c0], _B64[c1], _B64[c2], _B64[c3]]
    return "".join(out)


def encrypt_password(plain_password: str, key: bytes, iv: bytes) -> str:
    """Воспроизводит CCrypto.EncryptString(plain_password, utf8=true)."""
    if len(key) != 32:
        raise ValueError("key должен быть 32 байта (AES-256)")
    if len(iv) != 16:
        raise ValueError("iv должен быть 16 байт")
    padder = padding.PKCS7(128).padder()
    padded = padder.update(plain_password.encode("utf-8")) + padder.finalize()
    cipher = Cipher(algorithms.AES(key), modes.CBC(iv))
    enc = cipher.encryptor()
    ct = enc.update(padded) + enc.finalize()
    return _vendor_b64encode(ct)


def verify_password(plain_password: str, stored_value: str, key: bytes, iv: bytes) -> bool:
    """Сравнивает введённый пароль с usr_Password. Без побочных эффектов, без логов пароля."""
    try:
        return encrypt_password(plain_password, key, iv) == stored_value
    except Exception:
        return False
