"""Initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-04-21

"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "tenants",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("slug", sa.String(100), nullable=False, unique=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    op.create_table(
        "api_keys",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column("key_hash", sa.String(128), nullable=False, unique=True),
        sa.Column("prefix", sa.String(16), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("last_used_at", sa.DateTime(timezone=True)),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_api_keys_tenant_id", "api_keys", ["tenant_id"])

    crm_kind = sa.Enum("salesforce", "dynamics365", name="crmkind")
    crm_kind.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "crm_connections",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("kind", crm_kind, nullable=False),
        sa.Column("label", sa.String(120), nullable=False, server_default="default"),
        sa.Column("credentials_encrypted", sa.LargeBinary, nullable=False),
        sa.Column("field_mapping", sa.JSON, nullable=False, server_default="{}"),
        sa.Column("is_active", sa.Boolean, nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("tenant_id", "kind", "label"),
    )
    op.create_index("ix_crm_connections_tenant_id", "crm_connections", ["tenant_id"])

    validation_status = sa.Enum(
        "valid", "invalid", "not_found", "closed", "pending", name="validationstatus"
    )
    validation_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "companies",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("siret", sa.String(14), nullable=False),
        sa.Column("siren", sa.String(9), nullable=False),
        sa.Column("status", validation_status, nullable=False, server_default="pending"),
        sa.Column("legal_name", sa.String(255)),
        sa.Column("trade_name", sa.String(255)),
        sa.Column("naf_code", sa.String(16)),
        sa.Column("naf_label", sa.String(255)),
        sa.Column("active", sa.Boolean),
        sa.Column("postal_code", sa.String(16)),
        sa.Column("city", sa.String(120)),
        sa.Column("country", sa.String(80)),
        sa.Column("last_checked_at", sa.DateTime(timezone=True)),
        sa.Column("insee_raw", postgresql.JSONB),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("tenant_id", "siret", name="uq_company_tenant_siret"),
    )
    op.create_index("ix_companies_tenant_id", "companies", ["tenant_id"])
    op.create_index("ix_companies_siren", "companies", ["siren"])
    op.create_index("ix_company_status", "companies", ["tenant_id", "status"])

    sync_status = sa.Enum(
        "queued", "running", "success", "failed", "cancelled", name="syncjobstatus"
    )
    sync_status.create(op.get_bind(), checkfirst=True)

    op.create_table(
        "sync_jobs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False),
        sa.Column("connection_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("crm_connections.id", ondelete="CASCADE"), nullable=False),
        sa.Column("status", sync_status, nullable=False, server_default="queued"),
        sa.Column("started_at", sa.DateTime(timezone=True)),
        sa.Column("finished_at", sa.DateTime(timezone=True)),
        sa.Column("total", sa.Integer, nullable=False, server_default="0"),
        sa.Column("valid", sa.Integer, nullable=False, server_default="0"),
        sa.Column("invalid", sa.Integer, nullable=False, server_default="0"),
        sa.Column("not_found", sa.Integer, nullable=False, server_default="0"),
        sa.Column("closed", sa.Integer, nullable=False, server_default="0"),
        sa.Column("errors", sa.Integer, nullable=False, server_default="0"),
        sa.Column("last_error", sa.Text),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_sync_jobs_tenant_id", "sync_jobs", ["tenant_id"])
    op.create_index("ix_sync_jobs_status", "sync_jobs", ["status"])


def downgrade() -> None:
    op.drop_table("sync_jobs")
    op.drop_table("companies")
    op.drop_table("crm_connections")
    op.drop_table("api_keys")
    op.drop_table("tenants")
    for name in ("syncjobstatus", "validationstatus", "crmkind"):
        sa.Enum(name=name).drop(op.get_bind(), checkfirst=True)
