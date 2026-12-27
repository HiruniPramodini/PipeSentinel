"""Prepared test-only activation; live execution requires separate owner approval.

Adds receipts and a constrained actor-row lock function, with no runtime grants.
Existing 0001 remains frozen. See proposed ADR 0011 before approving execution.
"""

import os

import sqlalchemy as sa
from alembic import op

revision = "0002_org_provisioning"
down_revision = "0001_foundation"
branch_labels = None
depends_on = None


def _confirmed_test_target() -> None:
    database, role = (
        op.get_bind().execute(sa.text("SELECT current_database(),current_user")).one()
    )
    if (
        database != "pipesentinel_test"
        or role != "pipesentinel_migrator"
        or os.environ.get("PIPESENTINEL_TEST_ALLOW_SCHEMA_CHANGES") != database
        or os.environ.get("PIPESENTINEL_TEST_ORGANIZATION_PROVISIONING_APPROVED")
        != database
    ):
        raise RuntimeError("Exact isolated organization-migration approval required")
    owner = (
        op.get_bind()
        .execute(
            sa.text(
                "SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname='app'"
            )
        )
        .scalar_one()
    )
    flags = (
        op.get_bind()
        .execute(
            sa.text(
                "SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls "
                "FROM pg_roles WHERE rolname=current_user"
            )
        )
        .scalar_one()
    )
    if owner != role or flags:
        raise RuntimeError("Restricted migrator/schema owner required")


def upgrade() -> None:
    if not op.get_context().as_sql:
        _confirmed_test_target()
    op.create_table(
        "organization_provisioning_requests",
        sa.Column("creator_user_id", sa.Uuid(), nullable=False),
        sa.Column("request_key", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("slug", sa.String(100), nullable=False),
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id", name="pk_organization_provisioning_requests"),
        sa.UniqueConstraint(
            "creator_user_id", "request_key", name="uq_org_provisioning_actor_key"
        ),
        sa.UniqueConstraint("organization_id", name="uq_org_provisioning_organization"),
        sa.CheckConstraint(
            "btrim(name) <> ''",
            name=op.f("ck_organization_provisioning_requests_name_nonblank"),
        ),
        sa.CheckConstraint(
            "slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'",
            name=op.f("ck_organization_provisioning_requests_slug_format"),
        ),
        sa.ForeignKeyConstraint(
            ["creator_user_id"],
            ["app.users.id"],
            ondelete="RESTRICT",
            name="fk_org_provisioning_creator_user",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["app.organizations.id"],
            ondelete="RESTRICT",
            name="fk_org_provisioning_organization",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "creator_user_id"],
            [
                "app.organization_memberships.organization_id",
                "app.organization_memberships.user_id",
            ],
            ondelete="RESTRICT",
            name="fk_org_provisioning_creator_membership",
        ),
        schema="app",
    )
    op.execute(
        "REVOKE ALL ON TABLE app.organization_provisioning_requests FROM PUBLIC, pipesentinel_app"
    )
    # Single fixed statement; no dynamic SQL or data mutation. The caller supplies
    # a UUID, not an SQL identifier. Owning role remains the restricted migrator.
    op.execute(
        """CREATE FUNCTION app.lock_provisioning_actor(actor_id uuid)
RETURNS TABLE (id uuid, status text)
LANGUAGE sql VOLATILE STRICT SECURITY DEFINER PARALLEL UNSAFE
SET search_path = pg_catalog, pg_temp
AS $function$
    SELECT u.id, u.status::pg_catalog.text
    FROM app.users AS u
    WHERE u.id = actor_id
    FOR UPDATE OF u
$function$"""
    )
    op.execute(
        "REVOKE ALL ON FUNCTION app.lock_provisioning_actor(uuid) FROM PUBLIC, pipesentinel_app"
    )


def downgrade() -> None:
    if op.get_context().as_sql:
        raise RuntimeError("Offline destructive downgrade refused")
    _confirmed_test_target()
    op.get_bind().execute(
        sa.text(
            "LOCK TABLE app.organization_provisioning_requests IN ACCESS EXCLUSIVE MODE"
        )
    )
    if (
        op.get_bind()
        .execute(
            sa.text(
                "SELECT EXISTS (SELECT 1 FROM app.organization_provisioning_requests LIMIT 1)"
            )
        )
        .scalar_one()
    ):
        raise RuntimeError("Nonempty organization receipts; downgrade refused")
    op.execute("DROP FUNCTION app.lock_provisioning_actor(uuid)")
    op.drop_table("organization_provisioning_requests", schema="app")
