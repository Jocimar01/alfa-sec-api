import os
import tempfile

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_alfa.db")

from app import models  # noqa: E402,F401
from app.database import Base, get_db  # noqa: E402
from app.limiter import limiter  # noqa: E402
from app.main import app  # noqa: E402
from app.seed import seed_all  # noqa: E402


@pytest.fixture()
def client():
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    url = f"sqlite:///{path}"
    engine = create_engine(url, connect_args={"check_same_thread": False}, future=True)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    Base.metadata.create_all(engine)

    db = TestingSession()
    seed_all(db)
    db.close()

    def _override():
        s = TestingSession()
        try:
            yield s
        finally:
            s.close()

    app.dependency_overrides[get_db] = _override
    # O rate limit do /auth/login (5/minuto) usa armazenamento em memória que
    # sobrevive entre testes dentro do mesmo processo pytest; sem reset, os logins
    # das fixtures auditor/ti/contab/financeiro de testes anteriores acumulam-se e
    # um teste normal passa a ser bloqueado com 429 por um limite pensado para
    # produção, não para a suite de testes.
    limiter.reset()

    with TestClient(app) as c:
        yield c

    app.dependency_overrides.clear()
    engine.dispose()
    os.unlink(path)


def _token(client, username: str, password: str) -> str:
    r = client.post("/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


@pytest.fixture()
def auditor(client):
    return {"Authorization": f"Bearer {_token(client, 'auditor', 'auditor123')}"}


@pytest.fixture()
def ti(client):
    return {"Authorization": f"Bearer {_token(client, 'ti', 'ti123')}"}


@pytest.fixture()
def contab(client):
    return {"Authorization": f"Bearer {_token(client, 'contab', 'contab123')}"}


@pytest.fixture()
def financeiro(client):
    return {"Authorization": f"Bearer {_token(client, 'financeiro', 'fin123')}"}
