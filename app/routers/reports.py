import csv
import io

from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app import models
from app.database import get_db
from app.deps import get_current_user, require_role

router = APIRouter(prefix="/reports", tags=["reports"])
audit_router = APIRouter(tags=["audit"])


def _build_rows(db: Session) -> list[dict]:
    rows: list[dict] = []
    for asset in db.query(models.Asset).order_by(models.Asset.id).all():
        for risk in asset.risks:
            if not risk.controls:
                rows.append({
                    "asset": asset.id, "risk": risk.id, "control": "", "evidence": "",
                    "evidence_status": "", "evidence_limitation": "",
                })
                continue
            for control in risk.controls:
                if not control.evidences:
                    rows.append({
                        "asset": asset.id, "risk": risk.id, "control": control.id, "evidence": "",
                        "evidence_status": "", "evidence_limitation": "",
                    })
                    continue
                for ev in control.evidences:
                    rows.append({
                        "asset": asset.id, "risk": risk.id, "control": control.id, "evidence": ev.id,
                        "evidence_status": ev.status, "evidence_limitation": ev.limitation,
                    })
    return rows


@router.get("/traceability")
def traceability(db: Session = Depends(get_db), _: models.User = Depends(get_current_user)):
    return _build_rows(db)


@router.get("/traceability.csv")
def traceability_csv(db: Session = Depends(get_db), _: models.User = Depends(get_current_user)):
    rows = _build_rows(db)
    buf = io.StringIO()
    fieldnames = list(rows[0].keys()) if rows else [
        "asset", "risk", "control", "evidence", "evidence_status", "evidence_limitation",
    ]
    writer = csv.DictWriter(buf, fieldnames=fieldnames)
    writer.writeheader()
    writer.writerows(rows)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="traceability.csv"'},
    )


@router.get("/consolidation")
def consolidation(db: Session = Depends(get_db), _: models.User = Depends(get_current_user)):
    """Rascunho estruturado para o T5. Não substitui o documento."""
    assets = db.query(models.Asset).order_by(models.Asset.id).all()
    risks = db.query(models.Risk).order_by(models.Risk.priority).all()
    controls = db.query(models.Control).order_by(models.Control.id).all()
    evidences = db.query(models.Evidence).order_by(models.Evidence.id).all()
    tracking = db.query(models.TrackingRecord).all()

    return {
        "2_ativos": [
            {"id": a.id, "name": a.name, "classification": a.classification,
             "owner_role": a.owner_role, "justification": a.justification}
            for a in assets
        ],
        "3_riscos": [
            {"id": r.id, "asset": r.asset_id, "level": r.level, "priority": r.priority,
             "residual_risk": r.residual_risk}
            for r in risks
        ],
        "4_controlos": [
            {"id": c.id, "risk": c.risk_id, "type": c.type, "status": c.status,
             "description": c.description}
            for c in controls
        ],
        "5_evidencias": [
            {"id": e.id, "control": e.control_id, "status": e.status,
             "limitation": e.limitation}
            for e in evidences
        ],
        "6_acompanhamento": [
            {"id": t.id, "status": t.status, "next_actions": t.next_actions,
             "responsible": t.responsible, "closure_condition": t.closure_condition}
            for t in tracking
        ],
    }


@audit_router.get("/audit-log")
def audit_log(db: Session = Depends(get_db), _: models.User = Depends(require_role("AUDITOR"))):
    rows = db.query(models.AuditLog).order_by(models.AuditLog.timestamp.desc()).all()
    return [
        {
            "id": r.id, "actor": r.actor, "action": r.action, "entity": r.entity,
            "entity_id": r.entity_id, "timestamp": r.timestamp, "diff": r.diff_json,
        }
        for r in rows
    ]
