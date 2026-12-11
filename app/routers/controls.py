from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.deps import get_current_user, require_role

router = APIRouter(prefix="/controls", tags=["controls"])


@router.get("", response_model=list[schemas.ControlOut])
def list_controls(
    type: str | None = None,
    status: str | None = None,
    risk_id: str | None = None,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    q = db.query(models.Control)
    if type:
        q = q.filter(models.Control.type == type)
    if status:
        q = q.filter(models.Control.status == status)
    if risk_id:
        q = q.filter(models.Control.risk_id == risk_id)
    return q.all()


@router.post("", response_model=schemas.ControlOut, status_code=201)
def create_control(
    payload: schemas.ControlCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_role("TI", "DIRECAO_FINANCEIRA", "AUDITOR")),
):
    if db.get(models.Control, payload.id):
        raise HTTPException(409, "Controlo já existe")
    if payload.type == "REGRA" and payload.status == "ATIVO":
        has_evidence = (
            db.query(models.Evidence)
            .filter(models.Evidence.control_id == payload.id)
            .count()
        )
        if not has_evidence:
            raise HTTPException(422, "Controlo do tipo REGRA sem Evidence não pode ficar ATIVO")
    c = models.Control(**payload.model_dump())
    db.add(c)
    db.add(models.AuditLog(actor=user.username, action="CREATE", entity="Control", entity_id=c.id))
    db.commit()
    db.refresh(c)
    return c


@router.get("/{control_id}", response_model=schemas.ControlOut)
def get_control(control_id: str, db: Session = Depends(get_db), _: models.User = Depends(get_current_user)):
    c = db.get(models.Control, control_id)
    if not c:
        raise HTTPException(404)
    return c


@router.get("/{control_id}/evidences", response_model=list[schemas.EvidenceOut])
def control_evidences(control_id: str, db: Session = Depends(get_db), _: models.User = Depends(get_current_user)):
    return db.query(models.Evidence).filter(models.Evidence.control_id == control_id).all()
