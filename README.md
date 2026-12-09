# Arca Kids+ 🚢🧡

Sistema simples de **check-in / check-out de crianças** para cultos, com foco em **LGPD**.
Projeto de Extensão — tecnologia a serviço de uma igreja.

![Painel ao vivo](docs/screenshots/08-painel-presentes.png)

**Equipe:** Camila Oliveira (108869) · Vitor Souza (107889) · Vinicius Gabriel (109886) · Bruno Menezes (108775) — Ciência da Computação, turma CDC.6NA.
Projeto desenvolvido para a Congregação Cristã no Brasil de São Lourenço da Serra.

## O problema

Nos cultos, a igreja precisa saber **quais crianças entraram, em que sala estão e quais já saíram** — e garantir que
cada criança só saia com o responsável (ou pessoa autorizada). Antes: papel e memória.

## Como funciona

1. **Responsável** se cadastra (aceitando o termo LGPD), cadastra os filhos e, se quiser, pessoas autorizadas a retirar.
2. **Equipe** (login) cria salas (faixa etária em meses + capacidade) e **abre o culto** → o sistema gera um **código de 6 dígitos** para a recepção.
3. **Check-in:** o pai digita o código do culto no celular (prova de presença) e escolhe os filhos. O sistema calcula a idade
   e **direciona para a sala certa** (a de menor ocupação com vaga). Se não houver sala, o operador escolhe manualmente.
   O pai recebe um **código de retirada de 4 dígitos**. A equipe **confirma a entrada** na sala.
4. **Check-out:** o operador digita o código, confere quem retira (responsável ou autorizado) e entrega a criança.

## LGPD (o que foi feito)

| Princípio | Implementação |
|---|---|
| Dado pessoal protegido | Nomes, telefone, nascimento e observações **criptografados em repouso** (AES-256-GCM, chave só em variável de ambiente). Busca por telefone via HMAC (índice cego). |
| Minimização | Sem CPF, endereço ou foto. Observação de saúde é opcional. |
| Retenção | Registros de presença **apagados automaticamente após 30 dias** (`RETENTION_DAYS`). |
| Consentimento (art. 14) | Aceite obrigatório no cadastro, versionado e registrado (`kids.consent_log`). |
| Direitos do titular | Tela **Privacidade**: exportar tudo (JSON) e **excluir tudo** (exclusão real, em cascata). |
| Auditoria | `audit.log` registra ação/entidade/id — **nunca dado pessoal**. Relatórios/CSV só têm contagens. |
| Controle de acesso | RBAC por permissão; responsável só vê os próprios filhos (404 para os de terceiros). |

> ⚠️ O termo é um **modelo**: revisar com a igreja/jurídico antes de uso real. O e-mail é o único dado em claro (é o login).

## Stack

- **API:** FastAPI + SQLAlchemy async + Alembic + PostgreSQL 16 (schemas `identity`, `kids`, `audit`), JWT access (15 min) + refresh rotativo em cookie httpOnly, bcrypt.
- **Web:** Nuxt 4 (SPA) + Tailwind + Pinia, Bun, PWA instalável, tema claro/escuro. Menu vem do banco (`identity.nav_item`), filtrado por permissão pela API.
- **Papéis:** `SUPER_ADMIN`, `COORDENADOR`, `OPERADOR`, `RESPONSAVEL`.

## Rodar com Docker

```bash
cp .env.example .env
# gere as chaves:
python -c "import os,base64;print('KIDS_ENCRYPTION_KEY='+base64.urlsafe_b64encode(os.urandom(32)).decode())" >> .env
python -c "import secrets;print('JWT_SECRET='+secrets.token_hex(32))" >> .env
docker compose up --build
docker compose exec api python -m app.seed     # dados de DEMONSTRAÇÃO (fictícios)
```

Abra http://localhost:3000 — API/Swagger em http://localhost:8000/api/docs.

Usuários demo (senha `Arca@2026demo`): `admin@arcakids.demo`, `coord@arcakids.demo`, `operador@arcakids.demo`.
Pais se cadastram pela própria tela.

> Em produção: `COOKIE_SECURE=true`, HTTPS, chaves fortes guardadas em cofre, e SMTP no fluxo "esqueci a senha"
> (hoje, em dev, o link de redefinição é escrito no log da API).

## Desenvolvimento

```bash
# API (Python 3.11+)
cd api && uv venv && uv pip install -e ".[dev]"
alembic upgrade head && python -m app.seed && uvicorn app.main:app --reload

# Testes (precisam de um Postgres; ex.: docker run -p 55432:5432 -e POSTGRES_USER=arca -e POSTGRES_PASSWORD=arca -e POSTGRES_DB=arca_test postgres:16-alpine)
pytest        # 17 testes: criptografia em repouso, fluxo check-in/out, RBAC, LGPD, retenção…

# Web (Bun + Node >= 22)
cd web && bun install && NUXT_API_URL=http://localhost:8000 bun run dev
bun run typecheck
```

## Estrutura

```
api/    FastAPI (app/routers, app/services, app/models.py, alembic/)
web/    Nuxt 4 (app/pages, app/components/{ui,core}, app/stores)
brand/  Logo (SVG/PNG) e identidade visual
docs/   Capturas de tela
```

## Identidade visual

Azul-céu `#4F9DF7` · Amarelo-sol `#FFC93C` · Coral `#FF7A6B` · Menta `#3DCB8C` · Creme `#FFF9EF` · fonte Nunito.
Logo: uma arca com três bichinhos espiando e um “+” como sol (`brand/`).

## Decisões / limites desta versão

- Um responsável por criança (o outro responsável entra como “autorizado”).
- Sem etiqueta impressa, sem push/WhatsApp, sem geolocalização (a prova de presença é o código do culto).
- Migração inicial usa o `metadata` dos modelos (snapshot); mudanças futuras devem ser migrations explícitas.
