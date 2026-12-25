"""Prepared organization integration tests. No migration or grant execution here.

Requires separate approval, activation of the proposal and its exact grants. Test
setup/cleanup is committed and limited to random synthetic namespaces in the exact
pipesentinel_test database. Do not run alongside migration roundtrips/other suites.
"""

import os
import threading
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from uuid import UUID, uuid4

import pytest
from sqlalchemy import create_engine, delete, func, insert, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import DBAPIError, OperationalError
from sqlalchemy.orm import Session

from pipesentinel.identity.errors import (
    AccountUnavailable,
    InvalidOrganizationRequest,
    OrganizationConflict,
    OrganizationIdempotencyConflict,
    OrganizationProvisioningDenied,
    OrganizationProvisioningUnavailable,
)
from pipesentinel.identity.models import (
    Organization,
    OrganizationMembership,
    OrganizationProvisioningRequest,
    User,
    UserIdentity,
)
from pipesentinel.identity.organization_policy import OrganizationProvisioningPolicy
from pipesentinel.identity.organization_repository import OrganizationRepository
from pipesentinel.identity.organization_schemas import OrganizationProvisionRequest
from pipesentinel.identity.organization_services import provision_organization
from pipesentinel.identity.principal import VerifiedPrincipal
from pipesentinel.platform.database import models  # noqa: F401
from pipesentinel.platform.database.base import Base
from pipesentinel.platform.database.safety import validate_test_targets

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def organization_engines() -> Iterator[tuple[Engine, Engine]]:
    if (
        os.environ.get("PIPESENTINEL_TEST_ORGANIZATION_PROVISIONING_APPROVED")
        != "pipesentinel_test"
    ):
        pytest.skip(
            "Separate organization migration, grants and synthetic-write approval required"
        )
    migration = os.environ.get("PIPESENTINEL_TEST_MIGRATION_DATABASE_URL")
    runtime = os.environ.get("PIPESENTINEL_TEST_DATABASE_URL")
    if not migration or not runtime:
        pytest.fail("Explicit isolated test URLs required")
    urls = validate_test_targets(
        migration, runtime, os.environ.get("PIPESENTINEL_TEST_ALLOW_SCHEMA_CHANGES")
    )
    assert all(
        url.database == "pipesentinel_test" and url.port == 55432 for url in urls
    )
    engines = tuple(
        create_engine(
            url,
            echo=False,
            hide_parameters=True,
            isolation_level="READ COMMITTED",
            pool_size=8,
            max_overflow=0,
            pool_timeout=5,
            connect_args={
                "connect_timeout": 3,
                "options": "-c statement_timeout=5000 -c lock_timeout=3000",
            },
        )
        for url in urls
    )
    try:
        for engine, role in zip(
            engines, ("pipesentinel_migrator", "pipesentinel_app"), strict=True
        ):
            with engine.connect() as connection:
                assert connection.execute(
                    text("SELECT current_database(),current_user")
                ).one() == ("pipesentinel_test", role)
                assert not connection.execute(
                    text(
                        "SELECT rolsuper OR rolcreatedb OR rolcreaterole OR rolreplication OR rolbypassrls "
                        "FROM pg_roles WHERE rolname=current_user"
                    )
                ).scalar_one()
        with engines[0].connect() as connection:
            assert connection.execute(
                text("SELECT version_num FROM app.alembic_version")
            ).scalars().all() == ["0002_org_provisioning"]
            inventory = connection.execute(
                text(
                    "SELECT schemaname,tablename,tableowner FROM pg_tables "
                    "WHERE schemaname NOT IN ('pg_catalog','information_schema')"
                )
            ).all()
            assert {tuple(row) for row in inventory} == {
                ("app", table.name, "pipesentinel_migrator")
                for table in Base.metadata.tables.values()
            } | {("app", "alembic_version", "pipesentinel_migrator")}
            for table in Base.metadata.sorted_tables:
                assert (
                    connection.execute(
                        select(func.count()).select_from(table)
                    ).scalar_one()
                    == 0
                ), "Unexpected records; stop"
        yield engines[0], engines[1]
    finally:
        for engine in engines:
            engine.dispose()


