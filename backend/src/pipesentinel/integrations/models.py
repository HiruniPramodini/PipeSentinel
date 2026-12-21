"""Producer credential metadata and explicit pipeline grants."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKeyConstraint,
    Index,
    LargeBinary,
    SmallInteger,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from pipesentinel.identity.models import Workspace
from pipesentinel.platform.database.base import Base, Identified, Timestamped
from pipesentinel.registry.models import Pipeline


class ProducerCredential(Identified, Timestamped, Base):
    __tablename__ = "producer_credentials"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "workspace_id"],
            ["app.workspaces.organization_id", "app.workspaces.id"],
            ondelete="RESTRICT",
        ),
        UniqueConstraint("organization_id", "workspace_id", "id"),
        CheckConstraint(
            "btrim(name) <> '' AND btrim(public_key_id) <> ''", name="names_nonblank"
        ),
        CheckConstraint("octet_length(secret_verifier) > 0", name="verifier_nonempty"),
        CheckConstraint("verifier_version > 0", name="verifier_version"),
        CheckConstraint("expires_at > created_at", name="expiry"),
        CheckConstraint(
            "(status = 'active' AND revoked_at IS NULL) OR (status = 'revoked' AND revoked_at IS NOT NULL)",
            name="revocation",
        ),
        Index(None, "organization_id", "workspace_id", "status"),
    )
    organization_id: Mapped[UUID]
    workspace_id: Mapped[UUID]
    name: Mapped[str] = mapped_column(String(100))
    public_key_id: Mapped[str] = mapped_column(String(64), unique=True)
    # Deferred, raise-on-access prevents accidental SELECT of verifier material.
    # No custom repr/serializer includes mapped attributes. Verification is Phase 03.
    secret_verifier: Mapped[bytes] = mapped_column(
        LargeBinary, deferred=True, deferred_raiseload=True
    )
    verifier_version: Mapped[int] = mapped_column(SmallInteger)
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    workspace: Mapped[Workspace] = relationship(viewonly=True)


class ProducerCredentialScope(Identified, Timestamped, Base):
    __tablename__ = "producer_credential_scopes"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "workspace_id", "credential_id"],
            [
                "app.producer_credentials.organization_id",
                "app.producer_credentials.workspace_id",
                "app.producer_credentials.id",
            ],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "workspace_id", "pipeline_id"],
            [
                "app.pipelines.organization_id",
                "app.pipelines.workspace_id",
                "app.pipelines.id",
            ],
            ondelete="RESTRICT",
        ),
        UniqueConstraint("credential_id", "pipeline_id", "permission"),
        CheckConstraint("permission IN ('observations:write')", name="permission"),
        CheckConstraint("status IN ('active','revoked')", name="status"),
        Index(None, "organization_id", "workspace_id", "pipeline_id"),
    )
    organization_id: Mapped[UUID]
    workspace_id: Mapped[UUID]
    credential_id: Mapped[UUID]
    pipeline_id: Mapped[UUID]
    permission: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    credential: Mapped[ProducerCredential] = relationship(viewonly=True)
    pipeline: Mapped[Pipeline] = relationship(viewonly=True)
