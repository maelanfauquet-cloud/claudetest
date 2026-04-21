"""Modèle de données multi-tenant.

Concepts :

- ``Tenant`` : organisation cliente du SaaS.
- ``ApiKey`` : clé d'API attachée à un tenant (auth machine-to-machine).
- ``CRMConnection`` : credentials chiffrés d'un CRM (Salesforce, Dynamics).
- ``Company`` : cache des résultats INSEE par SIRET pour un tenant.
- ``SyncJob`` : exécution de synchro CRM <-> INSEE, avec compteurs.
"""

from __future__ import annotations

import enum
from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID as PgUUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPkMixin


class CRMKind(str, enum.Enum):
    salesforce = "salesforce"
    dynamics365 = "dynamics365"


class ValidationStatus(str, enum.Enum):
    valid = "valid"
    invalid = "invalid"
    not_found = "not_found"
    closed = "closed"
    pending = "pending"


class SyncJobStatus(str, enum.Enum):
    queued = "queued"
    running = "running"
    success = "success"
    failed = "failed"
    cancelled = "cancelled"


# --- Tenant & API Key --------------------------------------------------


class Tenant(UUIDPkMixin, TimestampMixin, Base):
    __tablename__ = "tenants"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

    api_keys: Mapped[list[ApiKey]] = relationship(back_populates="tenant")
    connections: Mapped[list[CRMConnection]] = relationship(back_populates="tenant")


class ApiKey(UUIDPkMixin, TimestampMixin, Base):
    __tablename__ = "api_keys"

    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), index=True
    )
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    # On stocke un hash (sha256) pour ne jamais pouvoir relire la clé en clair.
    key_hash: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    prefix: Mapped[str] = mapped_column(String(16), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    tenant: Mapped[Tenant] = relationship(back_populates="api_keys")


# --- CRM ---------------------------------------------------------------


class CRMConnection(UUIDPkMixin, TimestampMixin, Base):
    __tablename__ = "crm_connections"
    __table_args__ = (UniqueConstraint("tenant_id", "kind", "label"),)

    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), index=True
    )
    kind: Mapped[CRMKind] = mapped_column(Enum(CRMKind), nullable=False)
    label: Mapped[str] = mapped_column(String(120), nullable=False, default="default")
    # Credentials chiffrés côté application (Fernet) avant persistance.
    credentials_encrypted: Mapped[bytes] = mapped_column(nullable=False)
    # Mapping champ CRM -> rôle logique (siret, status, checked_at, ...).
    field_mapping: Mapped[dict] = mapped_column(JSON, default=dict)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)

    tenant: Mapped[Tenant] = relationship(back_populates="connections")


# --- Données --------------------------------------------------------------


class Company(UUIDPkMixin, TimestampMixin, Base):
    """Cache tenant-scoped des résultats de validation INSEE."""

    __tablename__ = "companies"
    __table_args__ = (
        UniqueConstraint("tenant_id", "siret", name="uq_company_tenant_siret"),
        Index("ix_company_status", "tenant_id", "status"),
    )

    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), index=True
    )
    siret: Mapped[str] = mapped_column(String(14), nullable=False)
    siren: Mapped[str] = mapped_column(String(9), nullable=False, index=True)

    status: Mapped[ValidationStatus] = mapped_column(
        Enum(ValidationStatus), default=ValidationStatus.pending, nullable=False
    )
    legal_name: Mapped[str | None] = mapped_column(String(255))
    trade_name: Mapped[str | None] = mapped_column(String(255))
    naf_code: Mapped[str | None] = mapped_column(String(16))
    naf_label: Mapped[str | None] = mapped_column(String(255))
    active: Mapped[bool | None] = mapped_column(Boolean)

    postal_code: Mapped[str | None] = mapped_column(String(16))
    city: Mapped[str | None] = mapped_column(String(120))
    country: Mapped[str | None] = mapped_column(String(80))

    last_checked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    insee_raw: Mapped[dict | None] = mapped_column(JSONB)


# --- Sync jobs ---------------------------------------------------------


class SyncJob(UUIDPkMixin, TimestampMixin, Base):
    __tablename__ = "sync_jobs"

    tenant_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), index=True
    )
    connection_id: Mapped[UUID] = mapped_column(
        PgUUID(as_uuid=True), ForeignKey("crm_connections.id", ondelete="CASCADE")
    )
    status: Mapped[SyncJobStatus] = mapped_column(
        Enum(SyncJobStatus), default=SyncJobStatus.queued, nullable=False, index=True
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    total: Mapped[int] = mapped_column(Integer, default=0)
    valid: Mapped[int] = mapped_column(Integer, default=0)
    invalid: Mapped[int] = mapped_column(Integer, default=0)
    not_found: Mapped[int] = mapped_column(Integer, default=0)
    closed: Mapped[int] = mapped_column(Integer, default=0)
    errors: Mapped[int] = mapped_column(Integer, default=0)

    last_error: Mapped[str | None] = mapped_column(Text)
