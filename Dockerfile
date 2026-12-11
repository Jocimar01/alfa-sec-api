FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY alembic ./alembic
COPY alembic.ini .

ENV DATABASE_URL=sqlite:////data/alfa_sec.db
VOLUME ["/data"]

EXPOSE 8000
# Aplica as migrações Alembic (cria/atualiza o esquema com histórico versionado)
# antes de arrancar a aplicação; o seed corre depois, no lifespan do FastAPI.
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
