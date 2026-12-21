BEGIN;

CREATE TABLE app.alembic_version (
    version_num VARCHAR(32) NOT NULL,
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

-- Running upgrade  -> 0001_foundation

CREATE TABLE app.organizations (
    name VARCHAR(150) NOT NULL,
    slug VARCHAR(100) NOT NULL,
    contact_email VARCHAR(254),
    status VARCHAR(20) DEFAULT 'active' NOT NULL,
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_organizations PRIMARY KEY (id),
    CONSTRAINT ck_organizations_name_nonblank CHECK (btrim(name) <> ''),
    CONSTRAINT ck_organizations_slug_format CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
    CONSTRAINT ck_organizations_status CHECK (status IN ('active','suspended','archived')),
    CONSTRAINT uq_organizations_slug UNIQUE (slug)
);

CREATE TABLE app.users (
    email VARCHAR(254),
    display_name VARCHAR(150) NOT NULL,
    status VARCHAR(20) DEFAULT 'active' NOT NULL,
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_users PRIMARY KEY (id),
    CONSTRAINT ck_users_display_name_nonblank CHECK (btrim(display_name) <> ''),
    CONSTRAINT ck_users_status CHECK (status IN ('active','suspended','archived'))
);

CREATE TABLE app.organization_memberships (
    organization_id UUID NOT NULL,
    user_id UUID NOT NULL,
    role VARCHAR(20) NOT NULL,
    status VARCHAR(20) DEFAULT 'active' NOT NULL,
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_organization_memberships PRIMARY KEY (id),
    CONSTRAINT ck_organization_memberships_role CHECK (role IN ('owner','admin','member')),
    CONSTRAINT ck_organization_memberships_status CHECK (status IN ('active','suspended','revoked')),
    CONSTRAINT fk_organization_memberships_organization_id_organizations FOREIGN KEY(organization_id) REFERENCES app.organizations (id) ON DELETE RESTRICT,
    CONSTRAINT fk_organization_memberships_user_id_users FOREIGN KEY(user_id) REFERENCES app.users (id) ON DELETE RESTRICT,
    CONSTRAINT uq_organization_memberships_organization_id_id UNIQUE (organization_id, id),
    CONSTRAINT uq_organization_memberships_organization_id_user_id UNIQUE (organization_id, user_id)
);

CREATE INDEX ix_organization_memberships_organization_id_status ON app.organization_memberships (organization_id, status);

CREATE INDEX ix_organization_memberships_user_id_status ON app.organization_memberships (user_id, status);

CREATE TABLE app.user_identities (
    user_id UUID NOT NULL,
    issuer TEXT NOT NULL,
    subject VARCHAR(255) NOT NULL,
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_user_identities PRIMARY KEY (id),
    CONSTRAINT ck_user_identities_identity_nonblank CHECK (btrim(issuer) <> '' AND btrim(subject) <> ''),
    CONSTRAINT fk_user_identities_user_id_users FOREIGN KEY(user_id) REFERENCES app.users (id) ON DELETE RESTRICT,
    CONSTRAINT uq_user_identities_issuer_subject UNIQUE (issuer, subject)
);

CREATE INDEX ix_user_identities_user_id ON app.user_identities (user_id);

CREATE TABLE app.workspaces (
    organization_id UUID NOT NULL,
    name VARCHAR(100) NOT NULL,
    slug VARCHAR(100) NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT true NOT NULL,
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_workspaces PRIMARY KEY (id),
    CONSTRAINT ck_workspaces_name_nonblank CHECK (btrim(name) <> ''),
    CONSTRAINT ck_workspaces_slug_format CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
    CONSTRAINT fk_workspaces_organization_id_organizations FOREIGN KEY(organization_id) REFERENCES app.organizations (id) ON DELETE RESTRICT,
    CONSTRAINT uq_workspaces_organization_id_id UNIQUE (organization_id, id),
    CONSTRAINT uq_workspaces_organization_id_slug UNIQUE (organization_id, slug)
);

CREATE TABLE app.pipelines (
    organization_id UUID NOT NULL,
    workspace_id UUID NOT NULL,
    external_id VARCHAR(255) NOT NULL,
    name VARCHAR(150) NOT NULL,
    slug VARCHAR(150) NOT NULL,
    pipeline_type VARCHAR(20) NOT NULL,
    description TEXT,
    is_active BOOLEAN DEFAULT true NOT NULL,
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_pipelines PRIMARY KEY (id),
    CONSTRAINT ck_pipelines_names_nonblank CHECK (btrim(name) <> '' AND btrim(external_id) <> ''),
    CONSTRAINT ck_pipelines_pipeline_type CHECK (pipeline_type IN ('data','ml')),
    CONSTRAINT ck_pipelines_slug_format CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
    CONSTRAINT fk_pipelines_organization_id_workspaces FOREIGN KEY(organization_id, workspace_id) REFERENCES app.workspaces (organization_id, id) ON DELETE RESTRICT,
    CONSTRAINT uq_pipelines_organization_id_workspace_id_external_id UNIQUE (organization_id, workspace_id, external_id),
    CONSTRAINT uq_pipelines_organization_id_workspace_id_id UNIQUE (organization_id, workspace_id, id),
    CONSTRAINT uq_pipelines_organization_id_workspace_id_slug UNIQUE (organization_id, workspace_id, slug)
);

CREATE INDEX ix_pipelines_organization_id_workspace_id_is_active ON app.pipelines (organization_id, workspace_id, is_active);

CREATE TABLE app.producer_credentials (
    organization_id UUID NOT NULL,
    workspace_id UUID NOT NULL,
    name VARCHAR(100) NOT NULL,
    public_key_id VARCHAR(64) NOT NULL,
    secret_verifier BYTEA NOT NULL,
    verifier_version SMALLINT NOT NULL,
    status VARCHAR(20) DEFAULT 'active' NOT NULL,
    expires_at TIMESTAMP WITH TIME ZONE NOT NULL,
    revoked_at TIMESTAMP WITH TIME ZONE,
    last_used_at TIMESTAMP WITH TIME ZONE,
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_producer_credentials PRIMARY KEY (id),
    CONSTRAINT ck_producer_credentials_revocation CHECK ((status = 'active' AND revoked_at IS NULL) OR (status = 'revoked' AND revoked_at IS NOT NULL)),
    CONSTRAINT ck_producer_credentials_names_nonblank CHECK (btrim(name) <> '' AND btrim(public_key_id) <> ''),
    CONSTRAINT ck_producer_credentials_expiry CHECK (expires_at > created_at),
    CONSTRAINT ck_producer_credentials_verifier_nonempty CHECK (octet_length(secret_verifier) > 0),
    CONSTRAINT ck_producer_credentials_verifier_version CHECK (verifier_version > 0),
    CONSTRAINT fk_producer_credentials_organization_id_workspaces FOREIGN KEY(organization_id, workspace_id) REFERENCES app.workspaces (organization_id, id) ON DELETE RESTRICT,
    CONSTRAINT uq_producer_credentials_organization_id_workspace_id_id UNIQUE (organization_id, workspace_id, id),
    CONSTRAINT uq_producer_credentials_public_key_id UNIQUE (public_key_id)
);

CREATE INDEX ix_producer_credentials_organization_id_workspace_id_status ON app.producer_credentials (organization_id, workspace_id, status);

CREATE TABLE app.workspace_memberships (
    organization_id UUID NOT NULL,
    workspace_id UUID NOT NULL,
    organization_membership_id UUID NOT NULL,
    role VARCHAR(20) NOT NULL,
    status VARCHAR(20) DEFAULT 'active' NOT NULL,
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_workspace_memberships PRIMARY KEY (id),
    CONSTRAINT ck_workspace_memberships_role CHECK (role IN ('operator','viewer')),
    CONSTRAINT ck_workspace_memberships_status CHECK (status IN ('active','revoked')),
    CONSTRAINT fk_workspace_memberships_organization_id_organization_m_aabe FOREIGN KEY(organization_id, organization_membership_id) REFERENCES app.organization_memberships (organization_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_workspace_memberships_organization_id_workspaces FOREIGN KEY(organization_id, workspace_id) REFERENCES app.workspaces (organization_id, id) ON DELETE RESTRICT,
    CONSTRAINT uq_workspace_memberships_workspace_id_organization_memb_ba57 UNIQUE (workspace_id, organization_membership_id)
);

CREATE INDEX ix_workspace_memberships_organization_id_organization_m_6805 ON app.workspace_memberships (organization_id, organization_membership_id, status);

CREATE INDEX ix_workspace_memberships_organization_id_workspace_id ON app.workspace_memberships (organization_id, workspace_id);

CREATE TABLE app.producer_credential_scopes (
    organization_id UUID NOT NULL,
    workspace_id UUID NOT NULL,
    credential_id UUID NOT NULL,
    pipeline_id UUID NOT NULL,
    permission VARCHAR(50) NOT NULL,
    status VARCHAR(20) DEFAULT 'active' NOT NULL,
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_producer_credential_scopes PRIMARY KEY (id),
    CONSTRAINT ck_producer_credential_scopes_permission CHECK (permission IN ('observations:write')),
    CONSTRAINT ck_producer_credential_scopes_status CHECK (status IN ('active','revoked')),
    CONSTRAINT fk_producer_credential_scopes_organization_id_producer__7857 FOREIGN KEY(organization_id, workspace_id, credential_id) REFERENCES app.producer_credentials (organization_id, workspace_id, id) ON DELETE RESTRICT,
    CONSTRAINT fk_producer_credential_scopes_organization_id_pipelines FOREIGN KEY(organization_id, workspace_id, pipeline_id) REFERENCES app.pipelines (organization_id, workspace_id, id) ON DELETE RESTRICT,
    CONSTRAINT uq_producer_credential_scopes_credential_id_pipeline_id_f477 UNIQUE (credential_id, pipeline_id, permission)
);

CREATE INDEX ix_producer_credential_scopes_organization_id_workspace_5c68 ON app.producer_credential_scopes (organization_id, workspace_id, pipeline_id);

REVOKE ALL ON TABLE app.organizations FROM PUBLIC, pipesentinel_app;

REVOKE ALL ON TABLE app.users FROM PUBLIC, pipesentinel_app;

REVOKE ALL ON TABLE app.organization_memberships FROM PUBLIC, pipesentinel_app;

REVOKE ALL ON TABLE app.user_identities FROM PUBLIC, pipesentinel_app;

REVOKE ALL ON TABLE app.workspaces FROM PUBLIC, pipesentinel_app;

REVOKE ALL ON TABLE app.pipelines FROM PUBLIC, pipesentinel_app;

REVOKE ALL ON TABLE app.producer_credentials FROM PUBLIC, pipesentinel_app;

REVOKE ALL ON TABLE app.workspace_memberships FROM PUBLIC, pipesentinel_app;

REVOKE ALL ON TABLE app.producer_credential_scopes FROM PUBLIC, pipesentinel_app;

REVOKE ALL ON TABLE app.alembic_version FROM PUBLIC, pipesentinel_app;

INSERT INTO app.alembic_version (version_num) VALUES ('0001_foundation') RETURNING app.alembic_version.version_num;

COMMIT;

