# ALFA-Sec-API

API REST da UC01488 — Gerir a segurança da informação e criptografia.
Projeto pedagógico da ALFA Manufacturing, Lda. Modela ativos, riscos, controlos, evidências e o registo O01 do processo de pagamentos a fornecedores, de acordo com as fichas T1–T4.

## Stack

FastAPI + SQLAlchemy 2.x + Pydantic v2 + SQLite (dev) + JWT (OAuth2 password flow) + bcrypt.

## Arranque local

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Antes do primeiro arranque, aplica as migrações (ver secção Migrações abaixo):

```bash
alembic upgrade head
```

Depois:

```bash
uvicorn app.main:app --reload
```

Abrir `http://127.0.0.1:8000/docs` (Swagger) ou `/redoc`.
No arranque, a aplicação garante o esquema (rede de segurança via `create_all`, que não substitui o Alembic — ver Migrações) e corre o seed idempotente com a base fechada do projeto.

## Docker

```bash
docker compose up --build
```

## Utilizadores de teste (apenas em dev — nunca em produção)

| Utilizador   | Password     | Role               |
|--------------|--------------|--------------------|
| contab       | contab123    | CONTABILIDADE      |
| financeiro   | fin123       | DIRECAO_FINANCEIRA |
| ti           | ti123        | TI                 |
| auditor      | auditor123   | AUDITOR (formador) |

## Fluxo mínimo

```bash
# login
curl -X POST http://127.0.0.1:8000/auth/login \
  -H "Content-Type: application/json" \
  -d '{"username":"auditor","password":"auditor123"}'

# rastreabilidade A->R->C->E
curl -H "Authorization: Bearer <TOKEN>" http://127.0.0.1:8000/reports/traceability

# tentar fechar O01 (dá 409: E01/E02/E03 ainda não estão VALIDADO)
curl -X POST -H "Authorization: Bearer <TOKEN>" http://127.0.0.1:8000/tracking/O01/close
```

## Testes

```bash
pip install -r requirements.txt
pytest -q
```

18 testes, todos a passar (ver `tests/`). Cobrem: cálculo de score/nível, prioridade ALTO antes de MEDIO, `requires_second_approval` sem `approves_role` (422), transições de evidência inválidas (409), `E02` sem `executed_at`/`file_ref` (422), apenas AUDITOR valida evidências (403 para outros) e lê o audit log (403 para outros), encerramento de O01 bloqueado (409 com lista) e permitido após validação, controlo REGRA sem evidência não pode ficar ATIVO (422), rejeição de campos proibidos e de conteúdo "-----BEGIN", AuditLog criado em escrita, rastreabilidade A01→R01→C01→E01, RBAC (CONTABILIDADE não cria Asset), seed idempotente, e rate limiting do login (6ª tentativa num minuto → 429).

> Nota: o `client` de teste chama `limiter.reset()` antes de cada teste (ver `tests/conftest.py`), porque o rate limiter do login usa armazenamento em memória partilhado por todo o processo — sem o reset, os logins das fixtures `auditor`/`ti`/`contab`/`financeiro` de testes anteriores acumulavam-se e bloqueavam testes seguintes com 429.

## Migrações

Alembic está configurado (`alembic/`, `alembic.ini`) e `alembic/env.py` lê o `DATABASE_URL` real da aplicação (via `app.config.settings`), por isso dev, testes e produção usam sempre a mesma fonte de verdade para o esquema — nunca o valor estático de `alembic.ini`.

```bash
# aplicar todas as migrações pendentes (primeira vez ou após git pull)
alembic upgrade head

# depois de alterar app/models.py, gerar a próxima migração automaticamente
alembic revision --autogenerate -m "descrição da alteração"
alembic upgrade head
```

A migração inicial (`alembic/versions/edd3a8005b5f_initial_schema.py`) cria as sete tabelas do domínio (`assets`, `risks`, `controls`, `evidences`, `tracking`, `users`, `audit_log`). O `Dockerfile` corre `alembic upgrade head` automaticamente antes de arrancar o `uvicorn`.

`app/database.py:init_db()` mantém `Base.metadata.create_all()` só como rede de segurança (ex.: para os testes criarem rapidamente uma base de dados temporária sem passar pelo Alembic) — nunca altera uma tabela que o Alembic já criou, por isso os dois mecanismos não entram em conflito.

## Regras de negócio implementadas

