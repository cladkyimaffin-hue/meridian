"""Проверка пароля LV_Users: воспроизведение алгоритма вендора.

Схема (docs/modules/00-auth.md): AES-256-CBC (PKCS7) + нестандартный Base64
с багом вендора. Источник алгоритма: приватный репозиторий lvision-decompiled,
Mantis.LVision.DBAccess.Users.dll/CCrypto.cs.

Ключ и IV сюда НЕ зашиты: читаются из переменных окружения через
app.core.config.load_password_crypto_settings(), значения лежат вне репозитория.
"""
from __future__ import annotations

import hmac

from cryptography.hazmat.primitives import padding as sym_padding
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

_VENDOR_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/="


def _aes_cbc_encrypt(plaintext: bytes, key: bytes, iv: bytes) -> bytes:
    """AES-256-CBC с дополнением PKCS7 — то же, что SymmetricAlgorithm.Create()
    по умолчанию в .NET при 32-байтном ключе (CCrypto.EncryptString)."""
    padder = sym_padding.PKCS7(algorithms.AES.block_size).padder()
    padded = padder.update(plaintext) + padder.finalize()
    encryptor = Cipher(algorithms.AES(key), modes.CBC(iv)).encryptor()
    return encryptor.update(padded) + encryptor.finalize()


def _vendor_base64_encode(data: bytes) -> str:
    """Base64 с тем же багом, что в CCrypto.ConvertToBase64String.

    Полные тройки байт кодируются как обычный Base64 (вендор делает
    это правильно). В хвосте из 1-2 байт вендор по ошибке применил ShiftRight
    вместо ShiftLeft к младшим битам первого байта хвоста — они всегда
    обнуляются. Поэтому второй символ последней группы отличается от
    стандартного Base64, когда длина данных не кратна 3. Для шифротекста
    AES (кратен 16 байтам) это бывает не всегда: 16 ≡ 1 (mod 3), поэтому длина
    кратна 3, только если число AES-блоков кратно 3 — отсюда «иногда
    отличается», упомянутое в docs/modules/00-auth.md.
    """
    out: list[str] = []
    n = len(data)
    i = 0
    while i + 2 < n:
        b0, b1, b2 = data[i], data[i + 1], data[i + 2]
        out.append(_VENDOR_ALPHABET[(b0 & 0xFC) >> 2])
        out.append(_VENDOR_ALPHABET[((b0 & 0x03) << 4) | ((b1 & 0xF0) >> 4)])
        out.append(_VENDOR_ALPHABET[((b1 & 0x0F) << 2) | ((b2 & 0xC0) >> 6)])
        out.append(_VENDOR_ALPHABET[b2 & 0x3F])
        i += 3
    if i < n:
        tail = n - i
        b0 = data[i]
        if tail == 2:
            b1 = data[i + 1]
            c2 = (b1 & 0x0F) << 2
        else:
            b1 = 0
            c2 = 64  # '='
        c0 = (b0 & 0xFC) >> 2
        # Баг вендора: должно быть (b0 & 0x03) << 4, но в CCrypto.cs стоит
        # ShiftRight вместо ShiftLeft — вклад младших бит первого байта
        # хвоста всегда обнуляется (значение < 4, сдвинутое вправо на 4 — 0).
        c1 = ((b0 & 0x03) >> 4) | ((b1 & 0xF0) >> 4)
        out.append(_VENDOR_ALPHABET[c0])
        out.append(_VENDOR_ALPHABET[c1])
        out.append(_VENDOR_ALPHABET[c2])
        out.append(_VENDOR_ALPHABET[64])
    return "".join(out)


def encrypt_lv_password(password: str, key: bytes, iv: bytes) -> str:
    """Тот же результат, что CCrypto.EncryptString(password, utf8=True).

    Примечание: вендор пишет в CryptoStream количество БАЙТ, равное
    числу СИМВОЛОВ исходной строки (баг при не-ASCII паролях, см.
    docs/modules/00-auth.md, раздел «Открытые вопросы»). Для обычных
    ASCII-паролей (цифры/латиница) это не имеет значения — длина в байтах
    и в символах совпадает."""
    ciphertext = _aes_cbc_encrypt(password.encode("utf-8"), key, iv)
    return _vendor_base64_encode(ciphertext)


def verify_lv_password(password: str, stored_hash: str, key: bytes, iv: bytes) -> bool:
    """Сравнение с LV_Users.usr_Password. Сравнение за постоянное время."""
    computed = encrypt_lv_password(password, key, iv)
    return hmac.compare_digest(computed, stored_hash)
