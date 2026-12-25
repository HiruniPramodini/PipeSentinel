"""Identity/organization records; role values do not enforce authorization."""

from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    Text,
    UniqueConstraint,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from pipesentinel.platform.database.base import Base, Identified, Timestamped


class Organization(Identified, Timestamped, Base):
    __tablename__ = "organizations"
    __table_args__ = (
        CheckConstraint("btrim(name) <> ''", name="name_nonblank"),
        CheckConstraint("slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name="slug_format"),
        CheckConstraint("status IN ('active','suspended','archived')", name="status"),
    )
    name: Mapped[str] = mapped_column(String(150))
    slug: Mapped[str] = mapped_column(String(100), unique=True)
    contact_email: Mapped[str | None] = mapped_column(String(254))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))


class User(Identified, Timestamped, Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("btrim(display_name) <> ''", name="display_name_nonblank"),
        CheckConstraint("status IN ('active','suspended','archived')", name="status"),
    )
    email: Mapped[str | None] = mapped_column(String(254))
    display_name: Mapped[str] = mapped_column(String(150))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))


class UserIdentity(Identified, Base):
    __tablename__ = "user_identities"
    __table_args__ = (
        UniqueConstraint("issuer", "subject"),
        CheckConstraint(
            "btrim(issuer) <> '' AND btrim(subject) <> ''", name="identity_nonblank"
        ),
        Index(None, "user_id"),
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("app.users.id", ondelete="RESTRICT")
    )
    issuer: Mapped[str] = mapped_column(Text)
    subject: Mapped[str] = mapped_column(String(255))
    user: Mapped[User] = relationship(viewonly=True)


class OrganizationMembership(Identified, Timestamped, Base):
    __tablename__ = "organization_memberships"
    __table_args__ = (
        UniqueConstraint("organization_id", "user_id"),
        UniqueConstraint("organization_id", "id"),
        CheckConstraint("role IN ('owner','admin','member')", name="role"),
        CheckConstraint("status IN ('active','suspended','revoked')", name="status"),
        Index(None, "user_id", "status"),
        Index(None, "organization_id", "status"),
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("app.organizations.id", ondelete="RESTRICT")
    )
    user_id: Mapped[UUID] = mapped_column(
        ForeignKey("app.users.id", ondelete="RESTRICT")
    )
    role: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    organization: Mapped[Organization] = relationship(viewonly=True)
    user: Mapped[User] = relationship(viewonly=True)


class OrganizationProvisioningRequest(Identified, Base):
    """Immutable receipt; proposed additive migration, not yet applied."""

    __tablename__ = "organization_provisioning_requests"
    __table_args__ = (
        UniqueConstraint(
            "creator_user_id", "request_key", name="uq_org_provisioning_actor_key"
        ),
        UniqueConstraint("organization_id", name="uq_org_provisioning_organization"),
        ForeignKeyConstraint(
            ["organization_id", "creator_user_id"],
            [
                "app.organization_memberships.organization_id",
                "app.organization_memberships.user_id",
            ],
            ondelete="RESTRICT",
            name="fk_org_provisioning_creator_membership",
        ),
        CheckConstraint("btrim(name) <> ''", name="name_nonblank"),
        CheckConstraint("slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name="slug_format"),
    )
    creator_user_id: Mapped[UUID] = mapped_column(
        ForeignKey(
            "app.users.id", ondelete="RESTRICT", name="fk_org_provisioning_creator_user"
        )
    )
    request_key: Mapped[UUID]
    name: Mapped[str] = mapped_column(String(150))
    slug: Mapped[str] = mapped_column(String(100))
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey(
            "app.organizations.id",
            ondelete="RESTRICT",
            name="fk_org_provisioning_organization",
        )
    )


class Workspace(Identified, Timestamped, Base):
    __tablename__ = "workspaces"
    __table_args__ = (
        UniqueConstraint("organization_id", "slug"),
        UniqueConstraint("organization_id", "id"),
        CheckConstraint("btrim(name) <> ''", name="name_nonblank"),
        CheckConstraint("slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name="slug_format"),
    )
    organization_id: Mapped[UUID] = mapped_column(
        ForeignKey("app.organizations.id", ondelete="RESTRICT")
    )
    name: Mapped[str] = mapped_column(String(100))
    slug: Mapped[str] = mapped_column(String(100))
    description: Mapped[str | None] = mapped_column(Text)
    is_active: Mapped[bool] = mapped_column(server_default=text("true"))
    organization: Mapped[Organization] = relationship(viewonly=True)


class WorkspaceMembership(Identified, Timestamped, Base):
    __tablename__ = "workspace_memberships"
    __table_args__ = (
        ForeignKeyConstraint(
            ["organization_id", "workspace_id"],
            ["app.workspaces.organization_id", "app.workspaces.id"],
            ondelete="RESTRICT",
        ),
        ForeignKeyConstraint(
            ["organization_id", "organization_membership_id"],
            [
                "app.organization_memberships.organization_id",
                "app.organization_memberships.id",
            ],
            ondelete="RESTRICT",
        ),
        UniqueConstraint("workspace_id", "organization_membership_id"),
        CheckConstraint("role IN ('operator','viewer')", name="role"),
        CheckConstraint("status IN ('active','revoked')", name="status"),
        Index(None, "organization_id", "organization_membership_id", "status"),
        Index(None, "organization_id", "workspace_id"),
    )
    organization_id: Mapped[UUID]
    workspace_id: Mapped[UUID]
    organization_membership_id: Mapped[UUID]
    role: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20), server_default=text("'active'"))
    workspace: Mapped[Workspace] = relationship(viewonly=True)
    organization_membership: Mapped[OrganizationMembership] = relationship(
        viewonly=True
    )
