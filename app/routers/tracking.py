from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.deps import get_current_user, require_role
from app.services.scoring import can_close_tracking

router = APIRouter(prefix="/tracking", tags=["tracking"])


@router.get("", response_model=list[schemas.TrackingOut])
def list_tracking(db: Session = Depends(get_db), _: models.User = Depends(get_current_user)):
    return db.query(models.TrackingRecord).all()


@router.post("", response_model=schemas.TrackingOut, status_code=201)
def create_tracking(
    payload: schemas.TrackingCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_role("AUDITOR", "DIRECAO_FINANCEIRA")),
):
    if db.get(models.TrackingRecord, payload.id):
        raise HTTPException(409)
    t = models.TrackingRecord(**payload.model_dump())
    db.add(t)
    db.commit()
    db.refresh(t)
    return t


@router.get("/{tracking_id}", response_model=schemas.TrackingOut)
def get_tracking(tracking_id: str, db: Session = Depends(get_db), _: models.User = Depends(get_current_user)):
    t = db.get(models.TrackingRecord, tracking_id)
    if not t:
        raise HTTPException(404)
    return t


@router.patch("/{tracking_id}", response_model=schemas.TrackingOut)
def update_tracking(
    tracking_id: str,
    payload: schemas.TrackingCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_role("AUDITOR", "DIRECAO_FINANCEIRA")),
):
    t = db.get(models.TrackingRecord, tracking_id)
    if not t:
        raise HTTPException(404)
    for k, v in payload.model_dump(exclude_unset=True, exclude={"id"}).items():
        setattr(t, k, v)
    db.commit()
    db.refresh(t)
    return t


@router.post("/{tracking_id}/close", response_model=schemas.TrackingOut)
def close_tracking(
    tracking_id: str,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_role("AUDITOR")),
):
    t = db.get(models.TrackingRecord, tracking_id)
    if not t:
        raise HTTPException(404)
    evidences = db.query(models.Evidence).filter(models.Evidence.id.in_(t.evidence_ids or [])).all()
    by_id = {e.id: {"status": e.status} for e in evidences}
    ok, pending = can_close_tracking(t.evidence_ids or [], by_id)
    if not ok:
        raise HTTPException(409, detail={"message": "O01 não pode ser encerrado", "pending_evidences": pending})
    t.status = "ENCERRADO"
    t.closed_at = datetime.now(timezone.utc)
    db.add(models.AuditLog(actor=user.username, action="CLOSE", entity="Tracking", entity_id=t.id))
    db.commit()
    db.refresh(t)
    return t
