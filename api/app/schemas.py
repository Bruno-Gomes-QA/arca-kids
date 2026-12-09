from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, EmailStr, Field, field_validator


class _In(BaseModel):
    model_config = {"str_strip_whitespace": True}


# ── auth ──
class RegisterIn(_In):
    full_name: str = Field(min_length=3, max_length=150)
    email: EmailStr
    phone: str = Field(min_length=10, max_length=20)
    password: str = Field(min_length=8, max_length=72)
    accept_terms: bool

    @field_validator("accept_terms")
    @classmethod
    def _terms(cls, v: bool) -> bool:
        if not v:
            raise ValueError("É necessário aceitar o termo de consentimento.")
        return v


class LoginIn(_In):
    email: EmailStr
    password: str = Field(max_length=72)


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ForgotIn(_In):
    email: EmailStr


class ResetIn(_In):
    token: str
    new_password: str = Field(min_length=8, max_length=72)


class ChangePasswordIn(_In):
    current_password: str
    new_password: str = Field(min_length=8, max_length=72)


class MeOut(BaseModel):
    id: int
    email: str
    full_name: str
    role: str
    permissions: list[str]


# ── rooms ──
class RoomIn(_In):
    name: str = Field(min_length=2, max_length=100)
    min_age_months: int = Field(ge=0, le=216)
    max_age_months: int = Field(ge=0, le=216)
    capacity: int = Field(ge=1, le=500)
    color: str = "blue"
    active: bool = True

    @field_validator("max_age_months")
    @classmethod
    def _range(cls, v: int, info) -> int:
        if "min_age_months" in info.data and v < info.data["min_age_months"]:
            raise ValueError("A idade máxima não pode ser menor que a mínima.")
        return v


class RoomOut(RoomIn):
    room_id: int


# ── events ──
class EventIn(_In):
    name: str = Field(min_length=2, max_length=150)
    starts_at: datetime | None = None


class EventOut(BaseModel):
    event_id: int
    name: str
    starts_at: datetime
    status: str
    checkin_code: str
    closed_at: datetime | None


# ── family ──
class ChildIn(_In):
    name: str = Field(min_length=2, max_length=150)
    birth_date: date
    notes: str | None = Field(default=None, max_length=500)

    @field_validator("birth_date")
    @classmethod
    def _bd(cls, v: date) -> date:
        today = date.today()
        if v > today or (today.year - v.year) > 17:
            raise ValueError("Data de nascimento inválida (0 a 17 anos).")
        return v


class ChildOut(BaseModel):
    child_id: int
    name: str
    birth_date: date
    age_months: int
    notes: str | None


class PickupIn(_In):
    name: str = Field(min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=20)


class PickupOut(BaseModel):
    pickup_id: int
    name: str
    phone: str | None


class CheckinIn(_In):
    event_code: str = Field(min_length=6, max_length=6)
    child_ids: list[int] = Field(min_length=1, max_length=10)


class MyAttendanceOut(BaseModel):
    attendance_id: int
    event_name: str
    child_id: int
    child_name: str
    room_name: str | None
    status: str
    pickup_code: str


# ── staff attendance ──
class AttendanceOut(BaseModel):
    attendance_id: int
    status: str
    room_id: int | None
    room_name: str | None
    needs_room: bool
    child_name: str
    age_months: int
    notes: str | None
    guardian_name: str
    guardian_phone: str | None
    requested_at: datetime
    checked_in_at: datetime | None
    checked_out_at: datetime | None


class LookupOut(BaseModel):
    attendance: AttendanceOut
    allowed_pickup_names: list[str]


class RoomChangeIn(BaseModel):
    room_id: int


class CheckoutIn(_In):
    code: str = Field(min_length=4, max_length=4)
    picked_up_by: str = Field(min_length=2, max_length=150)


class RoomSummary(BaseModel):
    room_id: int | None
    room_name: str
    capacity: int | None
    waiting: int
    present: int
    picked_up: int
    full: bool


class EventSummary(BaseModel):
    event: EventOut
    rooms: list[RoomSummary]
    total_waiting: int
    total_present: int
    total_picked_up: int
    pending_pickup_after_close: int


# ── staff users ──
class StaffIn(_In):
    full_name: str = Field(min_length=3, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=72)
    role_code: str


class StaffPatch(_In):
    full_name: str | None = Field(default=None, min_length=3, max_length=150)
    role_code: str | None = None
    status: str | None = None
    new_password: str | None = Field(default=None, min_length=8, max_length=72)


class StaffOut(BaseModel):
    user_id: int
    full_name: str
    email: str
    role_code: str
    status: str
    last_login_at: datetime | None


class RoleOut(BaseModel):
    code: str
    name: str


class AuditOut(BaseModel):
    audit_id: int
    user_id: int | None
    action: str
    entity: str | None
    entity_id: int | None
    created_at: datetime
