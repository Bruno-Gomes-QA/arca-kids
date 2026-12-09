from sqlalchemy import text

from app.core.crypto import decrypt
from app.core.db import SessionLocal
from app.models import Child


async def _rooms(client, admin):
    """Garante salas padrão (idempotente)."""
    existing = {r["name"] for r in (await client.get("/api/rooms", headers=admin)).json()}
    for name, lo, hi, cap in [("T-Berçário", 0, 23, 1), ("T-Maternal", 24, 47, 5), ("T-Kids", 48, 143, 5)]:
        if name not in existing:
            r = await client.post("/api/rooms", headers=admin, json={
                "name": name, "min_age_months": lo, "max_age_months": hi, "capacity": cap})
            assert r.status_code == 201, r.text


async def _mk_event(client, op, name="Culto teste"):
    r = await client.post("/api/events", headers=op, json={"name": name})
    assert r.status_code == 201
    return r.json()


async def _child(client, hdr, name, birth):
    r = await client.post("/api/me/children", headers=hdr, json={"name": name, "birth_date": birth, "notes": "alergia a amendoim"})
    assert r.status_code == 201, r.text
    return r.json()


async def test_data_encrypted_at_rest(client, parent):
    hdr, _ = parent
    ch = await _child(client, hdr, "Joãozinho Secreto", "2022-05-10")
    async with SessionLocal() as db:
        raw = await db.scalar(text("SELECT name_enc || notes_enc FROM kids.child WHERE child_id=:i"), {"i": ch["child_id"]})
        assert "Joãozinho" not in raw and "amendoim" not in raw
        c = await db.get(Child, ch["child_id"])
        assert decrypt(c.name_enc) == "Joãozinho Secreto"


async def test_full_flow_checkin_checkout(client, admin, operator, parent):
    await _rooms(client, admin)
    hdr, _ = parent
    # criança de ~3 anos => Maternal
    from datetime import date
    y = date.today().year - 3
    ch = await _child(client, hdr, "Lia", f"{y}-01-01")
    ev = await _mk_event(client, operator)

    r = await client.post("/api/me/checkin", headers=hdr, json={"event_code": ev["checkin_code"], "child_ids": [ch["child_id"]]})
    assert r.status_code == 201, r.text
    att = r.json()[0]
    assert att["room_name"] == "T-Maternal" and att["status"] == "AGUARDANDO" and len(att["pickup_code"]) == 4

    # duplicado
    r = await client.post("/api/me/checkin", headers=hdr, json={"event_code": ev["checkin_code"], "child_ids": [ch["child_id"]]})
    assert r.status_code == 409

    # retirada antes de confirmar entrada: código não existe entre presentes
    r = await client.get(f"/api/events/{ev['event_id']}/lookup", params={"code": att["pickup_code"]}, headers=operator)
    assert r.status_code == 404

    r = await client.post(f"/api/attendance/{att['attendance_id']}/confirm", headers=operator)
    assert r.status_code == 200 and r.json()["status"] == "PRESENTE"
    assert r.json()["notes"] == "alergia a amendoim"

    r = await client.get(f"/api/events/{ev['event_id']}/lookup", params={"code": att["pickup_code"]}, headers=operator)
    assert r.status_code == 200
    allowed = r.json()["allowed_pickup_names"]
    assert "Paulo Pai" in allowed

    # código errado
    bad = "0000" if att["pickup_code"] != "0000" else "1111"
    r = await client.post(f"/api/attendance/{att['attendance_id']}/checkout", headers=operator,
                          json={"code": bad, "picked_up_by": "Paulo Pai"})
    assert r.status_code == 403
    # pessoa não autorizada
    r = await client.post(f"/api/attendance/{att['attendance_id']}/checkout", headers=operator,
                          json={"code": att["pickup_code"], "picked_up_by": "Estranho Qualquer"})
    assert r.status_code == 403
    # ok
    r = await client.post(f"/api/attendance/{att['attendance_id']}/checkout", headers=operator,
                          json={"code": att["pickup_code"], "picked_up_by": "paulo pai"})
    assert r.status_code == 200 and r.json()["status"] == "RETIRADO"
    # segunda retirada bloqueada
    r = await client.post(f"/api/attendance/{att['attendance_id']}/checkout", headers=operator,
                          json={"code": att["pickup_code"], "picked_up_by": "Paulo Pai"})
    assert r.status_code == 409

    s = (await client.get(f"/api/events/{ev['event_id']}/summary", headers=operator)).json()
    assert s["total_picked_up"] == 1 and s["total_present"] == 0
    csv = await client.get(f"/api/events/{ev['event_id']}/report.csv", headers=admin)
    assert csv.status_code == 200 and "Paulo" not in csv.text and "Lia" not in csv.text