@dataclass(frozen=True)
class Scenario:
    actor_id: UUID
    principal: VerifiedPrincipal
    marker: str

    def command(self, *, key=None, slug=None, name=None):
        return OrganizationProvisionRequest(
            request_key=key or uuid4(),
            name=name or self.marker,
            slug=slug or self.marker,
        )

    @property
    def policy(self):
        return OrganizationProvisioningPolicy(frozenset({self.actor_id}))


@pytest.fixture
def make_scenario(organization_engines):
    created = []

    def make(status="active"):
        marker = f"org-{uuid4().hex}"
        principal = VerifiedPrincipal(
            f"https://organization-tests.example/{marker}", "human"
        )
        with organization_engines[0].begin() as connection:
            actor_id = connection.execute(
                insert(User)
                .values(
                    display_name=marker,
                    status=status,
                )
                .returning(User.id)
            ).scalar_one()
            connection.execute(
                insert(UserIdentity).values(
                    user_id=actor_id,
                    issuer=principal.issuer,
                    subject=principal.subject,
                )
            )
        scenario = Scenario(actor_id, principal, marker)
        created.append(scenario)
        return scenario

    try:
        yield make
    finally:
        # Only scenario-owned orgs, receipts, initial memberships and seeded users.
        # Unexpected references stop FK-RESTRICT cleanup; never force or broaden it.
        with organization_engines[0].begin() as connection:
            assert (
                connection.execute(text("SELECT current_database()")).scalar_one()
                == "pipesentinel_test"
            )
            for scenario in reversed(created):
                org_ids = set(
                    connection.scalars(
                        select(Organization.id).where(
                            Organization.slug.startswith(scenario.marker)
                        )
                    )
                ) | set(
                    connection.scalars(
                        select(OrganizationProvisioningRequest.organization_id).where(
                            OrganizationProvisioningRequest.creator_user_id
                            == scenario.actor_id
                        )
                    )
                )
                if org_ids:
                    connection.execute(
                        delete(OrganizationProvisioningRequest).where(
                            OrganizationProvisioningRequest.organization_id.in_(
                                org_ids
                            ),
                            OrganizationProvisioningRequest.creator_user_id
                            == scenario.actor_id,
                        )
                    )
                    connection.execute(
                        delete(OrganizationMembership).where(
                            OrganizationMembership.organization_id.in_(org_ids),
                            OrganizationMembership.user_id == scenario.actor_id,
                        )
                    )
                    connection.execute(
                        delete(Organization).where(Organization.id.in_(org_ids))
                    )
                connection.execute(
                    delete(UserIdentity).where(
                        UserIdentity.user_id == scenario.actor_id,
                        UserIdentity.issuer == scenario.principal.issuer,
                    )
                )
                connection.execute(delete(User).where(User.id == scenario.actor_id))


def call(engine, scenario, command, policy=None):
    with Session(bind=engine, autoflush=False) as session:
        try:
            return provision_organization(
                session,
                scenario.principal,
                command,
                policy=scenario.policy if policy is None else policy,
            )
        finally:
            assert not session.in_transaction()


def counts(engine):
    with engine.connect() as connection:
        return tuple(
            connection.execute(select(func.count()).select_from(model)).scalar_one()
            for model in (
                Organization,
                OrganizationMembership,
                OrganizationProvisioningRequest,
            )
        )


def test_organization_and_initial_owner_commit_together(
    organization_engines, make_scenario
):
    scenario = make_scenario()
    result = call(organization_engines[1], scenario, scenario.command())
    assert result.created and result.owner_user_id == scenario.actor_id
    assert counts(organization_engines[0]) == (1, 1, 1)
    with organization_engines[0].connect() as connection:
        assert connection.execute(
            select(
                OrganizationMembership.user_id,
                OrganizationMembership.role,
                OrganizationMembership.status,
            ).where(OrganizationMembership.id == result.owner_membership_id)
        ).one() == (scenario.actor_id, "owner", "active")


