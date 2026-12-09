"""Schemas identity/kids/audit e todas as tabelas.

Revision ID: 0001_init_schema
Revises:
"""
from alembic import op

from app.models import Base

revision = "0001_init_schema"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    for schema in ("identity", "kids", "audit"):
        op.execute(f"CREATE SCHEMA IF NOT EXISTS {schema}")
    # Snapshot do metadata no momento desta migration. Mudanças futuras = nova migration explícita.
    Base.metadata.create_all(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    Base.metadata.drop_all(op.get_bind())
    for schema in ("audit", "kids", "identity"):
        op.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
