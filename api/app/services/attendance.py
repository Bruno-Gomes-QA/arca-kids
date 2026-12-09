"""Regras de negócio: idade, sala automática, código de retirada, serialização."""

from __future__ import annotations

import secrets
from datetime import date, datetime

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.crypto import blind_index, decrypt, encrypt
from app.models import Attendance, Child, Room, ServiceEvent, UserAccount
from app.schemas import AttendanceOut

ACTIVE_STATUSES = ("AGUARDANDO", "PRESENTE")


def age_months(birth: date, ref: date) -> int:
    months = (ref.year - birth.year) * 12 + (ref.month - birth.month)
    if ref.day < birth.day:
        months -= 1
    return max(months, 0)


def child_birth(child: Child) -> date:
    return date.fromisoformat(decrypt(child.birth_date_enc) or "")


async def occupancy(db: AsyncSession, event_id: int) -> dict[int, int]:
    rows = await db.execute(
        select(Attendance.room_id, func.count())
        .where(Attendance.event_id == event_id, Attendance.status.in_(ACTIVE_STATUSES),
               Attendance.room_id.is_not(None))
        .group_by(Attendance.room_id)
    )
    return {rid: n for rid, n in rows.all()}


async def pick_room(db: AsyncSession, event_id: int, months: int) -> Room | None:
    """Sala ativa cuja faixa contém a idade, com vaga e menor ocupação. None => manual."""
    rooms = (
        await db.scalars(
            select(Room).where(Room.active.is_(True), Room.min_age_months <= months,
                               Room.max_age_months >= months)
        )
    ).all()
    occ = await occupancy(db, event_id)
    free = [r for r in rooms if occ.get(r.room_id, 0) < r.capacity]
    if not free:
        return None
    return min(free, key=lambda r: (occ.get(r.room_id, 0) / r.capacity, r.room_id))


async def new_pickup_code(db: AsyncSession, event_id: int) -> tuple[str, str]:
    """Código de 4 dígitos único entre as presenças ativas do culto. Retorna (code, hash)."""
    for _ in range(100):
        code = f"{secrets.randbelow(10000):04d}"
        h = blind_index(f"{event_id}:{code}")
        taken = await db.scalar(
            select(Attendance.attendance_id).where(
                Attendance.event_id == event_id,
                Attendance.pickup_code_hash == h,
                Attendance.status.in_(ACTIVE_STATUSES),
            )
        )
        if not taken:
            return code, h
    raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Culto lotado de códigos. Fale com a equipe.")


async def create_attendance(db: AsyncSession, event: ServiceEvent, child: Child) -> Attendance:
    months = age_months(child_birth(child), event.starts_at.date())
    room = await pick_room(db, event.event_id, months)
    code, h = await new_pickup_code(db, event.event_id)
    att = Attendance(
        event_id=event.event_id, child_id=child.child_id, room_id=room.room_id if room else None,
        status="AGUARDANDO", pickup_code_hash=h, pickup_code_enc=encrypt(code),
    )
    db.add(att)
    return att


async def serialize_staff(db: AsyncSession, att: Attendance, event: ServiceEvent) -> AttendanceOut:
    guardian = await db.get(UserAccount, att.child.guardian_id)
    return AttendanceOut(
        attendance_id=att.attendance_id, status=att.status, room_id=att.room_id,
        room_name=att.room.name if att.room else None,
        needs_room=att.room_id is None and att.status in ACTIVE_STATUSES,
        child_name=decrypt(att.child.name_enc) or "",
        age_months=age_months(child_birth(att.child), event.starts_at.date()),
        notes=decrypt(att.child.notes_enc),
        guardian_name=decrypt(guardian.full_name_enc) or "" if guardian else "",
        guardian_phone=decrypt(guardian.phone_enc) if guardian else None,
        requested_at=att.requested_at, checked_in_at=att.checked_in_at, checked_out_at=att.checked_out_at,
    )


def utcnow() -> datetime:
    from datetime import UTC

    return datetime.now(UTC)
