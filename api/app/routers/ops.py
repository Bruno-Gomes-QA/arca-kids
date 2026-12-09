"""Operação da equipe: salas, cultos, painel de presença, retirada, relatórios."""

from __future__ import annotations

import csv
import io
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import PlainTextResponse
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.audit import audit
from app.core.crypto import blind_index, decrypt, encrypt
from app.core.db import get_db
from app.core.rate_limit import limiter
from app.deps import CurrentUser, require
from app.models import Attendance, AuthorizedPickup, Room, ServiceEvent, UserAccount
from app.schemas import (
    AttendanceOut,
    CheckoutIn,
    EventIn,
    EventOut,
    EventSummary,
    LookupOut,
    RoomChangeIn,
    RoomIn,
    RoomOut,
    RoomSummary,
)
from app.services.attendance import ACTIVE_STATUSES, occupancy, serialize_staff, utcnow

router = APIRouter(tags=["operação"])


def _room_out(r: Room) -> RoomOut:
    return RoomOut(room_id=r.room_id, name=r.name, min_age_months=r.min_age_months,
                   max_age_months=r.max_age_months, capacity=r.capacity, color=r.color, active=r.active)


# ── salas ──
@router.get("/rooms", response_model=list[RoomOut])
async def list_rooms(db: AsyncSession = Depends(get_db), _: CurrentUser = Depends(require("ROOM_READ"))):
    return [_room_out(r) for r in (await db.scalars(select(Room).order_by(Room.min_age_months))).all()]


@router.post("/rooms", response_model=RoomOut, status_code=status.HTTP_201_CREATED)
async def create_room(body: RoomIn, db: AsyncSession = Depends(get_db),
                      user: CurrentUser = Depends(require("ROOM_MANAGE"))):
    r = Room(**body.model_dump())
    db.add(r)
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Já existe uma sala com este nome.") from None
    audit(db, user.id, "ROOM_CREATE", "room", r.room_id)
    await db.commit()
    return _room_out(r)


@router.put("/rooms/{room_id}", response_model=RoomOut)
async def update_room(room_id: int, body: RoomIn, db: AsyncSession = Depends(get_db),
                      user: CurrentUser = Depends(require("ROOM_MANAGE"))):
    r = await db.get(Room, room_id)
    if r is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Sala não encontrada.")
    for k, v in body.model_dump().items():
        setattr(r, k, v)
    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, "Já existe uma sala com este nome.") from None
    audit(db, user.id, "ROOM_UPDATE", "room", r.room_id)
    await db.commit()
    return _room_out(r)


# ── cultos ──
def _ev_out(e: ServiceEvent) -> EventOut:
    return EventOut(event_id=e.event_id, name=e.name, starts_at=e.starts_at, status=e.status,
                    checkin_code=e.checkin_code, closed_at=e.closed_at)


@router.get("/events", response_model=list[EventOut])
async def list_events(db: AsyncSession = Depends(get_db), _: CurrentUser = Depends(require("EVENT_READ"))):
    rows = await db.scalars(select(ServiceEvent).order_by(ServiceEvent.event_id.desc()).limit(60))
    return [_ev_out(e) for e in rows.all()]


@router.post("/events", response_model=EventOut, status_code=status.HTTP_201_CREATED)
async def open_event(body: EventIn, db: AsyncSession = Depends(get_db),
                     user: CurrentUser = Depends(require("EVENT_MANAGE"))):
    open_codes = set((await db.scalars(select(ServiceEvent.checkin_code).where(ServiceEvent.status == "ABERTO"))).all())
    code = next(c for c in (f"{secrets.randbelow(10**6):06d}" for _ in range(1000)) if c not in open_codes)
    e = ServiceEvent(name=body.name, starts_at=body.starts_at or utcnow(), checkin_code=code, opened_by=user.id)
    db.add(e)
    await db.flush()
    audit(db, user.id, "EVENT_OPEN", "event", e.event_id)
    await db.commit()
    return _ev_out(e)


