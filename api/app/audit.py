from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog


def audit(db: AsyncSession, user_id: int | None, action: str, entity: str | None = None,
          entity_id: int | None = None, detail: dict | None = None) -> None:
    """Registra ação. NUNCA passe dado pessoal em `detail`."""
    db.add(AuditLog(user_id=user_id, action=action, entity=entity, entity_id=entity_id, detail=detail))
