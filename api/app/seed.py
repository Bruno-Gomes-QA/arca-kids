"""Dados de DEMONSTRAÇÃO (fictícios). Uso: python -m app.seed"""

import asyncio

from sqlalchemy import select

from app.core.crypto import encrypt
from app.core.db import SessionLocal
from app.core.security import hash_password
from app.models import Role, Room, UserAccount

DEMO_USERS = [
    ("admin@arcakids.demo", "Ana Administradora", "SUPER_ADMIN"),
    ("coord@arcakids.demo", "Carlos Coordenador", "COORDENADOR"),
    ("operador@arcakids.demo", "Olívia Operadora", "OPERADOR"),
]
DEMO_PASSWORD = "Arca@2026demo"
ROOMS = [
    ("Berçário", 0, 23, 8, "coral"), ("Maternal", 24, 47, 12, "yellow"),
    ("Jardim", 48, 83, 15, "mint"), ("Kids", 84, 143, 20, "blue"),
]


async def main() -> None:
    async with SessionLocal() as db:
        for email, name, role_code in DEMO_USERS:
            if await db.scalar(select(UserAccount.user_id).where(UserAccount.email == email)):
                continue
            role = await db.scalar(select(Role).where(Role.code == role_code))
            db.add(UserAccount(email=email, full_name_enc=encrypt(name),
                               password_hash=hash_password(DEMO_PASSWORD), role_id=role.role_id))
        for name, lo, hi, cap, color in ROOMS:
            if not await db.scalar(select(Room.room_id).where(Room.name == name)):
                db.add(Room(name=name, min_age_months=lo, max_age_months=hi, capacity=cap, color=color))
        await db.commit()
    print(f"Seed ok. Usuários demo: {[u[0] for u in DEMO_USERS]} / senha: {DEMO_PASSWORD}")


if __name__ == "__main__":
    asyncio.run(main())
