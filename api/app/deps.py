"""Dependências de autenticação/autorização (RBAC por permission code)."""

from __future__ import annotations

from dataclasses import dataclass, field

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.crypto import decrypt
from app.core.db import get_db
from app.core.security import decode_token
from app.models import AccessTokenBlacklist, Permission, RolePermission, UserAccount

_bearer = HTTPBearer(auto_error=False)


@dataclass
class CurrentUser:
    id: int
    email: str
    full_name: str
    role: str
    jti: str
    exp: int
    permissions: set[str] = field(default_factory=set)


async def get_current_user(
    creds: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: AsyncSession = Depends(get_db),
) -> CurrentUser:
    unauthorized = HTTPException(status.HTTP_401_UNAUTHORIZED, "Sessão inválida ou expirada.")
    if creds is None:
        raise unauthorized
    payload = decode_token(creds.credentials, "access")
    if payload is None:
        raise unauthorized
    if await db.scalar(select(AccessTokenBlacklist.id).where(AccessTokenBlacklist.jti == payload["jti"])):
        raise unauthorized
    user = await db.get(UserAccount, int(payload["sub"]))
    if user is None or user.status != "ATIVO":
        raise unauthorized
    perms = set(
        (
            await db.scalars(
                select(Permission.code)
                .join(RolePermission, RolePermission.permission_id == Permission.permission_id)
                .where(RolePermission.role_id == user.role_id)
            )
        ).all()
    )
    return CurrentUser(
        id=user.user_id,
        email=user.email,
        full_name=decrypt(user.full_name_enc) or "",
        role=user.role.code,
        jti=payload["jti"],
        exp=payload["exp"],
        permissions=perms,
    )


def require(*codes: str):
    """Exige TODAS as permissões. Servidor é a autoridade; o FE só esconde UI."""

    async def dep(user: CurrentUser = Depends(get_current_user)) -> CurrentUser:
        missing = [c for c in codes if c not in user.permissions]
        if missing:
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Você não tem permissão para esta ação.")
        return user

    return dep
