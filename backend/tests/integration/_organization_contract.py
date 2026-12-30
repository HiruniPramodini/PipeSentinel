"""Exact reviewed head ACLs; helpers do not connect or mutate on import."""

import os
import re
from pathlib import Path

from sqlalchemy import text

HEAD = "0002_org_provisioning"
READS = {
    ("users", "id"),
    ("users", "status"),
    *(("user_identities", c) for c in ("user_id", "issuer", "subject")),
    *(("organizations", c) for c in ("id", "status")),
    *(
        ("organization_memberships", c)
        for c in ("id", "organization_id", "user_id", "role", "status")
    ),
    *(
        ("organization_provisioning_requests", c)
        for c in ("creator_user_id", "request_key", "name", "slug", "organization_id")
    ),
}
INSERTS = {
    ("users", "display_name"),
    *(("user_identities", c) for c in ("user_id", "issuer", "subject")),
    *(("organizations", c) for c in ("name", "slug")),
    *(("organization_memberships", c) for c in ("organization_id", "user_id", "role")),
    *(
        ("organization_provisioning_requests", c)
        for c in ("creator_user_id", "request_key", "name", "slug", "organization_id")
    ),
}


def require_head_approval():
    for name in (
        "PIPESENTINEL_TEST_ALLOW_SCHEMA_CHANGES",
        "PIPESENTINEL_TEST_IDENTITY_READ_APPROVED",
        "PIPESENTINEL_TEST_PROVISIONING_APPROVED",
        "PIPESENTINEL_TEST_ORGANIZATION_PROVISIONING_APPROVED",
    ):
        if os.environ.get(name) != "pipesentinel_test":
            raise RuntimeError(
                "Separate exact-target head migration/grant/test approval required"
            )


def restore_reviewed_grants(connection):
    """Only used after an approved EMPTY roundtrip; never a fixture-start repair."""
    require_head_approval()
    assert connection.execute(text("SELECT current_database(),current_user")).one() == (
        "pipesentinel_test",
        "pipesentinel_migrator",
    )
    assert connection.execute(
        text("SELECT version_num FROM app.alembic_version")
    ).scalars().all() == [HEAD]
    for statement in (
        "GRANT SELECT (issuer, subject, user_id) ON TABLE app.user_identities TO pipesentinel_app",
        "GRANT SELECT (id, status) ON TABLE app.users TO pipesentinel_app",
        "GRANT INSERT (display_name) ON TABLE app.users TO pipesentinel_app",
        "GRANT INSERT (user_id, issuer, subject) ON TABLE app.user_identities TO pipesentinel_app",
    ):
        connection.execute(text(statement))
    artifact = (
        Path(__file__).resolve().parents[2]
        / "migrations/proposals/0002_org_provisioning_grants.sql"
    )
    grants = re.findall(r"GRANT\s+[^;]+;", artifact.read_text(encoding="utf-8"))
    assert len(grants) == 7
    for statement in grants:
        connection.execute(text(statement))


def assert_head_acl(connection, metadata, expected_reads=READS):
    for table in metadata.tables.values():
        for action in (
            "SELECT",
            "INSERT",
            "UPDATE",
            "DELETE",
            "TRUNCATE",
            "REFERENCES",
            "TRIGGER",
            "MAINTAIN",
        ):
            assert not connection.execute(
                text("SELECT has_table_privilege(current_user,:table,:action)"),
                {"table": f"app.{table.name}", "action": action},
            ).scalar_one()
        for column in table.columns:
            for action, allowed in (
                ("SELECT", expected_reads),
                ("INSERT", INSERTS),
                ("UPDATE", set()),
                ("REFERENCES", set()),
            ):
                assert connection.execute(
                    text(
                        "SELECT has_column_privilege(current_user,:table,:column,:action)"
                    ),
                    {
                        "table": f"app.{table.name}",
                        "column": column.name,
                        "action": action,
                    },
                ).scalar_one() == ((table.name, column.name) in allowed)
    assert connection.execute(
        text(
            "SELECT has_function_privilege(current_user,'app.lock_provisioning_actor(uuid)','EXECUTE')"
        )
    ).scalar_one()
    assert not connection.execute(
        text(
            "SELECT table_name,column_name,privilege_type "
            "FROM information_schema.column_privileges "
            "WHERE table_schema='app' AND grantee IN (current_user,'PUBLIC') "
            "AND is_grantable='YES'"
        )
    ).all()


