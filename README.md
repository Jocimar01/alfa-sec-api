# 🛡️ ALFA-Sec-API

**API REST para Gestão de Segurança da Informação, Risco e Conformidade (GRC)**, desenvolvida em Python com FastAPI, autenticação JWT e um Dashboard interativo para acompanhamento de ativos, riscos, controlos e evidências.

> 📚 Projeto desenvolvido no âmbito da UFCD **UC01488 — Gerir a Segurança da Informação e Criptografia**, do curso CET Técnico Especialista em Cibersegurança (IEFP).

---

## 📖 Descrição do Projeto

O **ALFA-Sec-API** simula o backend de um sistema de GRC (Governança, Risco e Conformidade) para uma organização fictícia, cobrindo todo o ciclo de vida da segurança da informação:

- 🗂️ **Gestão de Ativos** — identificação e classificação dos ativos de informação (A01–A05).
- ⚠️ **Análise de Risco** — avaliação de probabilidade × impacto para os riscos identificados (R01–R02).
- 📋 **Controlos e Políticas** — definição e aplicação de controlos de segurança (C01, C02, M01).
- ✅ **Evidências** — registo e validação do ciclo de vida das evidências de conformidade (E01–E03), com transições de estado controladas (`PRODUZIDO` → `VALIDADO`).
- 🔁 **Rastreabilidade** — cadeia completa Ativo → Risco → Controlo → Evidência, consultável via API e visualizada no Dashboard.
- 🔒 **Autenticação JWT** — acesso protegido por token (`HTTPBearer`), com RBAC (controlo de acesso baseado em papéis).
- 📊 **Dashboard interativo** — interface web (HTML + Tailwind + Alpine.js + Chart.js) que consome a API em tempo real: KPIs, gráfico de distribuição de risco, Kanban de controlos/evidências e acompanhamento de ocorrências (O01).

O projeto inclui uma **suite de 18 testes automatizados**, cobrindo autenticação, scoring de risco, rate limiting, regras de negócio das evidências e rastreabilidade.

---

## 🛠️ Tecnologias Utilizadas

| Categoria | Tecnologia |
|---|---|
| **Linguagem** | 🐍 Python 3.11+ |
| **Framework API** | ⚡ FastAPI |
| **Validação de dados** | 📐 Pydantic v2 |
| **ORM** | 🗃️ SQLAlchemy 2.x |
| **Migrações de BD** | 🔀 Alembic |
| **Base de dados** | 💾 SQLite |
| **Autenticação** | 🔑 JWT (JSON Web Token) via `HTTPBearer` |
| **Rate Limiting** | 🚦 SlowAPI |
| **Testes** | 🧪 Pytest (18 testes automatizados) |
| **Documentação interativa** | 📘 Swagger UI / OpenAPI |
| **Containerização** | 🐳 Docker & Docker Compose |
| **Frontend (Dashboard)** | 🎨 HTML5 · Tailwind CSS · Alpine.js · Chart.js |

---

## 🚀 Como Executar Localmente

### ✅ Pré-requisitos

- Python 3.11 ou superior
- `pip` (gestor de pacotes Python)
- Git

### 1️⃣ Clonar o repositório

```bash
git clone https://github.com/Jocimar01/alfa-sec-api.git
cd alfa-sec-api
```

### 2️⃣ Criar e ativar o ambiente virtual

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# Linux / macOS
source .venv/bin/activate
```

### 3️⃣ Instalar as dependências

```bash
pip install -r requirements.txt
```

### 4️⃣ Configurar as variáveis de ambiente

Copia o ficheiro de exemplo e ajusta os valores conforme necessário:

```bash
cp .env.example .env
```

### 5️⃣ Aplicar as migrações da base de dados (Alembic)

```bash
alembic upgrade head
```

### 6️⃣ Iniciar o servidor da API

```bash
uvicorn app.main:app --reload --port 8010
```

A API fica disponível em:
- 🌐 API: `http://127.0.0.1:8010`
- 📘 Documentação Swagger: `http://127.0.0.1:8010/docs`

### 7️⃣ Executar o Dashboard (frontend)

Num terminal separado, dentro da pasta do dashboard:

```bash
python -m http.server 8080
```

Depois abre no browser:
➡️ `http://localhost:8080/index.html`

> ⚙️ **Nota:** confirma que a constante `apiBase` no `index.html` aponta para o mesmo endereço/porta onde a API está a correr (ex.: `http://127.0.0.1:8010`).

### 8️⃣ Correr os testes automatizados

```bash
pytest -v
```

✅ Resultado esperado: **18 testes** a passar, cobrindo autenticação, scoring de risco, rate limiting, regras de evidências e rastreabilidade.

---

## 📂 Estrutura do Projeto

```
alfa-sec-api/
├── app/
│   ├── main.py              # Ponto de entrada da aplicação FastAPI
│   ├── deps.py               # Dependências: autenticação JWT (HTTPBearer) e RBAC
│   ├── models/                # Modelos SQLAlchemy (Ativos, Riscos, Controlos, Evidências...)
│   ├── schemas/                # Esquemas Pydantic (validação de entrada/saída)
│   ├── services/
│   │   └── scoring.py          # Lógica de cálculo de risco (probabilidade × impacto)
│   ├── routers/                # Endpoints da API (assets, risks, controls, evidences, auth...)
│   ├── security.py             # Geração e validação de tokens JWT
│   └── seed.py                  # Dados iniciais (seed) para ambiente de testes/demo
├── Alembic/
│   ├── versions/                # Scripts de migração da base de dados
│   └── env.py
├── tests/
│   ├── conftest.py              # Fixtures partilhadas pelos testes
│   ├── test_scoring.py           # Testes da lógica de risco
│   ├── test_evidences.py         # Testes das regras de transição de evidências
│   ├── test_rate_limit.py        # Testes do rate limiting
│   ├── test_tracking.py          # Testes da rastreabilidade A→R→C→E
│   └── test_misc.py
├── dashboard/
│   └── index.html                # Dashboard interativo (Tailwind + Alpine.js + Chart.js)
├── docker-compose.yml
├── Dockerfile
├── alembic.ini
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🔑 Autenticação

A API utiliza **JWT (JSON Web Token)** para proteger os endpoints:

1. Autentica-te via `POST /auth/login` com as tuas credenciais.
2. Recebes um `access_token` (JWT).
3. Usa esse token no cabeçalho `Authorization: Bearer <token>` para aceder aos endpoints protegidos.

No Swagger UI (`/docs`), basta clicar em **"Authorize"** e colar o token no campo disponível.

---

## 👨‍💻 Autor

**Jocimar Pedro**
Formando do Curso Técnico/a Especialista em Cibersegurança (IEFP)
Projeto desenvolvido no âmbito da UFCD UC01488.

🔗 [github.com/Jocimar01](https://github.com/Jocimar01)

---

## 📄 Licença

Projeto desenvolvido para fins académicos no âmbito da formação profissional IEFP.
