-- PROPOSAL ONLY. Requires separate owner approval; does not modify development.
BEGIN;
DO $$
BEGIN
    IF current_database() <> 'pipesentinel_test'
       OR current_user <> 'pipesentinel_migrator'
       OR (SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname = 'app')
          IS DISTINCT FROM current_user
       OR EXISTS (
           SELECT 1 FROM pg_roles WHERE rolname = current_user
           AND (rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls)
       )
       OR NOT EXISTS (
           SELECT 1 FROM app.alembic_version WHERE version_num = '0002_org_provisioning'
       ) THEN
        RAISE EXCEPTION 'Confirmed isolated organization migration required';
    END IF;
END $$;

-- PostgreSQL row locks require UPDATE privilege on at least one column.
-- This ALSO permits actual SQL display-name updates; it is not a lock-only grant.
GRANT UPDATE (display_name) ON TABLE app.users TO pipesentinel_app;

GRANT SELECT (id, status) ON TABLE app.organizations TO pipesentinel_app;
GRANT INSERT (name, slug) ON TABLE app.organizations TO pipesentinel_app;

GRANT SELECT (id, organization_id, user_id, role, status)
ON TABLE app.organization_memberships TO pipesentinel_app;
GRANT INSERT (organization_id, user_id, role)
ON TABLE app.organization_memberships TO pipesentinel_app;

GRANT SELECT (creator_user_id, request_key, name, slug, organization_id)
ON TABLE app.organization_provisioning_requests TO pipesentinel_app;
GRANT INSERT (creator_user_id, request_key, name, slug, organization_id)
ON TABLE app.organization_provisioning_requests TO pipesentinel_app;
COMMIT;
