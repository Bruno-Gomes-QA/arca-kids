"""Portal do responsável: filhos, autorizados, check-in por código, privacidade (LGPD)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.audit import audit
from app.core.crypto import decrypt, encrypt, normalize_phone
from app.core.db import get_db
from app.core.rate_limit import limiter
from app.deps import CurrentUser, require
from app.models import (
    Attendance,
    AuthorizedPickup,
    Child,
    ConsentLog,
    ServiceEvent,
    UserAccount,
)
from app.schemas import (
    CheckinIn,
    ChildIn,
    ChildOut,
    MyAttendanceOut,
    PickupIn,
    PickupOut,
)
from app.services.attendance import (
    ACTIVE_STATUSES,
    age_months,
    child_birth,
    create_attendance,
    utcnow,
)

router = APIRouter(prefix="/me", tags=["família"])
guardian = require("GUARDIAN_SELF")


def _child_out(c: Child) -> ChildOut:
    b = child_birth(c)
    return ChildOut(child_id=c.child_id, name=decrypt(c.name_enc) or "", birth_date=b,
                    age_months=age_months(b, utcnow().date()), notes=decrypt(c.notes_enc))


async def _own_child(db: AsyncSession, user: CurrentUser, child_id: int) -> Child:
    c = await db.get(Child, child_id)
    if c is None or c.guardian_id != user.id:  # 404 também para filho de outro (sem vazar existência)
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Criança não encontrada.")
    return c


# ── filhos ──
@router.get("/children", response_model=list[ChildOut])
async def list_children(db: AsyncSession = Depends(get_db), user: CurrentUser = Depends(guardian)):
    rows = (await db.scalars(select(Child).where(Child.guardian_id == user.id).order_by(Child.child_id))).all()
    return [_child_out(c) for c in rows]


@router.post("/children", response_model=ChildOut, status_code=status.HTTP_201_CREATED)
async def add_child(body: ChildIn, db: AsyncSession = Depends(get_db), user: CurrentUser = Depends(guardian)):
    c = Child(guardian_id=user.id, name_enc=encrypt(body.name),
              birth_date_enc=encrypt(body.birth_date.isoformat()), notes_enc=encrypt(body.notes or None))
    db.add(c)
    await db.flush()
    audit(db, user.id, "CHILD_CREATE", "child", c.child_id)
    await db.commit()
    return _child_out(c)


@router.put("/children/{child_id}", response_model=ChildOut)
async def edit_child(child_id: int, body: ChildIn, db: AsyncSession = Depends(get_db),
                     user: CurrentUser = Depends(guardian)):
    c = await _own_child(db, user, child_id)
    c.name_enc, c.birth_date_enc = encrypt(body.name), encrypt(body.birth_date.isoformat())
    c.notes_enc = encrypt(body.notes or None)
    audit(db, user.id, "CHILD_UPDATE", "child", c.child_id)
    await db.commit()
    return _child_out(c)


@router.delete("/children/{child_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_child(child_id: int, db: AsyncSession = Depends(get_db), user: CurrentUser = Depends(guardian)):
    c = await _own_child(db, user, child_id)
    await db.delete(c)
    audit(db, user.id, "CHILD_DELETE", "child", child_id)
    await db.commit()


# ── autorizados ──
@router.get("/pickups", response_model=list[PickupOut])
async def list_pickups(db: AsyncSession = Depends(get_db), user: CurrentUser = Depends(guardian)):
    rows = (await db.scalars(select(AuthorizedPickup).where(AuthorizedPickup.guardian_id == user.id))).all()
    return [PickupOut(pickup_id=p.pickup_id, name=decrypt(p.name_enc) or "", phone=decrypt(p.phone_enc)) for p in rows]


@router.post("/pickups", response_model=PickupOut, status_code=status.HTTP_201_CREATED)
async def add_pickup(body: PickupIn, db: AsyncSession = Depends(get_db), user: CurrentUser = Depends(guardian)):
    p = AuthorizedPickup(guardian_id=user.id, name_enc=encrypt(body.name),
                         phone_enc=encrypt(normalize_phone(body.phone)) if body.phone else None)
    db.add(p)
    await db.flush()
    audit(db, user.id, "PICKUP_CREATE", "pickup", p.pickup_id)
    await db.commit()
    return PickupOut(pickup_id=p.pickup_id, name=body.name, phone=body.phone)


@router.delete("/pickups/{pickup_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_pickup(pickup_id: int, db: AsyncSession = Depends(get_db), user: CurrentUser = Depends(guardian)):
    p = await db.get(AuthorizedPickup, pickup_id)
    if p is None or p.guardian_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Autorizado não encontrado.")
    await db.delete(p)
    await db.commit()


# ── check-in ──
def _my_att(a: Attendance, ev_name: str) -> MyAttendanceOut:
    return MyAttendanceOut(attendance_id=a.attendance_id, event_name=ev_name, child_id=a.child_id,
                           child_name=decrypt(a.child.name_enc) or "", room_name=a.room.name if a.room else None,
                           status=a.status, pickup_code=decrypt(a.pickup_code_enc) or "")


@router.post("/checkin", response_model=list[MyAttendanceOut], status_code=status.HTTP_201_CREATED)
@limiter.limit("30/hour")
async def checkin(request: Request, body: CheckinIn, db: AsyncSession = Depends(get_db),
                  user: CurrentUser = Depends(guardian)):
    """Pai informa o código do culto (exibido na recepção). Cria presença AGUARDANDO + sala automática."""
    ev = await db.scalar(select(ServiceEvent).where(ServiceEvent.checkin_code == body.event_code,
                                                    ServiceEvent.status == "ABERTO"))
    if ev is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Código do culto inválido ou culto encerrado.")
    out: list[MyAttendanceOut] = []
    for cid in dict.fromkeys(body.child_ids):
        child = await _own_child(db, user, cid)
        dup = await db.scalar(select(Attendance.attendance_id).where(
            Attendance.event_id == ev.event_id, Attendance.child_id == cid,
            Attendance.status.in_(ACTIVE_STATUSES)))
        if dup:
            raise HTTPException(status.HTTP_409_CONFLICT,
                                f"{decrypt(child.name_enc)} já está registrado neste culto.")
        att = await create_attendance(db, ev, child)
        await db.flush()
        await db.refresh(att, ["room"])
        out.append(_my_att(att, ev.name))
        audit(db, user.id, "CHECKIN_REQUEST", "attendance", att.attendance_id)
    await db.commit()
    return out


@router.get("/attendance", response_model=list[MyAttendanceOut])
async def my_attendance(db: AsyncSession = Depends(get_db), user: CurrentUser = Depends(guardian)):
    """Presenças ativas dos meus filhos."""
    rows = (await db.execute(
        select(Attendance, ServiceEvent.name)
        .join(Child, Child.child_id == Attendance.child_id)
        .join(ServiceEvent, ServiceEvent.event_id == Attendance.event_id)
        .where(Child.guardian_id == user.id, Attendance.status.in_(ACTIVE_STATUSES))
        .order_by(Attendance.attendance_id)
    )).all()
    return [_my_att(a, n) for a, n in rows]


@router.post("/attendance/{attendance_id}/cancel", status_code=status.HTTP_204_NO_CONTENT)
async def cancel(attendance_id: int, db: AsyncSession = Depends(get_db), user: CurrentUser = Depends(guardian)):
    a = await db.get(Attendance, attendance_id)
    if a is None or a.child.guardian_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Registro não encontrado.")
    if a.status != "AGUARDANDO":
        raise HTTPException(status.HTTP_409_CONFLICT, "Só é possível cancelar antes da equipe confirmar a entrada.")
    a.status = "CANCELADO"
    await db.commit()


# ── LGPD: exportar e excluir ──
@router.get("/export")
async def export_data(db: AsyncSession = Depends(get_db), user: CurrentUser = Depends(guardian)):
    acc = await db.get(UserAccount, user.id)
    children = (await db.scalars(select(Child).where(Child.guardian_id == user.id))).all()
    pickups = (await db.scalars(select(AuthorizedPickup).where(AuthorizedPickup.guardian_id == user.id))).all()
    consents = (await db.scalars(select(ConsentLog).where(ConsentLog.user_id == user.id))).all()
    att = (await db.scalars(select(Attendance).join(Child).where(Child.guardian_id == user.id))).all()
    audit(db, user.id, "DATA_EXPORT", "user", user.id)
    await db.commit()
    return {
        "responsavel": {"nome": user.full_name, "email": acc.email, "telefone": decrypt(acc.phone_enc)},
        "criancas": [c.model_dump(mode="json") for c in map(_child_out, children)],
        "autorizados": [{"nome": decrypt(p.name_enc), "telefone": decrypt(p.phone_enc)} for p in pickups],
        "consentimentos": [{"versao": c.terms_version, "aceito_em": c.accepted_at.isoformat()} for c in consents],
        "presencas": [{"culto_id": a.event_id, "status": a.status, "solicitado_em": a.requested_at.isoformat()}
                      for a in att],
    }


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def delete_account(response: Response, db: AsyncSession = Depends(get_db),
                         user: CurrentUser = Depends(guardian)):
    """Exclusão real (não marcação): conta, filhos, autorizados, presenças e consentimentos (cascade)."""
    audit(db, None, "ACCOUNT_DELETE", "user", user.id)  # sem user_id: o titular deixa de existir
    await db.execute(delete(UserAccount).where(UserAccount.user_id == user.id))
    await db.commit()
    response.delete_cookie("arca_refresh", path="/api/auth")