def test_default_deny_has_no_organization_effect(organization_engines, make_scenario):
    scenario = make_scenario()
    with pytest.raises(OrganizationProvisioningDenied):
        call(
            organization_engines[1],
            scenario,
            scenario.command(),
            OrganizationProvisioningPolicy(),
        )
    assert counts(organization_engines[0]) == (0, 0, 0)


@pytest.mark.parametrize("status", ["suspended", "archived"])
def test_inactive_actor_cannot_create_organization(
    organization_engines, make_scenario, status
):
    scenario = make_scenario(status)
    with pytest.raises(AccountUnavailable):
        call(organization_engines[1], scenario, scenario.command())
    assert counts(organization_engines[0]) == (0, 0, 0)


def test_identical_retry_returns_initial_ids(organization_engines, make_scenario):
    scenario = make_scenario()
    command = scenario.command()
    first = call(organization_engines[1], scenario, command)
    second = call(organization_engines[1], scenario, command)
    assert first.created and not second.created
    assert (first.organization_id, first.owner_membership_id) == (
        second.organization_id,
        second.owner_membership_id,
    )
    assert counts(organization_engines[0]) == (1, 1, 1)


@pytest.mark.parametrize("field", ["name", "slug"])
def test_key_reuse_requires_same_payload(organization_engines, make_scenario, field):
    scenario = make_scenario()
    command = scenario.command()
    call(organization_engines[1], scenario, command)
    values = command.model_dump()
    values[field] = scenario.marker + "-changed"
    with pytest.raises(OrganizationIdempotencyConflict):
        call(
            organization_engines[1],
            scenario,
            OrganizationProvisionRequest.model_validate(values),
        )
    assert counts(organization_engines[0]) == (1, 1, 1)


def test_duplicate_slug_under_new_key_is_a_conflict(
    organization_engines, make_scenario
):
    scenario = make_scenario()
    call(organization_engines[1], scenario, scenario.command())
    with pytest.raises(OrganizationConflict):
        call(organization_engines[1], scenario, scenario.command())
    assert counts(organization_engines[0]) == (1, 1, 1)


def test_same_key_is_independent_for_distinct_actors(
    organization_engines, make_scenario
):
    first, second = make_scenario(), make_scenario()
    key = uuid4()
    results = [
        call(organization_engines[1], scenario, scenario.command(key=key))
        for scenario in (first, second)
    ]
    assert all(result.created for result in results)
    assert len({result.organization_id for result in results}) == 2
    assert counts(organization_engines[0]) == (2, 2, 2)


def test_eight_concurrent_same_actor_requests_have_one_initial_owner(
    organization_engines, make_scenario
):
    scenario = make_scenario()
    command = scenario.command()
    barrier = threading.Barrier(8)

    def run():
        barrier.wait(timeout=10)
        return call(organization_engines[1], scenario, command)

    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = [pool.submit(run) for _ in range(8)]
        results = [future.result(timeout=20) for future in futures]
    assert sum(result.created for result in results) == 1
    assert len({result.organization_id for result in results}) == 1
    assert len({result.owner_membership_id for result in results}) == 1
    assert counts(organization_engines[0]) == (1, 1, 1)


def test_concurrent_distinct_actors_cannot_share_slug(
    organization_engines, make_scenario
):
    first, second = make_scenario(), make_scenario()
    barrier = threading.Barrier(2)

    def run(scenario):
        barrier.wait(timeout=10)
        try:
            return call(
                organization_engines[1], scenario, scenario.command(slug=first.marker)
            )
        except OrganizationConflict:
            return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(run, (first, second)))
    assert sum(result is not None for result in results) == 1
    assert counts(organization_engines[0]) == (1, 1, 1)


