"""Seed de permissões, papéis e menu (sem usuários).

Revision ID: 0002_seed_rbac_nav
Revises: 0001_init_schema
"""
from alembic import op

revision = "0002_seed_rbac_nav"
down_revision = "0001_init_schema"
branch_labels = None
depends_on = None

PERMISSIONS = {
    "ROOM_READ": "Ver salas",
    "ROOM_MANAGE": "Criar/editar salas",
    "EVENT_READ": "Ver cultos",
    "EVENT_MANAGE": "Abrir/fechar cultos",
    "ATTENDANCE_READ": "Ver painel de presença",
    "ATTENDANCE_WRITE": "Confirmar entrada e registrar retirada",
    "USER_READ": "Ver equipe",
    "USER_MANAGE": "Gerenciar equipe",
    "REPORT_READ": "Ver relatórios",
    "AUDIT_READ": "Ver trilha de auditoria",
    "GUARDIAN_SELF": "Gerenciar a própria família",
    "NAV_PANEL": "Menu: Painel ao vivo",
    "NAV_CHECKOUT": "Menu: Retirada",
    "NAV_EVENTS": "Menu: Cultos",
    "NAV_ROOMS": "Menu: Salas",
    "NAV_USERS": "Menu: Equipe",
    "NAV_REPORTS": "Menu: Relatórios",
    "NAV_AUDIT": "Menu: Auditoria",
    "NAV_FAMILY": "Menu: Minha família",
}
ROLES = {
    "SUPER_ADMIN": "Administrador",
    "COORDENADOR": "Coordenador",
    "OPERADOR": "Operador",
    "RESPONSAVEL": "Responsável",
}
_ALL = set(PERMISSIONS)
_FAMILY = {"GUARDIAN_SELF", "NAV_FAMILY"}
ROLE_PERMS = {
    "SUPER_ADMIN": _ALL - _FAMILY,
    "COORDENADOR": _ALL - _FAMILY - {"AUDIT_READ", "NAV_AUDIT"},
    "OPERADOR": {
        "ROOM_READ", "EVENT_READ", "EVENT_MANAGE", "ATTENDANCE_READ", "ATTENDANCE_WRITE",
        "NAV_PANEL", "NAV_CHECKOUT", "NAV_EVENTS",
    },
    "RESPONSAVEL": _FAMILY,
}
NAV = [
    ("painel", "Operação", "Painel ao vivo", "/painel", "Activity", "NAV_PANEL", 10),
    ("retirada", "Operação", "Retirada", "/retirada", "LogOut", "NAV_CHECKOUT", 20),
    ("cultos", "Operação", "Cultos", "/cultos", "CalendarDays", "NAV_EVENTS", 30),
    ("salas", "Administração", "Salas", "/salas", "DoorOpen", "NAV_ROOMS", 10),
    ("equipe", "Administração", "Equipe", "/equipe", "Users", "NAV_USERS", 20),
    ("relatorios", "Administração", "Relatórios", "/relatorios", "BarChart3", "NAV_REPORTS", 30),
    ("auditoria", "Administração", "Auditoria", "/auditoria", "ScrollText", "NAV_AUDIT", 40),
    ("familia", "Minha família", "Meus filhos", "/familia", "Baby", "NAV_FAMILY", 10),
    ("estou-aqui", "Minha família", "Estou na igreja", "/estou-aqui", "MapPin", "NAV_FAMILY", 20),
    ("autorizados", "Minha família", "Autorizados", "/autorizados", "UserCheck", "NAV_FAMILY", 30),
    ("privacidade", "Minha família", "Privacidade", "/privacidade", "ShieldCheck", "NAV_FAMILY", 40),
]


def _q(s: str) -> str:
    return "'" + s.replace("'", "''") + "'"


def upgrade() -> None:
    for code, desc in PERMISSIONS.items():
        op.execute(f"INSERT INTO identity.permission (code, description) VALUES ({_q(code)}, {_q(desc)})")
    for code, name in ROLES.items():
        op.execute(f"INSERT INTO identity.role (code, name) VALUES ({_q(code)}, {_q(name)})")
    for role, perms in ROLE_PERMS.items():
        for p in sorted(perms):
            op.execute(
                "INSERT INTO identity.role_permission (role_id, permission_id) "
                f"SELECT r.role_id, p.permission_id FROM identity.role r, identity.permission p "
                f"WHERE r.code = {_q(role)} AND p.code = {_q(p)}"
            )
    for key, group, label, path, icon, perm, order in NAV:
        op.execute(
            "INSERT INTO identity.nav_item (item_key, group_label, label, path, icon_name, "
            "min_permission_code, sort_order) VALUES "
            f"({_q(key)}, {_q(group)}, {_q(label)}, {_q(path)}, {_q(icon)}, {_q(perm)}, {order})"
        )


def downgrade() -> None:
    op.execute("DELETE FROM identity.nav_item")
    op.execute("DELETE FROM identity.role_permission")
    op.execute("DELETE FROM identity.role")
    op.execute("DELETE FROM identity.permission")
