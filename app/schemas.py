"""Schémas d'entrée/sortie de l'API (Pydantic v2)."""

from __future__ import annotations

from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models import CRMKind, SyncJobStatus, ValidationStatus


class SiretValidateIn(BaseModel):
    siret: str = Field(min_length=9, max_length=32)
    skip_cache: bool = False


class SiretBatchIn(BaseModel):
    sirets: list[str] = Field(min_length=1, max_length=500)
    skip_cache: bool = False


class EstablishmentOut(BaseModel):
    siret: str
    siren: str
    nic: str
    active: bool
    legal_name: str | None
    trade_name: str | None
    naf_code: str | None
    legal_form: str | None
    address: str | None
    postal_code: str | None
    city: str | None
    country: str | None
    creation_date: date | None
    closure_date: date | None
    is_headquarters: bool


class ValidationOut(BaseModel):
    siret: str | None
    status: ValidationStatus
    checksum_ok: bool
    message: str | None = None
    establishment: EstablishmentOut | None = None


class BatchValidationOut(BaseModel):
    count: int
    results: list[ValidationOut]


# --- CRM connections --------------------------------------------------


class SalesforceCredentialsIn(BaseModel):
    instance_url: str
    access_token: str


class DynamicsCredentialsIn(BaseModel):
    tenant_id: str
    client_id: str
    client_secret: str
    resource_url: str


class CRMConnectionIn(BaseModel):
    kind: CRMKind
    label: str = "default"
    field_mapping: dict[str, str] = Field(default_factory=dict)
    salesforce: SalesforceCredentialsIn | None = None
    dynamics: DynamicsCredentialsIn | None = None


class CRMConnectionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    kind: CRMKind
    label: str
    is_active: bool
    field_mapping: dict[str, str]
    created_at: datetime


# --- Sync jobs --------------------------------------------------------


class SyncJobStartIn(BaseModel):
    connection_id: UUID


class SyncJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    connection_id: UUID
    status: SyncJobStatus
    total: int
    valid: int
    invalid: int
    not_found: int
    closed: int
    errors: int
    started_at: datetime | None
    finished_at: datetime | None
    last_error: str | None
