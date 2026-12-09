"""Equipe (usuários internos), papéis, auditoria e árvore de navegação."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.audit import audit
from app.core.crypto import decrypt, encrypt
from app.core.db import get_db
from app.core.security import hash_password
from app.deps import CurrentUser, get_current_user, require
from app.models import AuditLog, NavItem, Role, UserAccount
from app.schemas import AuditOut, RoleOut, StaffIn, StaffOut, StaffPatch

router = APIRouter(tags=["admin"])
STAFF_ROLES = {"SUPER_ADMIN", "COORDENADOR", "OPERADOR"}


def _assignable(user: CurrentUser) -> set[str]:
    """Super admin atribui qualquer papel de equipe; coordenador só cria operadores."""
    return STAFF_ROLES if user.role == "SUPER_ADMIN" else {"OPERADOR"}


def _out(u: UserAccount) -> StaffOut:
    return StaffOut(user_id=u.user_id, full_name=decrypt(u.full_name_enc) or "", email=u.email,
                    role_code=u.role.code, status=u.status, last_login_at=u.last_login_at)


@router.get("/roles", response_model=list[RoleOut])
async def roles(user: CurrentUser = Depends(require("USER_READ")), db: AsyncSession = Depends(get_db)):
    rows = (await db.scalars(select(Role).where(Role.code.in_(_assignable(user))))).all()
    return [RoleOut(code=r.code, name=r.name) for r in rows]


@router.get("/staff", response_model=list[StaffOut])
async def list_staff(db: AsyncSession = Depends(get_db), _: CurrentUser = Depends(require("USER_READ"))):
    rows = (await db.scalars(select(UserAccount).join(Role).where(Role.code.in_(STAFF_ROLES))
                             .order_by(UserAccount.user_id))).all()
    return [_out(u) for u in rows]


@router.post("/staff", response_model=StaffOut, status_code=status.HTTP_201_CREATED)
async def create_staff(body: StaffIn, db: AsyncSession = Depends(get_db),
                       user: CurrentUser = Depends(require("USER_MANAGE"))):
    if body.role_code not in _assignable(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Você não pode atribuir este papel.")
    role = await db.scalar(select(Role).where(Role.code == body.role_code))
    u = UserAccount(email=body.email.lower(), full_name_enc=encrypt(body.full_name),
                    password_hash=hash_password(body.password), role_id=role.role_id)
    db.add(u)
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Já existe uma conta com este e-mail.") from None
    await db.refresh(u, ["role"])
    audit(db, user.id, "STAFF_CREATE", "user", u.user_id, {"role": body.role_code})
    await db.commit()
    return _out(u)


@router.patch("/staff/{user_id}", response_model=StaffOut)
async def update_staff(user_id: int, body: StaffPatch, db: AsyncSession = Depends(get_db),
                       user: CurrentUser = Depends(require("USER_MANAGE"))):
    u = await db.get(UserAccount, user_id)
    if u is None or u.role.code not in STAFF_ROLES:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Usuário não encontrado.")
    if u.role.code not in _assignable(user):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Você não pode alterar este usuário.")
    if u.user_id == user.id and (body.status == "INATIVO" or (body.role_code and body.role_code != user.role)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Você não pode desativar nem rebaixar a si mesmo.")
    if body.full_name:
        u.full_name_enc = encrypt(body.full_name)
    if body.status:
        if body.status not in {"ATIVO", "INATIVO"}:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Status inválido.")
        u.status = body.status
    if body.role_code:
        if body.role_code not in _assignable(user):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "Você não pode atribuir este papel.")
        u.role_id = (await db.scalar(select(Role).where(Role.code == body.role_code))).role_id
    if body.new_password:
        u.password_hash = hash_password(body.new_password)
    await db.flush()
    await db.refresh(u, ["role"])
    audit(db, user.id, "STAFF_UPDATE", "user", u.user_id)
    await db.commit()
    return _out(u)


@router.get("/audit", response_model=list[AuditOut])
async def audit_list(limit: int = 200, db: AsyncSession = Depends(get_db),
                     _: CurrentUser = Depends(require("AUDIT_READ"))):
    rows = await db.scalars(select(AuditLog).order_by(AuditLog.audit_id.desc()).limit(min(limit, 500)))
    return [AuditOut(audit_id=a.audit_id, user_id=a.user_id, action=a.action, entity=a.entity,
                     entity_id=a.entity_id, created_at=a.created_at) for a in rows]


@router.get("/navigation/tree")
async def nav_tree(db: AsyncSession = Depends(get_db), user: CurrentUser = Depends(get_current_user)):
    """Menu já filtrado pela permissão do usuário. O FE só renderiza."""
    items = (await db.scalars(select(NavItem).order_by(NavItem.sort_order))).all()
    groups: dict[str, list[dict]] = {}
    for i in items:
        if i.min_permission_code in user.permissions:
            groups.setdefault(i.group_label, []).append(
                {"key": i.item_key, "label": i.label, "path": i.path, "icon": i.icon_name})
    order = ["Operação", "Administração", "Minha família"]
    return {"groups": [{"label": g, "items": groups[g]} for g in order if g in groups]}
