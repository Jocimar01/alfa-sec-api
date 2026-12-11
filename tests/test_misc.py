from app import models
from app.database import Base
from app.seed import seed_all
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


def test_audit_log_created_on_write_and_only_auditor_reads(client, ti, auditor):
    r = client.patch("/assets/A01", json={"doubts": "atualizado em teste"}, headers=ti)
    assert r.status_code == 200

    forbidden = client.get("/audit-log", headers=ti)
    assert forbidden.status_code == 403

    r2 = client.get("/audit-log", headers=auditor)
    assert r2.status_code == 200
    assert any(row["entity"] == "Asset" and row["entity_id"] == "A01" for row in r2.json())


def test_traceability_chain_a01_r01_c01_e01(client, auditor):
    r = client.get("/reports/traceability", headers=auditor)
    assert r.status_code == 200
    rows = r.json()
    assert any(
        row["asset"] == "A01" and row["risk"] == "R01" and row["control"] == "C01" and row["evidence"] == "E01"
        for row in rows
    )


def test_rbac_contabilidade_cannot_create_asset(client, contab):
    r = client.post(
        "/assets",
        json={
            "id": "A99", "name": "x", "owner_role": "TI", "classification": "INTERNA",
            "confidentiality": "BAIXA", "integrity": "BAIXA", "availability": "BAIXA",
        },
        headers=contab,
    )
    assert r.status_code == 403


def test_seed_idempotent(tmp_path):
    db_path = tmp_path / "idempotent.db"
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False}, future=True)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
    Base.metadata.create_all(engine)

    db = Session()
    seed_all(db)
    seed_all(db)  # correr duas vezes não deve duplicar
    count = db.query(models.Asset).count()
    db.close()
    engine.dispose()
    assert count == 5


def test_control_regra_sem_evidence_nao_pode_ficar_ativo(client, ti):
    r = client.post(
        "/controls",
        json={
            "id": "C09", "risk_id": "R01", "type": "REGRA", "description": "regra de teste sem evidência",
            "executes_role": "CONTABILIDADE", "approves_role": "DIRECAO_FINANCEIRA",
            "requires_second_approval": True, "status": "ATIVO",
        },
        headers=ti,
    )
    assert r.status_code == 422
