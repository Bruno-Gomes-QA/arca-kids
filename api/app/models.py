"""Modelos. Schemas: identity (acesso/RBAC), kids (domínio), audit.

Colunas `*_enc` guardam texto cifrado (AES-GCM) — ver app/core/crypto.py.
"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

ACTIVE = "status IN ('AGUARDANDO','PRESENTE')"


class Base(DeclarativeBase):
    pass


def _pk() -> Mapped[int]:
    return mapped_column(BigInteger, primary_key=True, autoincrement=True)


# ── identity ─────────────────────────────────────────


class Permission(Base):
    __tablename__ = "permission"
    __table_args__ = {"schema": "identity"}
    permission_id: Mapped[int] = _pk()
    code: Mapped[str] = mapped_column(String(100), unique=True)
    description: Mapped[str | None] = mapped_column(String(255))


class Role(Base):
    __tablename__ = "role"
    __table_args__ = {"schema": "identity"}
    role_id: Mapped[int] = _pk()
    code: Mapped[str] = mapped_column(String(50), unique=True)
    name: Mapped[str] = mapped_column(String(100))


class RolePermission(Base):
    __tablename__ = "role_permission"
    __table_args__ = (
        UniqueConstraint("role_id", "permission_id"),
        {"schema": "identity"},
    )
    role_permission_id: Mapped[int] = _pk()
    role_id: Mapped[int] = mapped_column(ForeignKey("identity.role.role_id", ondelete="CASCADE"))
    permission_id: Mapped[int] = mapped_column(
        ForeignKey("identity.permission.permission_id", ondelete="CASCADE")
    )


class NavItem(Base):
    """Menu guiado pelo banco; a API filtra por permissão do usuário."""

    __tablename__ = "nav_item"
    __table_args__ = {"schema": "identity"}
    item_key: Mapped[str] = mapped_column(String(50), primary_key=True)
    group_label: Mapped[str] = mapped_column(String(100))
    label: Mapped[str] = mapped_column(String(100))
    path: Mapped[str] = mapped_column(String(100))
    icon_name: Mapped[str] = mapped_column(String(50))
    min_permission_code: Mapped[str] = mapped_column(String(100))
    sort_order: Mapped[int] = mapped_column(Integer, default=0)


class UserAccount(Base):
    __tablename__ = "user_account"
    __table_args__ = {"schema": "identity"}
    user_id: Mapped[int] = _pk()
    email: Mapped[str] = mapped_column(String(255), unique=True)  # login: único dado em claro
    full_name_enc: Mapped[str] = mapped_column(Text)
    phone_enc: Mapped[str | None] = mapped_column(Text)
    phone_hash: Mapped[str | None] = mapped_column(String(64), index=True)
    password_hash: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="ATIVO", server_default="ATIVO")
    role_id: Mapped[int] = mapped_column(ForeignKey("identity.role.role_id"))
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    role: Mapped[Role] = relationship(lazy="joined")


class RefreshToken(Base):
    __tablename__ = "refresh_token"
    __table_args__ = {"schema": "identity"}
    refresh_token_id: Mapped[int] = _pk()
    user_id: Mapped[int] = mapped_column(
        ForeignKey("identity.user_account.user_id", ondelete="CASCADE"), index=True
    )
    jti: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AccessTokenBlacklist(Base):
    __tablename__ = "access_token_blacklist"
    __table_args__ = {"schema": "identity"}
    id: Mapped[int] = _pk()
    jti: Mapped[str] = mapped_column(String(64), unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


# ── kids ─────────────────────────────────────────────


class Room(Base):
    __tablename__ = "room"
    __table_args__ = {"schema": "kids"}
    room_id: Mapped[int] = _pk()
    name: Mapped[str] = mapped_column(String(100), unique=True)
    min_age_months: Mapped[int] = mapped_column(Integer)
    max_age_months: Mapped[int] = mapped_column(Integer)
    capacity: Mapped[int] = mapped_column(Integer)
    color: Mapped[str] = mapped_column(String(20), default="blue", server_default="blue")
    active: Mapped[bool] = mapped_column(Boolean, default=True, server_default=text("true"))


class Child(Base):
    __tablename__ = "child"
    __table_args__ = {"schema": "kids"}
    child_id: Mapped[int] = _pk()
    guardian_id: Mapped[int] = mapped_column(
        ForeignKey("identity.user_account.user_id", ondelete="CASCADE"), index=True
    )
    name_enc: Mapped[str] = mapped_column(Text)
    birth_date_enc: Mapped[str] = mapped_column(Text)
    notes_enc: Mapped[str | None] = mapped_column(Text)  # alergias/saúde: dado sensível
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AuthorizedPickup(Base):
    __tablename__ = "authorized_pickup"
    __table_args__ = {"schema": "kids"}
    pickup_id: Mapped[int] = _pk()
    guardian_id: Mapped[int] = mapped_column(
        ForeignKey("identity.user_account.user_id", ondelete="CASCADE"), index=True
    )
    name_enc: Mapped[str] = mapped_column(Text)
    phone_enc: Mapped[str | None] = mapped_column(Text)


class ServiceEvent(Base):
    __tablename__ = "service_event"
    __table_args__ = {"schema": "kids"}
    event_id: Mapped[int] = _pk()
    name: Mapped[str] = mapped_column(String(150))
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(10), default="ABERTO", server_default="ABERTO")
    checkin_code: Mapped[str] = mapped_column(String(6))
    opened_by: Mapped[int | None] = mapped_column(ForeignKey("identity.user_account.user_id", ondelete="SET NULL"))
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Attendance(Base):
    __tablename__ = "attendance"
    __table_args__ = (
        Index(
            "uq_attendance_active_child",
            "event_id",
            "child_id",
            unique=True,
            postgresql_where=text(ACTIVE),
        ),
        Index(
            "uq_attendance_active_code",
            "event_id",
            "pickup_code_hash",
            unique=True,
            postgresql_where=text(ACTIVE),
        ),
        {"schema": "kids"},
    )
    attendance_id: Mapped[int] = _pk()
    event_id: Mapped[int] = mapped_column(ForeignKey("kids.service_event.event_id", ondelete="CASCADE"), index=True)
    child_id: Mapped[int] = mapped_column(ForeignKey("kids.child.child_id", ondelete="CASCADE"), index=True)
    room_id: Mapped[int | None] = mapped_column(ForeignKey("kids.room.room_id", ondelete="SET NULL"))
    status: Mapped[str] = mapped_column(String(12))  # AGUARDANDO|PRESENTE|RETIRADO|CANCELADO
    pickup_code_hash: Mapped[str] = mapped_column(String(64))
    pickup_code_enc: Mapped[str] = mapped_column(Text)
    picked_up_by_enc: Mapped[str | None] = mapped_column(Text)
    requested_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
    checked_in_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    checked_out_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    checkin_by: Mapped[int | None] = mapped_column(ForeignKey("identity.user_account.user_id", ondelete="SET NULL"))
    checkout_by: Mapped[int | None] = mapped_column(ForeignKey("identity.user_account.user_id", ondelete="SET NULL"))

    child: Mapped[Child] = relationship(lazy="joined")
    room: Mapped[Room | None] = relationship(lazy="joined")


class ConsentLog(Base):
    __tablename__ = "consent_log"
    __table_args__ = {"schema": "kids"}
    consent_id: Mapped[int] = _pk()
    user_id: Mapped[int] = mapped_column(
        ForeignKey("identity.user_account.user_id", ondelete="CASCADE"), index=True
    )
    terms_version: Mapped[str] = mapped_column(String(30))
    accepted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


# ── audit ────────────────────────────────────────────


class AuditLog(Base):
    """Trilha de ações. Nunca guarda dado pessoal — só ids e tipo de ação."""

    __tablename__ = "log"
    __table_args__ = {"schema": "audit"}
    audit_id: Mapped[int] = _pk()
    user_id: Mapped[int | None] = mapped_column(BigInteger)
    action: Mapped[str] = mapped_column(String(60), index=True)
    entity: Mapped[str | None] = mapped_column(String(60))
    entity_id: Mapped[int | None] = mapped_column(BigInteger)
    detail: Mapped[dict | None] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), index=True)
