"""Registered external pipeline identities."""

from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from pipesentinel.identity.models import Workspace
from pipesentinel.platform.database.base import Base, Identified, Timestamped


class Pipeline(Identified, Timestamped, Base):
    __tablename__ = "pipelines"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "workspace_id"],
            ["app.workspaces.organization_id", "app.workspaces.id"],
            ondelete="RESTRICT",
        ),
        UniqueConstraint("organization_id", "workspace_id", "external_id"),
        UniqueConstraint("organization_id", "workspace_id", "slug"),
        UniqueConstraint("organization_id", "workspace_id", "id"),
        CheckConstraint(
            "btrim(name) <> '' AND btrim(external_id) <> ''", name="names_nonblank"
        ),
        CheckConstraint("slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name="slug_format"),
        CheckConstraint("pipeline_type IN ('data','ml')", name="pipeline_type"),
        Index(None, "organization_id", "workspace_id", "is_active"),
    )
    organization_id: Mapped[UUID]
    workspace_id: Mapped[UUID]
    external_id: Mapped[str] = mapped_column(String(255))
    name: Mapped[str] = mapped_column(String(150))
    slug: Mapped[str] = mapped_column(String(150))
    pipeline_type: Mapped[str] = mapped_column(String(20))
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(server_default=text("true"))
    workspace: Mapped[Workspace] = relationship(viewonly=True)