async def test_authorized_pickup_can_checkout(client, admin, operator, parent):
    await _rooms(client, admin)
    hdr, _ = parent
    from datetime import date
    ch = await _child(client, hdr, "Pedro", f"{date.today().year - 6}-02-02")
    await client.post("/api/me/pickups", headers=hdr, json={"name": "Vovó Marta", "phone": "11999990000"})
    ev = await _mk_event(client, operator)
    att = (await client.post("/api/me/checkin", headers=hdr, json={"event_code": ev["checkin_code"], "child_ids": [ch["child_id"]]})).json()[0]
    await client.post(f"/api/attendance/{att['attendance_id']}/confirm", headers=operator)
    r = await client.post(f"/api/attendance/{att['attendance_id']}/checkout", headers=operator,
                          json={"code": att["pickup_code"], "picked_up_by": "Vovó Marta"})
    assert r.status_code == 200


async def test_room_full_falls_back_to_manual(client, admin, operator, parent):
    await _rooms(client, admin)  # T-Berçário capacidade 1
    hdr, _ = parent
    from datetime import date
    a = await _child(client, hdr, "Bebê A", f"{date.today().year}-01-01" if date.today().month > 1 else (date.today().replace(year=date.today().year - 1)).isoformat())
    b = await _child(client, hdr, "Bebê B", a["birth_date"])
    ev = await _mk_event(client, operator)
    r = await client.post("/api/me/checkin", headers=hdr, json={"event_code": ev["checkin_code"], "child_ids": [a["child_id"], b["child_id"]]})
    assert r.status_code == 201
    rooms = sorted(x["room_name"] or "" for x in r.json())
    assert rooms == ["", "T-Berçário"]  # um sem sala: operador decide
    waiting = [x for x in r.json() if x["room_name"] is None][0]
    # confirmar sem sala é bloqueado
    r = await client.post(f"/api/attendance/{waiting['attendance_id']}/confirm", headers=operator)
    assert r.status_code == 409
    # trocar para sala lotada é bloqueado; para Maternal ok
    ids = {x["name"]: x["room_id"] for x in (await client.get("/api/rooms", headers=admin)).json()}
    r = await client.post(f"/api/attendance/{waiting['attendance_id']}/room", headers=operator, json={"room_id": ids["T-Berçário"]})
    assert r.status_code == 409
    r = await client.post(f"/api/attendance/{waiting['attendance_id']}/room", headers=operator, json={"room_id": ids["T-Maternal"]})
    assert r.status_code == 200 and r.json()["room_name"] == "T-Maternal"


async def test_invalid_event_code_and_closed_event(client, operator, parent):
    hdr, _ = parent
    from datetime import date
    ch = await _child(client, hdr, "Zé", f"{date.today().year - 8}-03-03")
    r = await client.post("/api/me/checkin", headers=hdr, json={"event_code": "000000", "child_ids": [ch["child_id"]]})
    assert r.status_code == 404
    ev = await _mk_event(client, operator)
    assert (await client.post(f"/api/events/{ev['event_id']}/close", headers=operator)).status_code == 200
    r = await client.post("/api/me/checkin", headers=hdr, json={"event_code": ev["checkin_code"], "child_ids": [ch["child_id"]]})
    assert r.status_code == 404


async def test_parent_cannot_access_staff_or_other_children(client, parent, operator):
    hdr, _ = parent
    assert (await client.get("/api/rooms", headers=hdr)).status_code == 403
    assert (await client.get("/api/staff", headers=hdr)).status_code == 403
    assert (await client.get("/api/me/children", headers=operator)).status_code == 403
    # filho de outro responsável
    from datetime import date
    ch = await _child(client, hdr, "Do Pai A", f"{date.today().year - 5}-01-01")
    r2 = await client.post("/api/auth/register", json={"full_name": "Outro Pai", "email": "outro-pai@t.dev",
                           "phone": "11988887777", "password": "Senha@1234", "accept_terms": True})
    if r2.status_code == 409:
        r2 = await client.post("/api/auth/login", json={"email": "outro-pai@t.dev", "password": "Senha@1234"})
    h2 = {"Authorization": f"Bearer {r2.json()['access_token']}"}
    assert (await client.delete(f"/api/me/children/{ch['child_id']}", headers=h2)).status_code == 404
    assert (await client.put(f"/api/me/children/{ch['child_id']}", headers=h2,
                             json={"name": "Hack", "birth_date": "2020-01-01"})).status_code == 404


async def test_register_requires_consent_and_unique_email(client):
    base = {"full_name": "Sem Termo", "email": "semtermo@t.dev", "phone": "11911112222", "password": "Senha@1234"}
    assert (await client.post("/api/auth/register", json={**base, "accept_terms": False})).status_code == 422
    assert (await client.post("/api/auth/register", json={**base, "accept_terms": True})).status_code in (201, 409)
    assert (await client.post("/api/auth/register", json={**base, "accept_terms": True})).status_code == 409


