"""Retenção LGPD: apaga registros de presença mais antigos que RETENTION_DAYS."""

from __future__ import annotations

import asyncio
import logging
from datetime import timedelta

from sqlalchemy import delete

from app.core.config import settings
from app.core.db import SessionLocal
from app.models import Attendance
from app.services.attendance import utcnow

log = logging.getLogger("arca.retention")


async def purge_once() -> int:
    cutoff = utcnow() - timedelta(days=settings.retention_days)
    async with SessionLocal() as db:
        res = await db.execute(delete(Attendance).where(Attendance.requested_at < cutoff))
        await db.commit()
        return res.rowcount or 0


async def purge_loop() -> None:
    while True:
        try:
            n = await purge_once()
            if n:
                log.info("retenção: %s registros de presença apagados", n)
        except Exception:
            log.exception("falha na rotina de retenção")
        await asyncio.sleep(24 * 3600)