def assert_isolated_head(migrator, runtime, metadata, expected_reads=READS):
    """Read-only, fail-closed preflight shared by all enabled database fixtures."""
    require_head_approval()
    for engine, role in (
        (migrator, "pipesentinel_migrator"),
        (runtime, "pipesentinel_app"),
    ):
        assert engine.url.database == "pipesentinel_test" and engine.url.port == 15432
        with engine.connect() as connection:
            assert connection.execute(
                text("SELECT current_database(),current_user")
            ).one() == ("pipesentinel_test", role)
            assert not connection.execute(
                text(
                    "SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls FROM pg_roles WHERE rolname=current_user"
                )
            ).scalar_one()
    with migrator.connect() as connection:
        assert connection.execute(
            text("SELECT version_num FROM app.alembic_version")
        ).scalars().all() == [HEAD]
        assert (
            connection.execute(
                text(
                    "SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname=current_database()"
                )
            ).scalar_one()
            == "pipesentinel_admin"
        )
        assert (
            connection.execute(
                text(
                    "SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname='app'"
                )
            ).scalar_one()
            == "pipesentinel_migrator"
        )
        assert not connection.execute(
            text(
                "SELECT 1 FROM pg_auth_members WHERE member IN (SELECT oid FROM pg_roles WHERE rolname IN ('pipesentinel_app','pipesentinel_migrator'))"
            )
        ).all()
        inventory = connection.execute(
            text(
                "SELECT schemaname,tablename,tableowner FROM pg_tables WHERE schemaname NOT IN ('pg_catalog','information_schema')"
            )
        ).all()
        assert set(inventory) == {
            ("app", t.name, "pipesentinel_migrator") for t in metadata.tables.values()
        } | {("app", "alembic_version", "pipesentinel_migrator")}
        assert not connection.execute(
            text(
                "SELECT 1 FROM pg_default_acl WHERE defaclrole=(SELECT oid FROM pg_roles WHERE rolname='pipesentinel_migrator')"
            )
        ).all()
        assert not connection.execute(
            text("""SELECT 1 FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace CROSS JOIN LATERAL aclexplode(c.relacl) a WHERE n.nspname='app' AND a.grantee=0
            UNION ALL SELECT 1 FROM pg_attribute x JOIN pg_class c ON c.oid=x.attrelid JOIN pg_namespace n ON n.oid=c.relnamespace CROSS JOIN LATERAL aclexplode(x.attacl) a WHERE n.nspname='app' AND a.grantee=0""")
        ).all()
        assert connection.execute(
            text(
                "SELECT p.proname,pg_get_userbyid(p.proowner) FROM pg_proc p JOIN pg_namespace n ON n.oid=p.pronamespace WHERE n.nspname='app'"
            )
        ).all() == [("lock_provisioning_actor", "pipesentinel_migrator")]
        function = connection.execute(
            text("""SELECT prosecdef,provolatile,proisstrict,proparallel,proconfig,prosrc
            FROM pg_proc WHERE oid='app.lock_provisioning_actor(uuid)'::regprocedure""")
        ).one()
        assert tuple(function[:5]) == (
            True,
            "v",
            True,
            "u",
            ["search_path=pg_catalog, pg_temp"],
        )
        assert (
            " ".join(function[5].split())
            == "SELECT u.id, u.status::pg_catalog.text FROM app.users AS u WHERE u.id = actor_id FOR UPDATE OF u"
        )
        assert set(
            connection.execute(
                text("""SELECT CASE WHEN a.grantee=0 THEN 'PUBLIC' ELSE pg_get_userbyid(a.grantee) END,a.privilege_type,a.is_grantable
            FROM pg_proc p CROSS JOIN LATERAL aclexplode(p.proacl) a
            WHERE p.oid='app.lock_provisioning_actor(uuid)'::regprocedure""")
            ).all()
        ) == {
            ("pipesentinel_migrator", "EXECUTE", False),
            ("pipesentinel_app", "EXECUTE", False),
        }
    with runtime.connect() as connection:
        assert not connection.execute(
            text(
                "SELECT has_schema_privilege(current_user,'app','CREATE') OR has_database_privilege(current_user,current_database(),'CREATE') OR has_database_privilege(current_user,current_database(),'TEMP')"
            )
        ).scalar_one()
        assert_head_acl(connection, metadata, expected_reads=expected_reads)
