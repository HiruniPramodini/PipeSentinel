-- PROPOSAL REVIEW ONLY. Alembic manages revision state after approved activation.
BEGIN;

CREATE TABLE app.organization_provisioning_requests (
    creator_user_id UUID NOT NULL,
    request_key UUID NOT NULL,
    name VARCHAR(150) NOT NULL,
    slug VARCHAR(100) NOT NULL,
    organization_id UUID NOT NULL,
    id UUID DEFAULT gen_random_uuid() NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
    CONSTRAINT pk_organization_provisioning_requests PRIMARY KEY (id),
    CONSTRAINT uq_org_provisioning_actor_key UNIQUE (creator_user_id, request_key),
    CONSTRAINT uq_org_provisioning_organization UNIQUE (organization_id),
    CONSTRAINT ck_organization_provisioning_requests_name_nonblank CHECK (btrim(name) <> ''),
    CONSTRAINT ck_organization_provisioning_requests_slug_format CHECK (slug ~ '^[a-z0-9]+(-[a-z0-9]+)*$'),
    CONSTRAINT fk_org_provisioning_creator_user FOREIGN KEY(creator_user_id) REFERENCES app.users (id) ON DELETE RESTRICT,
    CONSTRAINT fk_org_provisioning_organization FOREIGN KEY(organization_id) REFERENCES app.organizations (id) ON DELETE RESTRICT,
    CONSTRAINT fk_org_provisioning_creator_membership FOREIGN KEY(organization_id, creator_user_id) REFERENCES app.organization_memberships (organization_id, user_id) ON DELETE RESTRICT
);

REVOKE ALL ON TABLE app.organization_provisioning_requests FROM PUBLIC, pipesentinel_app;

CREATE FUNCTION app.lock_provisioning_actor(actor_id uuid)
RETURNS TABLE (id uuid, status text)
LANGUAGE sql VOLATILE STRICT SECURITY DEFINER PARALLEL UNSAFE
SET search_path = pg_catalog, pg_temp
AS $function$
    SELECT u.id, u.status::pg_catalog.text
    FROM app.users AS u
    WHERE u.id = actor_id
    FOR UPDATE OF u
$function$;

REVOKE ALL ON FUNCTION app.lock_provisioning_actor(uuid) FROM PUBLIC, pipesentinel_app;

COMMIT;
