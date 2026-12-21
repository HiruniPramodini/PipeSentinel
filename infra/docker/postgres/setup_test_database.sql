-- Explicit owner approval required before execution; Phase 02 initial run approved.
-- Initial pipesentinel_test setup has executed; existing targets are refused.
-- New database only, in the existing pipesentinel-dev PostgreSQL container.
-- No role/password changes, database drops, volume changes or development writes.
-- Run as pipesentinel_admin connected to postgres, with psql -X.
\set ON_ERROR_STOP on

DO $$
BEGIN
    IF current_database() <> 'postgres' OR current_user <> 'pipesentinel_admin' THEN
        RAISE EXCEPTION 'Expected postgres database and pipesentinel_admin';
    END IF;
    IF EXISTS (SELECT 1 FROM pg_database WHERE datname = 'pipesentinel_test') THEN
        RAISE EXCEPTION 'pipesentinel_test already exists; stop for owner review';
    END IF;
    IF (
        SELECT count(*) FROM pg_roles
        WHERE rolname IN ('pipesentinel_migrator', 'pipesentinel_app')
          AND rolcanlogin AND NOT rolsuper AND NOT rolcreatedb
          AND NOT rolcreaterole AND NOT rolreplication AND NOT rolbypassrls
    ) <> 2 THEN
        RAISE EXCEPTION 'Expected two existing restricted login roles';
    END IF;
    IF EXISTS (
        SELECT 1 FROM pg_auth_members
        WHERE member IN (
            SELECT oid FROM pg_roles
            WHERE rolname IN ('pipesentinel_migrator', 'pipesentinel_app')
        )
    ) THEN
        RAISE EXCEPTION 'Unexpected role memberships; stop for owner review';
    END IF;
END;
$$;

-- CREATE DATABASE cannot be enclosed in a transaction. There is no drop/retry.
CREATE DATABASE pipesentinel_test OWNER pipesentinel_admin TEMPLATE template0;

BEGIN;
REVOKE ALL ON DATABASE pipesentinel_test
    FROM PUBLIC, pipesentinel_migrator, pipesentinel_app;
GRANT CONNECT ON DATABASE pipesentinel_test
    TO pipesentinel_migrator, pipesentinel_app;
COMMIT;

\connect pipesentinel_test

BEGIN;
DO $$
BEGIN
    IF current_database() <> 'pipesentinel_test'
       OR current_user <> 'pipesentinel_admin' THEN
        RAISE EXCEPTION 'Unexpected test database/schema initialization target';
    END IF;
    IF EXISTS (
        SELECT 1 FROM pg_tables
        WHERE schemaname NOT IN ('pg_catalog', 'information_schema')
    ) THEN
        RAISE EXCEPTION 'Unexpected tables in new database; stop';
    END IF;
END;
$$;

REVOKE CREATE ON SCHEMA public
    FROM PUBLIC, pipesentinel_migrator, pipesentinel_app;
CREATE SCHEMA app AUTHORIZATION pipesentinel_migrator;
REVOKE ALL ON SCHEMA app FROM PUBLIC, pipesentinel_app;
GRANT USAGE ON SCHEMA app TO pipesentinel_app;

-- These defaults apply only inside this NEW database, not to other databases.
-- template0 has no custom grants. Remove database-wide and schema additions.
ALTER DEFAULT PRIVILEGES FOR ROLE pipesentinel_migrator
    REVOKE ALL ON TABLES FROM PUBLIC, pipesentinel_app;
ALTER DEFAULT PRIVILEGES FOR ROLE pipesentinel_migrator IN SCHEMA app
    REVOKE ALL ON TABLES FROM PUBLIC, pipesentinel_app;
COMMIT;

SELECT current_database(), current_user;
SELECT nspname, pg_get_userbyid(nspowner) AS owner
    FROM pg_namespace WHERE nspname = 'app';
SELECT rolname,
    has_database_privilege(rolname, 'pipesentinel_test', 'CONNECT') AS can_connect,
    has_database_privilege(rolname, 'pipesentinel_test', 'CREATE') AS can_create_schema,
    has_database_privilege(rolname, 'pipesentinel_test', 'TEMPORARY') AS can_create_temp,
    has_schema_privilege(rolname, 'app', 'USAGE') AS schema_usage,
    has_schema_privilege(rolname, 'app', 'CREATE') AS schema_create
FROM pg_roles WHERE rolname IN ('pipesentinel_migrator', 'pipesentinel_app')
ORDER BY rolname;
