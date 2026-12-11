from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings

connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=connect_args, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Garante que o esquema existe.

    Com Alembic configurado (ver alembic/), o caminho normal é correr
    `alembic upgrade head` antes de arrancar a aplicação — é isso que dá
    histórico de migrações versionado. `create_all` fica só como rede de
    segurança para um arranque rápido em dev/testes sem passar pelo Alembic
    (ex.: testes que criam uma base de dados temporária); não tem efeito
    sobre tabelas que o Alembic já geriu, porque `create_all` nunca altera
    uma tabela existente.
    """
    from app import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
