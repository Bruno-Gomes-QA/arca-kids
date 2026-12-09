"""Hash de senha (bcrypt) e tokens JWT."""

from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

import bcrypt
from jose import JWTError, jwt

from app.core.config import settings

_ALG = "HS256"


def hash_password(plain: str) -> str:
    return bcrypt.hashpw(plain.encode(), bcrypt.gensalt(rounds=12)).decode()


def verify_password(plain: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(plain.encode(), hashed.encode())
    except ValueError:
        return False


def _now() -> datetime:
    return datetime.now(UTC)


def _encode(payload: dict) -> str:
    return jwt.encode(payload, settings.jwt_secret, algorithm=_ALG)


def create_access_token(user_id: int, role: str) -> tuple[str, str, datetime]:
    jti = uuid.uuid4().hex
    exp = _now() + timedelta(minutes=settings.access_token_expire_minutes)
    return _encode({"sub": str(user_id), "role": role, "jti": jti, "type": "access", "exp": exp}), jti, exp


def create_refresh_token(user_id: int) -> tuple[str, str, datetime]:
    jti = uuid.uuid4().hex
    exp = _now() + timedelta(days=settings.refresh_token_expire_days)
    return _encode({"sub": str(user_id), "jti": jti, "type": "refresh", "exp": exp}), jti, exp


def create_reset_token(user_id: int, password_hash: str) -> str:
    """Token de redefinição. Amarrado ao hash atual: some quando a senha muda (uso único)."""
    exp = _now() + timedelta(minutes=settings.reset_token_expire_minutes)
    return _encode({"sub": str(user_id), "type": "reset", "ph": password_hash[-12:], "exp": exp})


def decode_token(token: str, expected_type: str) -> dict | None:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[_ALG])
    except JWTError:
        return None
    if payload.get("type") != expected_type:
        return None
    return payload
