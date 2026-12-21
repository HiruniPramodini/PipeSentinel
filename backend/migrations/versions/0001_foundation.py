"""Initial nine-table foundation, frozen from reviewed ORM metadata.

No runtime domain access is granted before Phase 03. Existing schema/roles are
bootstrap responsibilities. Offline SQL must be reviewed before execution.
"""

import os

import sqlalchemy as sa
from alembic import op

from pipesentinel.platform.database.safety import is_test_database

revision = "0001_foundation"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Frozen dependency-ordered operations; reviewed against database-design.md.
    op.create_table(
        "organizations",
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("contact_email", sa.String(length=254), nullable=True),
        sa.Column(
            "status",
            sa.String(length=20),
            server_default=sa.text("'active'"),
            nullable=False,
        ),
        sa.Column(
            "id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "btrim(name) <> ''", name=op.f("ck_organizations_name_nonblank")
        ),
        sa.CheckConstraint(
            "slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'",
            name=op.f("ck_organizations_slug_format"),
        ),
        sa.CheckConstraint(
            "status IN ('active','suspended','archived')",
            name=op.f("ck_organizations_status"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_organizations")),
        sa.UniqueConstraint("slug", name=op.f("uq_organizations_slug")),
        schema="app",
    )
    op.create_table(
        "users",
        sa.Column("email", sa.String(length=254), nullable=True),
        sa.Column("display_name", sa.String(length=150), nullable=False),
        sa.Column(
            "status",
            sa.String(length=20),
            server_default=sa.text("'active'"),
            nullable=False,
        ),
        sa.Column(
            "id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "btrim(display_name) <> ''", name=op.f("ck_users_display_name_nonblank")
        ),
        sa.CheckConstraint(
            "status IN ('active','suspended','archived')", name=op.f("ck_users_status")
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        schema="app",
    )
    op.create_table(
        "organization_memberships",
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column(
            "status",
            sa.String(length=20),
            server_default=sa.text("'active'"),
            nullable=False,
        ),
        sa.Column(
            "id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "role IN ('owner','admin','member')",
            name=op.f("ck_organization_memberships_role"),
        ),
        sa.CheckConstraint(
            "status IN ('active','suspended','revoked')",
            name=op.f("ck_organization_memberships_status"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["app.organizations.id"],
            name=op.f("fk_organization_memberships_organization_id_organizations"),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["app.users.id"],
            name=op.f("fk_organization_memberships_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_organization_memberships")),
        sa.UniqueConstraint(
            "organization_id",
            "id",
            name=op.f("uq_organization_memberships_organization_id_id"),
        ),
        sa.UniqueConstraint(
            "organization_id",
            "user_id",
            name=op.f("uq_organization_memberships_organization_id_user_id"),
        ),
        schema="app",
    )
    op.create_index(
        op.f("ix_organization_memberships_organization_id_status"),
        "organization_memberships",
        ["organization_id", "status"],
        unique=False,
        schema="app",
    )
    op.create_index(
        op.f("ix_organization_memberships_user_id_status"),
        "organization_memberships",
        ["user_id", "status"],
        unique=False,
        schema="app",
    )
    op.create_table(
        "user_identities",
        sa.Column("user_id", sa.UUID(), nullable=False),
        sa.Column("issuer", sa.Text(), nullable=False),
        sa.Column("subject", sa.String(length=255), nullable=False),
        sa.Column(
            "id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "btrim(issuer) <> '' AND btrim(subject) <> ''",
            name=op.f("ck_user_identities_identity_nonblank"),
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["app.users.id"],
            name=op.f("fk_user_identities_user_id_users"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_identities")),
        sa.UniqueConstraint(
            "issuer", "subject", name=op.f("uq_user_identities_issuer_subject")
        ),
        schema="app",
    )
    op.create_index(
        op.f("ix_user_identities_user_id"),
        "user_identities",
        ["user_id"],
        unique=False,
        schema="app",
    )
    op.create_table(
        "workspaces",
        sa.Column("organization_id", sa.UUID(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("slug", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
        sa.Column(
            "id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "btrim(name) <> ''", name=op.f("ck_workspaces_name_nonblank")
        ),
        sa.CheckConstraint(
            "slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name=op.f("ck_workspaces_slug_format")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"],
            ["app.organizations.id"],
            name=op.f("fk_workspaces_organization_id_organizations"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workspaces")),
        sa.UniqueConstraint(
            "organization_id", "id", name=op.f("uq_workspaces_organization_id_id")
        ),
        sa.UniqueConstraint(
            "organization_id", "slug", name=op.f("uq_workspaces_organization_id_slug")
        ),
        schema="app",
    )
    op.create_table(
        "pipelines",
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("external_id", sa.String(length=255), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("slug", sa.String(length=150), nullable=False),
        sa.Column("pipeline_type", sa.String(length=20), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column(
            "is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False
        ),
        sa.Column(
            "id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "btrim(name) <> '' AND btrim(external_id) <> ''",
            name=op.f("ck_pipelines_names_nonblank"),
        ),
        sa.CheckConstraint(
            "pipeline_type IN ('data','ml')", name=op.f("ck_pipelines_pipeline_type")
        ),
        sa.CheckConstraint(
            "slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'", name=op.f("ck_pipelines_slug_format")
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "workspace_id"],
            ["app.workspaces.organization_id", "app.workspaces.id"],
            name=op.f("fk_pipelines_organization_id_workspaces"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_pipelines")),
        sa.UniqueConstraint(
            "organization_id",
            "workspace_id",
            "external_id",
            name=op.f("uq_pipelines_organization_id_workspace_id_external_id"),
        ),
        sa.UniqueConstraint(
            "organization_id",
            "workspace_id",
            "id",
            name=op.f("uq_pipelines_organization_id_workspace_id_id"),
        ),
        sa.UniqueConstraint(
            "organization_id",
            "workspace_id",
            "slug",
            name=op.f("uq_pipelines_organization_id_workspace_id_slug"),
        ),
        schema="app",
    )
    op.create_index(
        op.f("ix_pipelines_organization_id_workspace_id_is_active"),
        "pipelines",
        ["organization_id", "workspace_id", "is_active"],
        unique=False,
        schema="app",
    )
    op.create_table(
        "producer_credentials",
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("public_key_id", sa.String(length=64), nullable=False),
        sa.Column("secret_verifier", sa.LargeBinary(), nullable=False),
        sa.Column("verifier_version", sa.SmallInteger(), nullable=False),
        sa.Column(
            "status",
            sa.String(length=20),
            server_default=sa.text("'active'"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_used_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "(status = 'active' AND revoked_at IS NULL) OR (status = 'revoked' AND revoked_at IS NOT NULL)",
            name=op.f("ck_producer_credentials_revocation"),
        ),
        sa.CheckConstraint(
            "btrim(name) <> '' AND btrim(public_key_id) <> ''",
            name=op.f("ck_producer_credentials_names_nonblank"),
        ),
        sa.CheckConstraint(
            "expires_at > created_at", name=op.f("ck_producer_credentials_expiry")
        ),
        sa.CheckConstraint(
            "octet_length(secret_verifier) > 0",
            name=op.f("ck_producer_credentials_verifier_nonempty"),
        ),
        sa.CheckConstraint(
            "verifier_version > 0",
            name=op.f("ck_producer_credentials_verifier_version"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "workspace_id"],
            ["app.workspaces.organization_id", "app.workspaces.id"],
            name=op.f("fk_producer_credentials_organization_id_workspaces"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_producer_credentials")),
        sa.UniqueConstraint(
            "organization_id",
            "workspace_id",
            "id",
            name=op.f("uq_producer_credentials_organization_id_workspace_id_id"),
        ),
        sa.UniqueConstraint(
            "public_key_id", name=op.f("uq_producer_credentials_public_key_id")
        ),
        schema="app",
    )
    op.create_index(
        op.f("ix_producer_credentials_organization_id_workspace_id_status"),
        "producer_credentials",
        ["organization_id", "workspace_id", "status"],
        unique=False,
        schema="app",
    )
    op.create_table(
        "workspace_memberships",
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("organization_membership_id", sa.Uuid(), nullable=False),
        sa.Column("role", sa.String(length=20), nullable=False),
        sa.Column(
            "status",
            sa.String(length=20),
            server_default=sa.text("'active'"),
            nullable=False,
        ),
        sa.Column(
            "id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "role IN ('operator','viewer')", name=op.f("ck_workspace_memberships_role")
        ),
        sa.CheckConstraint(
            "status IN ('active','revoked')",
            name=op.f("ck_workspace_memberships_status"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "organization_membership_id"],
            [
                "app.organization_memberships.organization_id",
                "app.organization_memberships.id",
            ],
            name=op.f(
                "fk_workspace_memberships_organization_id_organization_memberships"
            ),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "workspace_id"],
            ["app.workspaces.organization_id", "app.workspaces.id"],
            name=op.f("fk_workspace_memberships_organization_id_workspaces"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_workspace_memberships")),
        sa.UniqueConstraint(
            "workspace_id",
            "organization_membership_id",
            name=op.f(
                "uq_workspace_memberships_workspace_id_organization_membership_id"
            ),
        ),
        schema="app",
    )
    op.create_index(
        op.f(
            "ix_workspace_memberships_organization_id_organization_membership_id_status"
        ),
        "workspace_memberships",
        ["organization_id", "organization_membership_id", "status"],
        unique=False,
        schema="app",
    )
    op.create_index(
        op.f("ix_workspace_memberships_organization_id_workspace_id"),
        "workspace_memberships",
        ["organization_id", "workspace_id"],
        unique=False,
        schema="app",
    )
    op.create_table(
        "producer_credential_scopes",
        sa.Column("organization_id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("credential_id", sa.Uuid(), nullable=False),
        sa.Column("pipeline_id", sa.Uuid(), nullable=False),
        sa.Column("permission", sa.String(length=50), nullable=False),
        sa.Column(
            "status",
            sa.String(length=20),
            server_default=sa.text("'active'"),
            nullable=False,
        ),
        sa.Column(
            "id", sa.UUID(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "permission IN ('observations:write')",
            name=op.f("ck_producer_credential_scopes_permission"),
        ),
        sa.CheckConstraint(
            "status IN ('active','revoked')",
            name=op.f("ck_producer_credential_scopes_status"),
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "workspace_id", "credential_id"],
            [
                "app.producer_credentials.organization_id",
                "app.producer_credentials.workspace_id",
                "app.producer_credentials.id",
            ],
            name=op.f(
                "fk_producer_credential_scopes_organization_id_producer_credentials"
            ),
            ondelete="RESTRICT",
        ),
        sa.ForeignKeyConstraint(
            ["organization_id", "workspace_id", "pipeline_id"],
            [
                "app.pipelines.organization_id",
                "app.pipelines.workspace_id",
                "app.pipelines.id",
            ],
            name=op.f("fk_producer_credential_scopes_organization_id_pipelines"),
            ondelete="RESTRICT",
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_producer_credential_scopes")),
        sa.UniqueConstraint(
            "credential_id",
            "pipeline_id",
            "permission",
            name=op.f(
                "uq_producer_credential_scopes_credential_id_pipeline_id_permission"
            ),
        ),
        schema="app",
    )
    op.create_index(
        op.f("ix_producer_credential_scopes_organization_id_workspace_id_pipeline_id"),
        "producer_credential_scopes",
        ["organization_id", "workspace_id", "pipeline_id"],
        unique=False,
        schema="app",
    )

    # Restrict only these newly created objects; do not alter cluster roles/defaults.
    op.execute("REVOKE ALL ON TABLE app.organizations FROM PUBLIC, pipesentinel_app")
    op.execute("REVOKE ALL ON TABLE app.users FROM PUBLIC, pipesentinel_app")
    op.execute(
        "REVOKE ALL ON TABLE app.organization_memberships FROM PUBLIC, pipesentinel_app"
    )
    op.execute("REVOKE ALL ON TABLE app.user_identities FROM PUBLIC, pipesentinel_app")
    op.execute("REVOKE ALL ON TABLE app.workspaces FROM PUBLIC, pipesentinel_app")
    op.execute("REVOKE ALL ON TABLE app.pipelines FROM PUBLIC, pipesentinel_app")
    op.execute(
        "REVOKE ALL ON TABLE app.producer_credentials FROM PUBLIC, pipesentinel_app"
    )
    op.execute(
        "REVOKE ALL ON TABLE app.workspace_memberships FROM PUBLIC, pipesentinel_app"
    )
    op.execute(
        "REVOKE ALL ON TABLE app.producer_credential_scopes FROM PUBLIC, pipesentinel_app"
    )
    op.execute("REVOKE ALL ON TABLE app.alembic_version FROM PUBLIC, pipesentinel_app")


def downgrade() -> None:
    if op.get_context().as_sql:
        raise RuntimeError(
            "Offline downgrade is disabled; use a confirmed disposable test database"
        )
    database = op.get_bind().execute(sa.text("SELECT current_database()")).scalar_one()
    if (
        not is_test_database(database)
        or os.environ.get("PIPESENTINEL_TEST_ALLOW_SCHEMA_CHANGES") != database
    ):
        raise RuntimeError(
            "Downgrade requires a disposable test database and exact schema-change consent"
        )
    # Never remove user records, even if a test-named database was misconfigured.
    # All nine domain tables must be empty before any DDL is issued.
    tables = (
        "producer_credential_scopes",
        "workspace_memberships",
        "producer_credentials",
        "pipelines",
        "workspaces",
        "user_identities",
        "organization_memberships",
        "users",
        "organizations",
    )
    # Keep concurrent inserts out between the emptiness check and table drops.
    # Alembic owns this transaction; the migration connection has lock_timeout.
    qualified = ", ".join(f'app."{table}"' for table in tables)
    op.get_bind().execute(sa.text(f"LOCK TABLE {qualified} IN ACCESS EXCLUSIVE MODE"))
    for table in tables:
        if (
            op.get_bind()
            .execute(sa.text(f'SELECT EXISTS (SELECT 1 FROM app."{table}" LIMIT 1)'))
            .scalar_one()
        ):
            raise RuntimeError("Nonempty disposable database; downgrade refused")
    op.drop_table("producer_credential_scopes", schema="app")
    op.drop_table("workspace_memberships", schema="app")
    op.drop_table("producer_credentials", schema="app")
    op.drop_table("pipelines", schema="app")
    op.drop_table("workspaces", schema="app")
    op.drop_table("user_identities", schema="app")
    op.drop_table("organization_memberships", schema="app")
    op.drop_table("users", schema="app")
    op.drop_table("organizations", schema="app")