@router.post("/events/{event_id}/close", response_model=EventOut)
async def close_event(event_id: int, db: AsyncSession = Depends(get_db),
                      user: CurrentUser = Depends(require("EVENT_MANAGE"))):
    e = await _event(db, event_id)
    if e.status == "FECHADO":
        raise HTTPException(status.HTTP_409_CONFLICT, "Culto já encerrado.")
    e.status, e.closed_at = "FECHADO", utcnow()
    # Quem ainda não foi confirmado na entrada não entra mais; PRESENTE segue valendo p/ retirada.
    for a in (await db.scalars(select(Attendance).where(Attendance.event_id == event_id,
                                                        Attendance.status == "AGUARDANDO"))).all():
        a.status = "CANCELADO"
    audit(db, user.id, "EVENT_CLOSE", "event", e.event_id)
    await db.commit()
    return _ev_out(e)


async def _event(db: AsyncSession, event_id: int) -> ServiceEvent:
    e = await db.get(ServiceEvent, event_id)
    if e is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Culto não encontrado.")
    return e


# ── painel ──
@router.get("/events/{event_id}/attendance", response_model=list[AttendanceOut])
async def event_attendance(event_id: int, status_filter: str | None = None, db: AsyncSession = Depends(get_db),
                           _: CurrentUser = Depends(require("ATTENDANCE_READ"))):
    ev = await _event(db, event_id)
    q = select(Attendance).where(Attendance.event_id == event_id, Attendance.status != "CANCELADO")
    if status_filter:
        q = q.where(Attendance.status == status_filter)
    rows = (await db.scalars(q.order_by(Attendance.requested_at))).unique().all()
    return [await serialize_staff(db, a, ev) for a in rows]


async def _att(db: AsyncSession, attendance_id: int) -> tuple[Attendance, ServiceEvent]:
    a = await db.get(Attendance, attendance_id)
    if a is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Registro não encontrado.")
    return a, await _event(db, a.event_id)


@router.post("/attendance/{attendance_id}/confirm", response_model=AttendanceOut)
async def confirm(attendance_id: int, db: AsyncSession = Depends(get_db),
                  user: CurrentUser = Depends(require("ATTENDANCE_WRITE"))):
    a, ev = await _att(db, attendance_id)
    if a.status != "AGUARDANDO":
        raise HTTPException(status.HTTP_409_CONFLICT, "Esta criança não está aguardando confirmação.")
    if a.room_id is None:
        raise HTTPException(status.HTTP_409_CONFLICT, "Defina uma sala antes de confirmar a entrada.")
    a.status, a.checked_in_at, a.checkin_by = "PRESENTE", utcnow(), user.id
    audit(db, user.id, "CHECKIN_CONFIRM", "attendance", a.attendance_id)
    await db.commit()
    return await serialize_staff(db, a, ev)


@router.post("/attendance/{attendance_id}/room", response_model=AttendanceOut)
async def change_room(attendance_id: int, body: RoomChangeIn, db: AsyncSession = Depends(get_db),
                      user: CurrentUser = Depends(require("ATTENDANCE_WRITE"))):
    a, ev = await _att(db, attendance_id)
    if a.status not in ACTIVE_STATUSES:
        raise HTTPException(status.HTTP_409_CONFLICT, "Registro não está ativo.")
    room = await db.get(Room, body.room_id)
    if room is None or not room.active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Sala não encontrada ou inativa.")
    if a.room_id != room.room_id and (await occupancy(db, ev.event_id)).get(room.room_id, 0) >= room.capacity:
        raise HTTPException(status.HTTP_409_CONFLICT, "Sala lotada.")
    a.room_id = room.room_id
    await db.flush()
    await db.refresh(a, ["room"])
    audit(db, user.id, "ROOM_CHANGE", "attendance", a.attendance_id, {"room_id": room.room_id})
    await db.commit()
    return await serialize_staff(db, a, ev)


# ── retirada ──
async def _allowed_names(db: AsyncSession, a: Attendance) -> list[str]:
    guardian = await db.get(UserAccount, a.child.guardian_id)
    pickups = (await db.scalars(select(AuthorizedPickup).where(
        AuthorizedPickup.guardian_id == a.child.guardian_id))).all()
    return [decrypt(guardian.full_name_enc) or ""] + [decrypt(p.name_enc) or "" for p in pickups]