- `score = probability × impact`; nível BAIXO (1–2) / MEDIO (3–4) / ALTO (6–9).
- Prioridade: ALTO antes de MEDIO; dentro do mesmo nível, a ordem vem do campo `priority` (R01 antes de R02, conforme a base fechada); alterar a prioridade manualmente exige `justification` (senão 422).
- `requires_second_approval=true` sem `approves_role` → 422.
- Transições de evidência validadas por `validate_evidence_transition`, que devolve o código HTTP certo: **409** para uma transição de estado na ordem errada (ex.: saltar PRODUZIDO e ir direto a VALIDADO), **422** para dados em falta numa transição que é, em si, permitida (ex.: PRODUZIDO sem `executed_at`/`file_ref`).
- Só AUDITOR valida Evidence (`VALIDADO`) e só AUDITOR fecha O01 e lê `/audit-log`.
- O01 só fecha (`ENCERRADO`) quando todas as evidências referenciadas estão `VALIDADO`; caso contrário 409 com a lista do que falta.
- Controlo do tipo REGRA não pode ser criado já `ATIVO` sem ter pelo menos uma Evidence associada (422).
- Campos proibidos (`password`, `secret`, `token`, `api_key`, `private_key`, `chave`, `senha`) e conteúdo com `-----BEGIN` são rejeitados em qualquer payload de escrita (422).
- Cada escrita relevante gera um `AuditLog` (actor, timestamp, entidade, id, diff sem segredos).
- O seed reflete o estado real do processo: **E02 (evidência da medida técnica M01) começa `NAO_EXECUTADO`**, com a limitação "Não executado — depende da demonstração de 17/11" — a API nunca inventa que o ensaio de cifra foi feito.
- `POST /auth/login` está limitado a **5 tentativas por minuto por IP** (`slowapi`, ver `app/limiter.py`) — protege contra brute-force; excedido devolve 429.
- CORS restrito aos métodos e cabeçalhos que a API realmente usa (`GET, POST, PATCH, DELETE`; `Authorization, Content-Type`) — nunca `allow_methods=["*"]`/`allow_headers=["*"]` — e às origens definidas em `CORS_ORIGINS`.
- Datas (`created_at`, `updated_at`, `executed_at`, `closed_at`, `timestamp`, `exp` do JWT) são timezone-aware (`datetime.now(timezone.utc)`, colunas `DateTime(timezone=True)`) — sem o `datetime.utcnow()` já depreciado no Python.

## O que a API NÃO faz

- Não substitui as fichas T1–T4 nem o Trabalho 5 — é um suporte de rastreabilidade para a consolidação, não a análise em si.
- Não valida criptografia real (M01/E02 continuam por executar; a API só regista o estado).
- Não gere nem guarda segredos — usa `file_ref` (uma referência/caminho, nunca o conteúdo).
- Não inventa resultados: uma evidência só passa a `PRODUZIDO` com `executed_at` e `file_ref` reais fornecidos por quem a regista.

## Limitações conhecidas e próximos passos

- **SQLite em dev**; produção deveria usar PostgreSQL. O Alembic já está configurado e funciona com qualquer `DATABASE_URL` (basta apontar `app/config.py`/`.env` para Postgres e correr `alembic upgrade head`), mas as migrações aqui geradas (`alembic/versions/`) foram autogeradas e testadas só contra SQLite — revê o SQL gerado antes de aplicar contra Postgres pela primeira vez.
- O rate limit do login (5/min) usa armazenamento em memória do processo (`slowapi` sem backend configurado) — com mais de um worker/réplica, cada processo tem o seu próprio contador; para produção com múltiplas réplicas, configurar o `Limiter` com um `storage_uri` partilhado (ex. Redis).
- CORS está restrito a `GET/POST/PATCH/DELETE` e aos cabeçalhos `Authorization`/`Content-Type`, mas continua a aceitar qualquer origem listada em `CORS_ORIGINS` sem outra validação (ex. por tenant) — suficiente para esta entrega, a rever se a API vier a servir mais do que um cliente de confiança.
- Sem storage real de anexos — `file_ref` é só uma string; um sistema real precisaria de um backend de armazenamento (ex. S3/MinIO) com URLs assinadas.
- `AuditLog` cobre as rotas de escrita principais (create/update/delete/transition/prioritize/close), mas não é interceptado de forma genérica em todos os endpoints — alargar isso exigiria um middleware dedicado.
