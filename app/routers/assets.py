from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app import models, schemas
from app.database import get_db
from app.deps import get_current_user, require_role

router = APIRouter(prefix="/assets", tags=["assets"])


@router.get("", response_model=list[schemas.AssetOut])
def list_assets(
    classification: str | None = None,
    owner_role: str | None = None,
    db: Session = Depends(get_db),
    _: models.User = Depends(get_current_user),
):
    q = db.query(models.Asset)
    if classification:
        q = q.filter(models.Asset.classification == classification)
    if owner_role:
        q = q.filter(models.Asset.owner_role == owner_role)
    return q.order_by(models.Asset.id).all()


@router.post("", response_model=schemas.AssetOut, status_code=201)
def create_asset(
    payload: schemas.AssetCreate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_role("TI", "DIRECAO_FINANCEIRA", "AUDITOR")),
):
    if db.get(models.Asset, payload.id):
        raise HTTPException(409, "Ativo já existe")
    asset = models.Asset(**payload.model_dump())
    db.add(asset)
    db.add(models.AuditLog(actor=user.username, action="CREATE", entity="Asset", entity_id=asset.id))
    db.commit()
    db.refresh(asset)
    return asset


@router.get("/{asset_id}", response_model=schemas.AssetOut)
def get_asset(asset_id: str, db: Session = Depends(get_db), _: models.User = Depends(get_current_user)):
    a = db.get(models.Asset, asset_id)
    if not a:
        raise HTTPException(404, "Ativo não encontrado")
    return a


@router.patch("/{asset_id}", response_model=schemas.AssetOut)
def update_asset(
    asset_id: str,
    payload: schemas.AssetUpdate,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_role("TI", "DIRECAO_FINANCEIRA", "AUDITOR")),
):
    a = db.get(models.Asset, asset_id)
    if not a:
        raise HTTPException(404)
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(a, k, v)
    db.add(models.AuditLog(actor=user.username, action="UPDATE", entity="Asset", entity_id=a.id))
    db.commit()
    db.refresh(a)
    return a


@router.delete("/{asset_id}", status_code=204)
def delete_asset(
    asset_id: str,
    db: Session = Depends(get_db),
    user: models.User = Depends(require_role("AUDITOR")),
):
    a = db.get(models.Asset, asset_id)
    if not a:
        raise HTTPException(404)
    db.delete(a)
    db.add(models.AuditLog(actor=user.username, action="DELETE", entity="Asset", entity_id=asset_id))
    db.commit()


@router.get("/{asset_id}/risks", response_model=list[schemas.RiskOut])
def asset_risks(asset_id: str, db: Session = Depends(get_db), _: models.User = Depends(get_current_user)):
    return db.query(models.Risk).filter(models.Risk.asset_id == asset_id).all()
