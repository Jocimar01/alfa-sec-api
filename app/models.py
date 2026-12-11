from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import JSON, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Asset(Base):
    __tablename__ = "assets"

    id: Mapped[str] = mapped_column(String(10), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    usage: Mapped[str] = mapped_column(Text, default="")
    support: Mapped[str] = mapped_column(Text, default="")
    owner_role: Mapped[str] = mapped_column(String(30))
    technical_support_role: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    classification: Mapped[str] = mapped_column(String(20))
    confidentiality: Mapped[str] = mapped_column(String(10))
    integrity: Mapped[str] = mapped_column(String(10))
    availability: Mapped[str] = mapped_column(String(10))
    justification: Mapped[str] = mapped_column(Text, default="")
    doubts: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    risks: Mapped[list["Risk"]] = relationship(back_populates="asset")


class Risk(Base):
    __tablename__ = "risks"

    id: Mapped[str] = mapped_column(String(10), primary_key=True)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.id"))
    threat: Mapped[str] = mapped_column(Text)
    vulnerability: Mapped[str] = mapped_column(Text)
    consequence: Mapped[str] = mapped_column(Text)
    probability: Mapped[int] = mapped_column(Integer)
    impact: Mapped[int] = mapped_column(Integer)
    score: Mapped[int] = mapped_column(Integer)
    level: Mapped[str] = mapped_column(String(10))
    known_controls: Mapped[str] = mapped_column(Text, default="")
    residual_risk: Mapped[str] = mapped_column(Text, default="")
    priority: Mapped[int] = mapped_column(Integer, default=100)
    status: Mapped[str] = mapped_column(String(30), default="IDENTIFICADO")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    asset: Mapped["Asset"] = relationship(back_populates="risks")
    controls: Mapped[list["Control"]] = relationship(back_populates="risk")


class Control(Base):
    __tablename__ = "controls"

    id: Mapped[str] = mapped_column(String(10), primary_key=True)
    risk_id: Mapped[str] = mapped_column(ForeignKey("risks.id"))
    type: Mapped[str] = mapped_column(String(30))  # REGRA | MEDIDA_TECNICA | PROPOSTA
    description: Mapped[str] = mapped_column(Text)
    procedure_steps: Mapped[list[str]] = mapped_column(JSON, default=list)
    exception_handling: Mapped[str] = mapped_column(Text, default="")
    executes_role: Mapped[str] = mapped_column(String(30))
    approves_role: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    requires_second_approval: Mapped[bool] = mapped_column(default=False)
    status: Mapped[str] = mapped_column(String(30), default="PROPOSTO")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    risk: Mapped["Risk"] = relationship(back_populates="controls")
    evidences: Mapped[list["Evidence"]] = relationship(back_populates="control")


class Evidence(Base):
    __tablename__ = "evidences"

    id: Mapped[str] = mapped_column(String(10), primary_key=True)
    control_id: Mapped[str] = mapped_column(ForeignKey("controls.id"))
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(30), default="A_PRODUZIR")
    executed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    file_ref: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    validated_by_role: Mapped[Optional[str]] = mapped_column(String(30), nullable=True)
    limitation: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    control: Mapped["Control"] = relationship(back_populates="evidences")


class TrackingRecord(Base):
    __tablename__ = "tracking"

    id: Mapped[str] = mapped_column(String(10), primary_key=True)
    status: Mapped[str] = mapped_column(String(20), default="ABERTO")
    next_actions: Mapped[list[str]] = mapped_column(JSON, default=list)
    responsible: Mapped[str] = mapped_column(Text, default="")
    closure_condition: Mapped[str] = mapped_column(Text, default="")
    limitation: Mapped[str] = mapped_column(Text, default="")
    evidence_ids: Mapped[list[str]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)
    closed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    role: Mapped[str] = mapped_column(String(30))  # CONTABILIDADE | DIRECAO_FINANCEIRA | TI | AUDITOR


class AuditLog(Base):
    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    actor: Mapped[str] = mapped_column(String(60))
    action: Mapped[str] = mapped_column(String(30))
    entity: Mapped[str] = mapped_column(String(40))
    entity_id: Mapped[str] = mapped_column(String(20))
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    diff_json: Mapped[dict] = mapped_column(JSON, default=dict)
