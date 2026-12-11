from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, Field, model_validator

FORBIDDEN_FIELDS = {"password", "secret", "token", "api_key", "private_key", "chave", "senha"}
FORBIDDEN_CONTENT = "-----BEGIN"


class StrictBase(BaseModel):
    model_config = ConfigDict(extra="forbid", from_attributes=True)

    @model_validator(mode="before")
    @classmethod
    def _reject_forbidden(cls, data):
        if isinstance(data, dict):
            for k, v in data.items():
                if str(k).lower() in FORBIDDEN_FIELDS:
                    raise ValueError(f"campo proibido: {k}")
                if isinstance(v, str) and FORBIDDEN_CONTENT in v:
                    raise ValueError("conteúdo de chave privada detetado")
        return data


# ---------- Assets ----------
class AssetCreate(StrictBase):
    id: str = Field(..., pattern=r"^A\d{2}$")
    name: str
    description: str = ""
    usage: str = ""
    support: str = ""
    owner_role: str
    technical_support_role: Optional[str] = None
    classification: str = Field(..., pattern=r"^(PUBLICA|INTERNA|CONFIDENCIAL)$")
    confidentiality: str
    integrity: str
    availability: str
    justification: str = ""
    doubts: str = ""


class AssetUpdate(StrictBase):
    name: Optional[str] = None
    description: Optional[str] = None
    usage: Optional[str] = None
    support: Optional[str] = None
    owner_role: Optional[str] = None
    technical_support_role: Optional[str] = None
    classification: Optional[str] = None
    confidentiality: Optional[str] = None
    integrity: Optional[str] = None
    availability: Optional[str] = None
    justification: Optional[str] = None
    doubts: Optional[str] = None


class AssetOut(StrictBase):
    id: str
    name: str
    description: str
    usage: str
    support: str
    owner_role: str
    technical_support_role: Optional[str]
    classification: str
    confidentiality: str
    integrity: str
    availability: str
    justification: str
    doubts: str
    created_at: datetime
    updated_at: datetime


# ---------- Risks ----------
class RiskCreate(StrictBase):
    id: str = Field(..., pattern=r"^R\d{2}$")
    asset_id: str
    threat: str
    vulnerability: str
    consequence: str
    probability: int = Field(..., ge=1, le=3)
    impact: int = Field(..., ge=1, le=3)
    known_controls: str = ""
    residual_risk: str = ""
    priority: int = 100
    status: str = "IDENTIFICADO"


class RiskOut(StrictBase):
    id: str
    asset_id: str
    threat: str
    vulnerability: str
    consequence: str
    probability: int
    impact: int
    score: int
    level: str
    known_controls: str
    residual_risk: str
    priority: int
    status: str


# ---------- Controls ----------
class ControlCreate(StrictBase):
    id: str = Field(..., pattern=r"^(C\d{2}|M\d{2})$")
    risk_id: str
    type: str = Field(..., pattern=r"^(REGRA|MEDIDA_TECNICA|PROPOSTA)$")
    description: str
    procedure_steps: list[str] = []
    exception_handling: str = ""
    executes_role: str
    approves_role: Optional[str] = None
    requires_second_approval: bool = False
    status: str = "PROPOSTO"

    @model_validator(mode="after")
    def _check_approval(self):
        if self.requires_second_approval and not self.approves_role:
            raise ValueError("approves_role é obrigatório quando requires_second_approval=true")
        return self


class ControlOut(StrictBase):
    id: str
    risk_id: str
    type: str
    description: str
    procedure_steps: list[str]
    exception_handling: str
    executes_role: str
    approves_role: Optional[str]
    requires_second_approval: bool
    status: str


# ---------- Evidences ----------
class EvidenceCreate(StrictBase):
    id: str = Field(..., pattern=r"^E\d{2}$")
    control_id: str
    description: str
    status: str = "A_PRODUZIR"
    limitation: str = ""


class EvidenceTransition(StrictBase):
    to_status: str = Field(..., pattern=r"^(A_PRODUZIR|NAO_EXECUTADO|PRODUZIDO|VALIDADO)$")
    executed_at: Optional[datetime] = None
    file_ref: Optional[str] = None
    validated_by_role: Optional[str] = None
    limitation: Optional[str] = None


class EvidenceOut(StrictBase):
    id: str
    control_id: str
    description: str
    status: str
    executed_at: Optional[datetime]
    file_ref: Optional[str]
    validated_by_role: Optional[str]
    limitation: str


# ---------- Tracking ----------
class TrackingCreate(StrictBase):
    id: str
    status: str = "ABERTO"
    next_actions: list[str] = []
    responsible: str = ""
    closure_condition: str = ""
    limitation: str = ""
    evidence_ids: list[str] = []


class TrackingOut(StrictBase):
    id: str
    status: str
    next_actions: list[str]
    responsible: str
    closure_condition: str
    limitation: str
    evidence_ids: list[str]
    closed_at: Optional[datetime]


# ---------- Auth ----------
class Token(StrictBase):
    access_token: str
    token_type: str = "bearer"


class LoginRequest(BaseModel):
    username: str
    password: str
