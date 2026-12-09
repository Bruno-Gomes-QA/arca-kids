from __future__ import annotations

import logging
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.audit import audit
from app.core.config import settings
from app.core.crypto import blind_index, encrypt, normalize_phone
from app.core.db import get_db
from app.core.rate_limit import limiter
from app.core.security import (
    create_access_token,
    create_refresh_token,
    create_reset_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.deps import CurrentUser, get_current_user
from app.legal import TERMS_TEXT
from app.models import AccessTokenBlacklist, ConsentLog, RefreshToken, Role, UserAccount
from app.schemas import (
    ChangePasswordIn,
    ForgotIn,
    LoginIn,
    MeOut,
    RegisterIn,
    ResetIn,
    TokenOut,
)

router = APIRouter(prefix="/auth", tags=["auth"])
log = logging.getLogger("arca.auth")
COOKIE = "arca_refresh"


def _set_cookie(resp: Response, token: str) -> None:
    resp.set_cookie(
        COOKIE, token, httponly=True, secure=settings.cookie_secure, samesite="lax",
        max_age=settings.refresh_token_expire_days * 86400, path="/api/auth",
    )


async def _issue(db: AsyncSession, user: UserAccount, resp: Response) -> TokenOut:
    access, _, _ = create_access_token(user.user_id, user.role.code)
    refresh, jti, exp = create_refresh_token(user.user_id)
    db.add(RefreshToken(user_id=user.user_id, jti=jti, expires_at=exp))
    _set_cookie(resp, refresh)
    return TokenOut(access_token=access)


@router.get("/terms")
async def terms() -> dict:
    return {"version": settings.terms_version, "text": TERMS_TEXT}


@router.post("/register", response_model=TokenOut, status_code=status.HTTP_201_CREATED)
@limiter.limit("10/hour")
async def register(request: Request, body: RegisterIn, response: Response, db: AsyncSession = Depends(get_db)):
    role = await db.scalar(select(Role).where(Role.code == "RESPONSAVEL"))
    phone = normalize_phone(body.phone)
    user = UserAccount(
        email=body.email.lower(), full_name_enc=encrypt(body.full_name), phone_enc=encrypt(phone),
        phone_hash=blind_index(phone), password_hash=hash_password(body.password), role_id=role.role_id,
    )
    db.add(user)
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Já existe uma conta com este e-mail.") from None
    await db.refresh(user, ["role"])
    db.add(ConsentLog(user_id=user.user_id, terms_version=settings.terms_version))
    audit(db, user.user_id, "REGISTER", "user", user.user_id)
    out = await _issue(db, user, response)
    await db.commit()
    return out


@router.post("/login", response_model=TokenOut)
@limiter.limit("10/minute")
async def login(request: Request, body: LoginIn, response: Response, db: AsyncSession = Depends(get_db)):
    user = await db.scalar(select(UserAccount).where(UserAccount.email == body.email.lower()))
    # Mesma resposta para e-mail inexistente e senha errada (não revela quais contas existem).
    if user is None or user.status != "ATIVO" or not verify_password(body.password, user.password_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "E-mail ou senha incorretos.")
    user.last_login_at = datetime.now(UTC)
    out = await _issue(db, user, response)
    audit(db, user.user_id, "LOGIN", "user", user.user_id)
    await db.commit()
    return out


@router.post("/refresh", response_model=TokenOut)
async def refresh(request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    token = request.cookies.get(COOKIE)
    payload = decode_token(token, "refresh") if token else None
    err = HTTPException(status.HTTP_401_UNAUTHORIZED, "Sessão expirada. Entre novamente.")
    if payload is None:
        raise err
    row = await db.scalar(select(RefreshToken).where(RefreshToken.jti == payload["jti"]))
    if row is None or row.revoked_at is not None:
        raise err
    user = await db.get(UserAccount, int(payload["sub"]))
    if user is None or user.status != "ATIVO":
        raise err
    row.revoked_at = datetime.now(UTC)  # rotação: refresh usado é invalidado
    out = await _issue(db, user, response)
    await db.commit()
    return out


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(request: Request, response: Response, db: AsyncSession = Depends(get_db),
                 user: CurrentUser = Depends(get_current_user)):
    db.add(AccessTokenBlacklist(jti=user.jti, expires_at=datetime.fromtimestamp(user.exp, UTC)))
    token = request.cookies.get(COOKIE)
    payload = decode_token(token, "refresh") if token else None
    if payload:
        row = await db.scalar(select(RefreshToken).where(RefreshToken.jti == payload["jti"]))
        if row and row.revoked_at is None:
            row.revoked_at = datetime.now(UTC)
    await db.commit()
    response.delete_cookie(COOKIE, path="/api/auth")


@router.get("/me", response_model=MeOut)
async def me(user: CurrentUser = Depends(get_current_user)):
    return MeOut(id=user.id, email=user.email, full_name=user.full_name, role=user.role,
                 permissions=sorted(user.permissions))


@router.post("/forgot-password", status_code=status.HTTP_202_ACCEPTED)
@limiter.limit("5/hour")
async def forgot(request: Request, body: ForgotIn, db: AsyncSession = Depends(get_db)):
    user = await db.scalar(select(UserAccount).where(UserAccount.email == body.email.lower()))
    if user and user.status == "ATIVO":
        link = f"{settings.frontend_url}/redefinir-senha?token={create_reset_token(user.user_id, user.password_hash)}"
        # Dev: sem SMTP, o link vai para o log. Em produção, plugar envio de e-mail aqui.
        log.warning("LINK DE REDEFINIÇÃO (dev) para %s: %s", user.email, link)
    return {"detail": "Se o e-mail existir, enviaremos as instruções."}


@router.post("/reset-password", status_code=status.HTTP_204_NO_CONTENT)
async def reset(body: ResetIn, db: AsyncSession = Depends(get_db)):
    payload = decode_token(body.token, "reset")
    err = HTTPException(status.HTTP_400_BAD_REQUEST, "Link inválido ou expirado.")
    if payload is None:
        raise err
    user = await db.get(UserAccount, int(payload["sub"]))
    if user is None or user.password_hash[-12:] != payload["ph"]:
        raise err
    user.password_hash = hash_password(body.new_password)
    audit(db, user.user_id, "PASSWORD_RESET", "user", user.user_id)
    await db.commit()


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(body: ChangePasswordIn, db: AsyncSession = Depends(get_db),
                          cu: CurrentUser = Depends(get_current_user)):
    user = await db.get(UserAccount, cu.id)
    if not verify_password(body.current_password, user.password_hash):
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Senha atual incorreta.")
    user.password_hash = hash_password(body.new_password)
    audit(db, user.user_id, "PASSWORD_CHANGE", "user", user.user_id)
    await db.commit()