@pytest.mark.parametrize(
    "method", ["create_organization", "create_initial_owner", "record_request"]
)
def test_failure_after_each_write_rolls_back_all_ownership_state(
    organization_engines, make_scenario, monkeypatch, method
):
    scenario = make_scenario()
    command = scenario.command()
    original = getattr(OrganizationRepository, method)

    def fault(self, *args):
        original(self, *args)
        raise OperationalError("synthetic failure", {}, Exception("private detail"))

    with monkeypatch.context() as patcher:
        patcher.setattr(OrganizationRepository, method, fault)
        with pytest.raises(OrganizationProvisioningUnavailable):
            call(organization_engines[1], scenario, command)
    assert counts(organization_engines[0]) == (0, 0, 0)
    assert call(organization_engines[1], scenario, command).created


def test_model_construct_cannot_bypass_request_validation(
    organization_engines, make_scenario
):
    scenario = make_scenario()
    request = OrganizationProvisionRequest.model_construct(
        request_key=uuid4(), name="Name", slug="UPPER"
    )
    with pytest.raises(InvalidOrganizationRequest):
        call(organization_engines[1], scenario, request)
    assert counts(organization_engines[0]) == (0, 0, 0)


def test_effective_permissions_and_actual_denials(organization_engines):
    allowed = {
        "SELECT": {
            ("users", "id"),
            ("users", "status"),
            ("user_identities", "issuer"),
            ("user_identities", "subject"),
            ("user_identities", "user_id"),
            ("organizations", "id"),
            ("organizations", "status"),
            *(
                ("organization_memberships", column)
                for column in ("id", "organization_id", "user_id", "role", "status")
            ),
            *(
                ("organization_provisioning_requests", column)
                for column in (
                    "creator_user_id",
                    "request_key",
                    "name",
                    "slug",
                    "organization_id",
                )
            ),
        },
        "INSERT": {
            ("users", "display_name"),
            *(
                ("user_identities", column)
                for column in ("user_id", "issuer", "subject")
            ),
            ("organizations", "name"),
            ("organizations", "slug"),
            *(
                ("organization_memberships", column)
                for column in ("organization_id", "user_id", "role")
            ),
            *(
                ("organization_provisioning_requests", column)
                for column in (
                    "creator_user_id",
                    "request_key",
                    "name",
                    "slug",
                    "organization_id",
                )
            ),
        },
        "UPDATE": {("users", "display_name")},
    }
    with organization_engines[1].connect() as connection:
        for table in Base.metadata.tables.values():
            for column in table.columns:
                for action in ("SELECT", "INSERT", "UPDATE", "REFERENCES"):
                    assert connection.execute(
                        text(
                            "SELECT has_column_privilege(current_user,:table,:column,:action)"
                        ),
                        {
                            "table": f"app.{table.name}",
                            "column": column.name,
                            "action": action,
                        },
                    ).scalar_one() == (
                        (table.name, column.name) in allowed.get(action, set())
                    )
            for action in ("SELECT", "INSERT", "UPDATE", "DELETE", "TRUNCATE"):
                assert not connection.execute(
                    text("SELECT has_table_privilege(current_user,:table,:action)"),
                    {"table": f"app.{table.name}", "action": action},
                ).scalar_one()
    for statement in (
        "SELECT contact_email FROM app.organizations",
        "SELECT id FROM app.organization_provisioning_requests",
        "SELECT id FROM app.producer_credentials",
        "INSERT INTO app.organizations(name,slug,status) VALUES ('Denied','denied','active')",
        "UPDATE app.organization_memberships SET role='admin' WHERE false",
        "UPDATE app.users SET status='suspended' WHERE false",
        "DELETE FROM app.organization_provisioning_requests WHERE false",
    ):
        with organization_engines[1].connect() as connection:
            with pytest.raises(DBAPIError) as failure:
                connection.execute(text(statement))
            assert failure.value.orig.sqlstate == "42501"