async def test_login_errors_are_generic(client, parent):
    _, email = parent
    r1 = await client.post("/api/auth/login", json={"email": email, "password": "errada123"})
    r2 = await client.post("/api/auth/login", json={"email": "nao-existe@t.dev", "password": "errada123"})
    assert r1.status_code == r2.status_code == 401 and r1.json() == r2.json()


async def test_refresh_rotation_and_logout(client, parent):
    hdr, email = parent
    r = await client.post("/api/auth/login", json={"email": email, "password": "Senha@1234"})
    old_cookie = client.cookies.get("arca_refresh")
    assert old_cookie
    r = await client.post("/api/auth/refresh")
    assert r.status_code == 200
    # refresh antigo foi rotacionado => reuso falha
    client.cookies.clear()
    client.cookies.set("arca_refresh", old_cookie, path="/api/auth")
    assert (await client.post("/api/auth/refresh")).status_code == 401
    # logout invalida access
    token = r.json()["access_token"]
    h = {"Authorization": f"Bearer {token}"}
    assert (await client.get("/api/auth/me", headers=h)).status_code == 200
    assert (await client.post("/api/auth/logout", headers=h)).status_code == 204
    assert (await client.get("/api/auth/me", headers=h)).status_code == 401


async def test_lgpd_export_and_delete(client):
    r = await client.post("/api/auth/register", json={"full_name": "Dados Zero", "email": "lgpd@t.dev",
                          "phone": "11955554444", "password": "Senha@1234", "accept_terms": True})
    if r.status_code == 409:
        r = await client.post("/api/auth/login", json={"email": "lgpd@t.dev", "password": "Senha@1234"})
    h = {"Authorization": f"Bearer {r.json()['access_token']}"}
    await _child(client, h, "Filho Apagável", "2021-04-04")
    exp = (await client.get("/api/me/export", headers=h)).json()
    assert exp["responsavel"]["nome"] == "Dados Zero" and exp["criancas"][0]["name"] == "Filho Apagável"
    assert (await client.delete("/api/me", headers=h)).status_code == 204
    async with SessionLocal() as db:
        assert await db.scalar(text("SELECT count(*) FROM identity.user_account WHERE email='lgpd@t.dev'")) == 0
        names = [decrypt(n) for (n,) in (await db.execute(text("SELECT name_enc FROM kids.child"))).all()]
        assert "Filho Apagável" not in names


async def test_retention_purge(client, admin, operator, parent):
    from app.services.retention import purge_once
    await _rooms(client, admin)
    hdr, _ = parent
    from datetime import date
    ch = await _child(client, hdr, "Velho Registro", f"{date.today().year - 5}-01-01")
    ev = await _mk_event(client, operator)
    att = (await client.post("/api/me/checkin", headers=hdr, json={"event_code": ev["checkin_code"], "child_ids": [ch["child_id"]]})).json()[0]
    async with SessionLocal() as db:
        await db.execute(text("UPDATE kids.attendance SET requested_at = now() - interval '45 days' WHERE attendance_id=:i"),
                         {"i": att["attendance_id"]})
        await db.commit()
    assert await purge_once() >= 1
    async with SessionLocal() as db:
        assert await db.scalar(text("SELECT count(*) FROM kids.attendance WHERE attendance_id=:i"), {"i": att["attendance_id"]}) == 0


async def test_staff_management_rules(client, admin, coord):
    # coordenador só cria operador
    body = {"full_name": "Novo Operador", "email": "novo-op@t.dev", "password": "Senha@1234", "role_code": "OPERADOR"}
    r = await client.post("/api/staff", headers=coord, json=body)
    assert r.status_code in (201, 409)
    r = await client.post("/api/staff", headers=coord, json={**body, "email": "x-coord@t.dev", "role_code": "COORDENADOR"})
    assert r.status_code == 403
    r = await client.post("/api/staff", headers=admin, json={**body, "email": "x-coord@t.dev", "role_code": "COORDENADOR"})
    assert r.status_code in (201, 409)
    # coordenador não vê auditoria; admin vê
    assert (await client.get("/api/audit", headers=coord)).status_code == 403
    assert (await client.get("/api/audit", headers=admin)).status_code == 200


async def test_navigation_filtered_by_permission(client, operator, parent):
    nav_op = (await client.get("/api/navigation/tree", headers=operator)).json()
    keys = {i["key"] for g in nav_op["groups"] for i in g["items"]}
    assert "painel" in keys and "familia" not in keys and "equipe" not in keys
    nav_p = (await client.get("/api/navigation/tree", headers=parent[0])).json()
    keys = {i["key"] for g in nav_p["groups"] for i in g["items"]}
    assert keys == {"familia", "estou-aqui", "autorizados", "privacidade"}


