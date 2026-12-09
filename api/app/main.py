from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from app.core.config import settings
from app.core.rate_limit import limiter
from app.routers import admin, auth, family, ops
from app.services.retention import purge_loop


@asynccontextmanager
async def lifespan(_: FastAPI):
    task = asyncio.create_task(purge_loop())
    yield
    task.cancel()


app = FastAPI(title="Arca Kids+ API", version="0.1.0", lifespan=lifespan, docs_url="/api/docs",
              openapi_url="/api/openapi.json")
app.state.limiter = limiter


@app.exception_handler(RateLimitExceeded)
async def _rate_limited(_: Request, __: RateLimitExceeded):
    return JSONResponse({"detail": "Muitas tentativas. Aguarde um pouco e tente de novo."}, status_code=429)


app.add_middleware(
    CORSMiddleware, allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
    allow_credentials=True, allow_methods=["*"], allow_headers=["*"],
)

for r in (auth.router, family.router, ops.router, admin.router):
    app.include_router(r, prefix="/api")


@app.get("/api/health")
async def health() -> dict:
    return {"status": "ok"}
