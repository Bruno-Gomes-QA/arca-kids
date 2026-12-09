"""Criptografia em repouso (AES-256-GCM) e índice cego (HMAC-SHA256).

Campos pessoais (nome, telefone, nascimento, observações) são gravados cifrados.
A chave vive só em variável de ambiente — nunca no banco.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import re

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import settings


def _key() -> bytes:
    raw = base64.urlsafe_b64decode(settings.kids_encryption_key + "=" * (-len(settings.kids_encryption_key) % 4))
    if len(raw) != 32:
        raise RuntimeError("KIDS_ENCRYPTION_KEY deve ter exatamente 32 bytes (base64url).")
    return raw


def encrypt(value: str | None) -> str | None:
    if value is None:
        return None
    nonce = os.urandom(12)
    ct = AESGCM(_key()).encrypt(nonce, value.encode("utf-8"), None)
    return base64.urlsafe_b64encode(nonce + ct).decode("ascii")


def decrypt(token: str | None) -> str | None:
    if token is None:
        return None
    raw = base64.urlsafe_b64decode(token.encode("ascii"))
    return AESGCM(_key()).decrypt(raw[:12], raw[12:], None).decode("utf-8")


def blind_index(value: str) -> str:
    """Hash determinístico com chave própria: permite buscar sem decifrar tudo."""
    idx_key = hashlib.sha256(_key() + b"|blind-index").digest()
    return hmac.new(idx_key, value.encode("utf-8"), hashlib.sha256).hexdigest()


def normalize_phone(phone: str) -> str:
    return re.sub(r"\D", "", phone)
