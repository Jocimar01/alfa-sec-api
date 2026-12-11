from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.deps import get_current_user, require_role
from app.services.scoring import validate_evidence_transition

router = APIRouter(prefix="/evidences", tags=["evidences"])


@router.get("", response_model=list[schemas.EvidenceOut])
def list_evidences(
    status: str | None = None,
    control_id: str | None = None,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    q = db.query(models.Evidence)
    if status:
        q = q.filter(models.Evidence.status == status)
    if control_id:
        q = q.filter(models.Evidence.control_id == control_id)
    return q.all()


@router.post("", response_model=schemas.EvidenceOut, status_code=201)
def create_evidence(
    payload: schemas.EvidenceCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_role("TI", "CONTABILIDADE", "AUDITOR")),
):
    if db.get(models.Evidence, payload.id):
        raise HTTPException(409)
    e = models.Evidence(**payload.model_dump())
    db.add(e)
    db.add(models.AuditLog(actor=user.username, action="CREATE", entity="Evidence", entity_id=e.id))
    db.commit()
    db.refresh(e)
    return e


@router.get("/{evidence_id}", response_model=schemas.EvidenceOut)
def get_evidence(evidence_id: str, db: Session = Depends(get_db), _: models.User = Depends(get_current_user)):
    e = db.get(models.Evidence, evidence_id)
    if not e:
        raise HTTPException(404)
    return e


@router.post("/{evidence_id}/transition", response_model=schemas.EvidenceOut)
def transition_evidence(
    evidence_id: str,
    payload: schemas.EvidenceTransition,
    db: Session = Depends(get_db),
    user: models.User = Depends(get_current_user),
):
    e = db.get(models.Evidence, evidence_id)
    if not e:
        raise HTTPException(404)

    if payload.to_status == "VALIDADO" and user.role != "AUDITOR":
        raise HTTPException(403, "Apenas AUDITOR valida evidências")

    ok, err, code = validate_evidence_transition(e.status, payload.to_status, payload.model_dump())
    if not ok:
        raise HTTPException(code, err)

    e.status = payload.to_status
    if payload.executed_at:
        e.executed_at = payload.executed_at
    if payload.file_ref:
        e.file_ref = payload.file_ref
    if payload.validated_by_role:
        e.validated_by_role = payload.validated_by_role
    if payload.limitation is not None:
        e.limitation = payload.limitation

    db.add(models.AuditLog(
        actor=user.username, action="TRANSITION", entity="Evidence", entity_id=e.id,
        diff_json={"to": e.status},
    ))
    db.commit()
    db.refresh(e)
    return e


@router.delete("/{evidence_id}", status_code=204)
def delete_evidence(
    evidence_id: str,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_role("AUDITOR")),
):
    e = db.get(models.Evidence, evidence_id)
    if not e:
        raise HTTPException(404)
    db.delete(e)
    db.add(models.AuditLog(actor=user.username, action="DELETE", entity="Evidence", entity_id=evidence_id))
    db.commit()
