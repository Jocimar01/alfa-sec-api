from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.deps import get_current_user, require_role
from app.services.scoring import compute_level, compute_score

router = APIRouter(prefix="/risks", tags=["risks"])


class PrioritizePayload(BaseModel):
    priority: int
    justification: str


@router.get("", response_model=list[schemas.RiskOut])
def list_risks(
    level: str | None = None,
    status: str | None = None,
    asset_id: str | None = None,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    q = db.query(models.Risk)
    if level:
        q = q.filter(models.Risk.level == level)
    if status:
        q = q.filter(models.Risk.status == status)
    if asset_id:
        q = q.filter(models.Risk.asset_id == asset_id)
    return q.order_by(models.Risk.priority, models.Risk.id).all()


@router.post("", response_model=schemas.RiskOut, status_code=201)
def create_risk(
    payload: schemas.RiskCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_role("TI", "DIRECAO_FINANCEIRA", "AUDITOR")),
):
    if db.get(models.Risk, payload.id):
        raise HTTPException(409, "Risco já existe")
    score = compute_score(payload.probability, payload.impact)
    risk = models.Risk(
        **payload.model_dump(),
        score=score,
        level=compute_level(score),
    )
    db.add(risk)
    db.add(models.AuditLog(actor=user.username, action="CREATE", entity="Risk", entity_id=risk.id))
    db.commit()
    db.refresh(risk)
    return risk


@router.get("/{risk_id}", response_model=schemas.RiskOut)
def get_risk(risk_id: str, db: Session = Depends(get_db), _: models.User = Depends(get_current_user)):
    r = db.get(models.Risk, risk_id)
    if not r:
        raise HTTPException(404)
    return r


@router.get("/{risk_id}/score")
def get_score(risk_id: str, db: Session = Depends(get_db), _: models.User = Depends(get_current_user)):
    r = db.get(models.Risk, risk_id)
    if not r:
        raise HTTPException(404)
    return {"id": r.id, "score": r.score, "level": r.level}


@router.post("/{risk_id}/prioritize", response_model=schemas.RiskOut)
def prioritize(
    risk_id: str,
    payload: PrioritizePayload,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_role("DIRECAO_FINANCEIRA", "AUDITOR")),
):
    r = db.get(models.Risk, risk_id)
    if not r:
        raise HTTPException(404)
    if not payload.justification.strip():
        raise HTTPException(422, "justification obrigatória")
    r.priority = payload.priority
    db.add(models.AuditLog(
        actor=user.username, action="PRIORITIZE", entity="Risk", entity_id=r.id,
        diff_json={"priority": r.priority, "justification": payload.justification},
    ))
    db.commit()
    db.refresh(r)
    return r


@router.get("/{risk_id}/controls", response_model=list[schemas.ControlOut])
def risk_controls(risk_id: str, db: Session = Depends(get_db), _: models.User = Depends(get_current_user)):
    return db.query(models.Control).filter(models.Control.risk_id == risk_id).all()
