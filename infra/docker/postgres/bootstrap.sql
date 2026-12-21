-- ============================================================
-- PipeSentinel PostgreSQL Bootstrap Script
-- PostgreSQL 18
-- Database: pipesentinel
-- Run as: pipesentinel_admin
--
-- Purpose:
--   Create database roles, schema, and access permissions.
--   Support repeated execution without duplicate-object errors.
--
-- Security:
--   No hardcoded passwords.
--   Existing passwords are preserved.
--   Passwords must be configured separately for new roles.
-- ============================================================

\set ON_ERROR_STOP on

BEGIN;


-- ============================================================
-- 1. Validate target database and administrator
-- ============================================================

DO $$
BEGIN
    IF current_database() <> 'pipesentinel' THEN
        RAISE EXCEPTION
            'Bootstrap must run against the pipesentinel database';
    END IF;

    IF current_user <> 'pipesentinel_admin' THEN
        RAISE EXCEPTION
            'Bootstrap must run as pipesentinel_admin';
    END IF;
END;
$$;


-- ============================================================
-- 2. Create database roles if they do not exist
-- ============================================================

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_roles
        WHERE rolname = 'pipesentinel_migrator'
    ) THEN
        CREATE ROLE pipesentinel_migrator LOGIN;
    END IF;

    IF NOT EXISTS (
        SELECT 1
        FROM pg_roles
        WHERE rolname = 'pipesentinel_app'
    ) THEN
        CREATE ROLE pipesentinel_app LOGIN;
    END IF;
END;
$$;


-- ============================================================
-- 3. Enforce restricted role attributes
-- ============================================================

ALTER ROLE pipesentinel_migrator WITH
    LOGIN
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOREPLICATION
    NOBYPASSRLS;

ALTER ROLE pipesentinel_app WITH
    LOGIN
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOREPLICATION
    NOBYPASSRLS;


-- ============================================================
-- 4. Configure database permissions
-- ============================================================

REVOKE ALL PRIVILEGES
ON DATABASE pipesentinel
FROM PUBLIC;

REVOKE ALL PRIVILEGES
ON DATABASE pipesentinel
FROM pipesentinel_migrator, pipesentinel_app;

GRANT CONNECT
ON DATABASE pipesentinel
TO pipesentinel_migrator, pipesentinel_app;


-- ============================================================
-- 5. Create application schema and configure ownership
-- ============================================================

CREATE SCHEMA IF NOT EXISTS app
AUTHORIZATION pipesentinel_migrator;

ALTER SCHEMA app
OWNER TO pipesentinel_migrator;


-- ============================================================
-- 6. Configure schema permissions
-- ============================================================

REVOKE CREATE
ON SCHEMA public
FROM PUBLIC;

REVOKE CREATE
ON SCHEMA public
FROM pipesentinel_migrator, pipesentinel_app;

REVOKE ALL PRIVILEGES
ON SCHEMA app
FROM PUBLIC;

REVOKE ALL PRIVILEGES
ON SCHEMA app
FROM pipesentinel_app;

GRANT USAGE
ON SCHEMA app
TO pipesentinel_app;


-- ============================================================
-- 7. Configure default table privileges
-- ============================================================

-- Remove previous schema-specific default permissions.

ALTER DEFAULT PRIVILEGES
FOR ROLE pipesentinel_migrator
IN SCHEMA app
REVOKE ALL PRIVILEGES ON TABLES
FROM pipesentinel_app;

-- Fail closed for future tables. Reviewed per-table grants belong in migrations.
-- Applying this change to an existing database requires explicit owner approval.

-- No runtime table grants until Phase 03 authorization/RLS and grant review.


-- ============================================================
-- 8. Configure role search paths
-- ============================================================

ALTER ROLE pipesentinel_migrator
IN DATABASE pipesentinel
SET search_path TO app;

ALTER ROLE pipesentinel_app
IN DATABASE pipesentinel
SET search_path TO app;


-- ============================================================
-- 9. Validate effective permissions
-- ============================================================

DO $$
BEGIN
    IF NOT has_database_privilege(
        'pipesentinel_app', 'pipesentinel', 'CONNECT'
    ) THEN
        RAISE EXCEPTION
            'Application role cannot connect to database';
    END IF;

    IF NOT has_database_privilege(
        'pipesentinel_migrator', 'pipesentinel', 'CONNECT'
    ) THEN
        RAISE EXCEPTION
            'Migration role cannot connect to database';
    END IF;

    IF NOT has_schema_privilege(
        'pipesentinel_app', 'app', 'USAGE'
    ) THEN
        RAISE EXCEPTION
            'Application role cannot access app schema';
    END IF;

    IF has_schema_privilege(
        'pipesentinel_app', 'app', 'CREATE'
    ) THEN
        RAISE EXCEPTION
            'Application role must not create objects in app schema';
    END IF;

    IF NOT has_schema_privilege(
        'pipesentinel_migrator', 'app', 'CREATE'
    ) THEN
        RAISE EXCEPTION
            'Migration role cannot create objects in app schema';
    END IF;

    IF has_schema_privilege(
        'pipesentinel_app', 'public', 'CREATE'
    ) THEN
        RAISE EXCEPTION
            'Application role must not create objects in public schema';
    END IF;

    IF has_database_privilege(
        'pipesentinel_app', 'pipesentinel', 'CREATE'
    ) THEN
        RAISE EXCEPTION
            'Application role must not create schemas';
    END IF;

    IF has_database_privilege(
        'pipesentinel_app', 'pipesentinel', 'TEMPORARY'
    ) THEN
        RAISE EXCEPTION
            'Application role must not create temporary tables';
    END IF;
END;
$$;


-- ============================================================
-- 10. Display role verification results
-- ============================================================

SELECT
    rolname,
    rolsuper AS is_superuser,
    rolcreatedb AS can_create_database,
    rolcreaterole AS can_create_role,
    rolcanlogin AS can_login,
    has_database_privilege(
        rolname, 'pipesentinel', 'CONNECT'
    ) AS can_connect,
    has_schema_privilege(
        rolname, 'app', 'USAGE'
    ) AS can_use_schema,
    has_schema_privilege(
        rolname, 'app', 'CREATE'
    ) AS can_create_tables
FROM pg_roles
WHERE rolname IN (
    'pipesentinel_admin',
    'pipesentinel_migrator',
    'pipesentinel_app'
)
ORDER BY rolname;


-- ============================================================
-- 11. Display schema ownership
-- ============================================================

SELECT
    nspname AS schema_name,
    pg_get_userbyid(nspowner) AS schema_owner
FROM pg_namespace
WHERE nspname = 'app';


-- ============================================================
-- 12. Commit database configuration
-- ============================================================

COMMIT;

\echo
\echo ============================================================
\echo PipeSentinel database bootstrap completed successfully.
\echo ============================================================