@router.get("/events/{event_id}/lookup", response_model=LookupOut)
@limiter.limit("60/minute")
async def lookup(request: Request, event_id: int, code: str, db: AsyncSession = Depends(get_db),
                 _: CurrentUser = Depends(require("ATTENDANCE_WRITE"))):
    ev = await _event(db, event_id)
    a = await db.scalar(select(Attendance).where(
        Attendance.event_id == event_id, Attendance.status == "PRESENTE",
        Attendance.pickup_code_hash == blind_index(f"{event_id}:{code}")))
    if a is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Código não encontrado entre as crianças presentes.")
    out = await serialize_staff(db, a, ev)
    return LookupOut(attendance=out, allowed_pickup_names=await _allowed_names(db, a))


@router.post("/attendance/{attendance_id}/checkout", response_model=AttendanceOut)
@limiter.limit("60/minute")
async def checkout(request: Request, attendance_id: int, body: CheckoutIn, db: AsyncSession = Depends(get_db),
                   user: CurrentUser = Depends(require("ATTENDANCE_WRITE"))):
    a, ev = await _att(db, attendance_id)
    if a.status != "PRESENTE":
        raise HTTPException(status.HTTP_409_CONFLICT, "Esta criança não está presente (já retirada?).")
    if blind_index(f"{a.event_id}:{body.code}") != a.pickup_code_hash:
        audit(db, user.id, "CHECKOUT_DENIED", "attendance", a.attendance_id)
        await db.commit()
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Código de retirada incorreto.")
    allowed = await _allowed_names(db, a)
    if body.picked_up_by.casefold() not in {n.casefold() for n in allowed}:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Pessoa não está na lista de responsáveis/autorizados.")
    a.status, a.checked_out_at, a.checkout_by = "RETIRADO", utcnow(), user.id
    a.picked_up_by_enc = encrypt(body.picked_up_by)
    audit(db, user.id, "CHECKOUT", "attendance", a.attendance_id)
    await db.commit()
    return await serialize_staff(db, a, ev)


# ── resumo / relatório ──
async def _summary(db: AsyncSession, ev: ServiceEvent) -> EventSummary:
    rooms = (await db.scalars(select(Room).where(Room.active.is_(True)).order_by(Room.min_age_months))).all()
    atts = (await db.scalars(select(Attendance).where(Attendance.event_id == ev.event_id,
                                                      Attendance.status != "CANCELADO"))).unique().all()
    rows: list[RoomSummary] = []
    for r in [*rooms, None]:
        rid = r.room_id if r else None
        mine = [a for a in atts if a.room_id == rid]
        if r is None and not mine:
            continue
        w = sum(a.status == "AGUARDANDO" for a in mine)
        p = sum(a.status == "PRESENTE" for a in mine)
        rows.append(RoomSummary(room_id=rid, room_name=r.name if r else "Sem sala definida",
                                capacity=r.capacity if r else None, waiting=w, present=p,
                                picked_up=sum(a.status == "RETIRADO" for a in mine),
                                full=bool(r and (w + p) >= r.capacity)))
    present = sum(a.status == "PRESENTE" for a in atts)
    return EventSummary(event=_ev_out(ev), rooms=rows, total_waiting=sum(a.status == "AGUARDANDO" for a in atts),
                        total_present=present, total_picked_up=sum(a.status == "RETIRADO" for a in atts),
                        pending_pickup_after_close=present if ev.status == "FECHADO" else 0)


@router.get("/events/{event_id}/summary", response_model=EventSummary)
async def summary(event_id: int, db: AsyncSession = Depends(get_db),
                  _: CurrentUser = Depends(require("ATTENDANCE_READ"))):
    return await _summary(db, await _event(db, event_id))


@router.get("/events/{event_id}/report.csv", response_class=PlainTextResponse)
async def report_csv(event_id: int, db: AsyncSession = Depends(get_db),
                     _: CurrentUser = Depends(require("REPORT_READ"))):
    """Somente contagens agregadas — nenhum dado pessoal."""
    s = await _summary(db, await _event(db, event_id))
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["culto", "sala", "capacidade", "aguardando", "presentes", "retirados"])
    for r in s.rooms:
        w.writerow([s.event.name, r.room_name, r.capacity or "", r.waiting, r.present, r.picked_up])
    w.writerow([s.event.name, "TOTAL", "", s.total_waiting, s.total_present, s.total_picked_up])
    return PlainTextResponse(buf.getvalue(), media_type="text/csv; charset=utf-8",
                             headers={"Content-Disposition": f'attachment; filename="culto-{event_id}.csv"'})
