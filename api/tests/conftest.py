import asyncio
import base64
import os
import subprocess
import sys
import uuid

# Env ANTES de importar a app.
os.environ.setdefault("DATABASE_URL", "postgresql+asyncpg://arca:arca@localhost:55432/arca_test")
os.environ["KIDS_ENCRYPTION_KEY"] = base64.urlsafe_b64encode(b"k" * 32).decode()
os.environ["JWT_SECRET"] = "test-secret-test-secret-test-secret"
os.environ["RATE_LIMIT_ENABLED"] = "false"

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient


async def _reset_db():
    from sqlalchemy import text
    from sqlalchemy.ext.asyncio import create_async_engine

    eng = create_async_engine(os.environ["DATABASE_URL"])
    async with eng.begin() as conn:
        for s in ("audit", "kids", "identity"):
            await conn.execute(text(f"DROP SCHEMA IF EXISTS {s} CASCADE"))
        await conn.execute(text("DROP TABLE IF EXISTS public.alembic_version"))
    await eng.dispose()


@pytest.fixture(scope="session", autouse=True)
def migrated():
    api_dir = os.path.dirname(os.path.dirname(__file__))
    asyncio.run(_reset_db())
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"], cwd=api_dir, check=True)


@pytest_asyncio.fixture(scope="session")
async def client(migrated):
    from app.main import app

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


async def _mk_staff(client, role: str):
    """Cria staff direto no banco (sem passar pela API) e faz login."""
    from sqlalchemy import select

    from app.core.crypto import encrypt
    from app.core.db import SessionLocal
    from app.core.security import hash_password
    from app.models import Role, UserAccount

    email = f"{role.lower()}-{uuid.uuid4().hex[:6]}@t.dev"
    async with SessionLocal() as db:
        r = await db.scalar(select(Role).where(Role.code == role))
        db.add(UserAccount(email=email, full_name_enc=encrypt(f"Staff {role}"),
                           password_hash=hash_password("Senha@1234"), role_id=r.role_id))
        await db.commit()
    resp = await client.post("/api/auth/login", json={"email": email, "password": "Senha@1234"})
    assert resp.status_code == 200, resp.text
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}, email


@pytest_asyncio.fixture
async def admin(client):
    return (await _mk_staff(client, "SUPER_ADMIN"))[0]


@pytest_asyncio.fixture
async def coord(client):
    return (await _mk_staff(client, "COORDENADOR"))[0]


@pytest_asyncio.fixture
async def operator(client):
    return (await _mk_staff(client, "OPERADOR"))[0]


@pytest_asyncio.fixture
async def parent(client):
    email = f"pai-{uuid.uuid4().hex[:6]}@t.dev"
    r = await client.post("/api/auth/register", json={
        "full_name": "Paulo Pai", "email": email, "phone": "(11) 91234-5678",
        "password": "Senha@1234", "accept_terms": True})
    assert r.status_code == 201, r.text
    client.cookies.clear()
    return {"Authorization": f"Bearer {r.json()['access_token']}"}, email


@pytest.fixture(autouse=True)
def _clear_cookies(client):
    client.cookies.clear()
