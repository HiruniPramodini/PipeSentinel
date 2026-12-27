"""Prepared live provisioning tests: exact-target grant/write approval required.

No DDL or grants are executed here. Positive commands use runtime credentials;
migrator performs only approved synthetic setup, inspection and narrowly scoped
cleanup. Do not enable this module until its INSERTs and committed test writes are
separately approved. Existing read-only runtime permissions are insufficient.
"""

import os
import threading
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from uuid import uuid4

import pytest
from _organization_contract import assert_isolated_head, require_head_approval
from sqlalchemy import create_engine, delete, func, insert, inspect, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError, OperationalError
from sqlalchemy.orm import Session

from pipesentinel.identity.errors import (
    AccountProvisioningUnavailable,
    AccountUnavailable,
    ProvisioningDenied,
)
from pipesentinel.identity.models import OrganizationMembership, User, UserIdentity
from pipesentinel.identity.principal import VerifiedPrincipal
from pipesentinel.identity.provisioning_policy import ProvisioningPolicy
from pipesentinel.identity.repository import IdentityRepository
from pipesentinel.identity.services import provision_account
from pipesentinel.platform.database import models  # noqa: F401
from pipesentinel.platform.database.base import Base
from pipesentinel.platform.database.safety import validate_test_targets

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module")
def provisioning_engines() -> Iterator[tuple[Engine, Engine]]:
    if os.environ.get("PIPESENTINEL_TEST_PROVISIONING_APPROVED") != "pipesentinel_test":
        pytest.skip(
            "Separate exact-target INSERT and committed test-write approval required"
        )
    migration = os.environ.get("PIPESENTINEL_TEST_MIGRATION_DATABASE_URL")
    runtime = os.environ.get("PIPESENTINEL_TEST_DATABASE_URL")
    if not migration or not runtime:
        pytest.fail("Explicit test URLs required after provisioning-test approval")
    require_head_approval()
    urls = validate_test_targets(
        migration, runtime, os.environ.get("PIPESENTINEL_TEST_ALLOW_SCHEMA_CHANGES")
    )
    assert all(
        url.database == "pipesentinel_test" and url.port == 15432 for url in urls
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
                        "SELECT rolsuper OR rolcreatedb OR rolcreaterole OR "
                        "rolreplication OR rolbypassrls FROM pg_roles WHERE rolname=current_user"
                    )
                ).scalar_one()
        with engines[0].connect() as connection:
            assert (
                connection.execute(
                    text(
                        "SELECT pg_get_userbyid(datdba) FROM pg_database "
                        "WHERE datname=current_database()"
                    )
                ).scalar_one()
                == "pipesentinel_admin"
            )
            assert not connection.execute(
                text(
                    "SELECT 1 FROM pg_auth_members WHERE member IN "
                    "(SELECT oid FROM pg_roles WHERE rolname IN "
                    "('pipesentinel_app','pipesentinel_migrator'))"
                )
            ).all()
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
            assert connection.execute(
                text("SELECT version_num FROM app.alembic_version")
            ).scalars().all() == ["0002_org_provisioning"]
            assert (
                connection.execute(
                    text(
                        "SELECT pg_get_userbyid(nspowner) FROM pg_namespace WHERE nspname='app'"
                    )
                ).scalar_one()
                == "pipesentinel_migrator"
            )
            assert set(inspect(connection).get_table_names(schema="app")) == {
                table.name for table in Base.metadata.tables.values()
            } | {"alembic_version"}
            for table in Base.metadata.sorted_tables:
                assert (
                    connection.execute(
                        select(func.count()).select_from(table)
                    ).scalar_one()
                    == 0
                ), "Unexpected test data; stop"
        # Fail instead of skipping if approval is set without the required grants.
        with engines[1].connect() as connection:
            for table, column in (
                ("users", "display_name"),
                ("user_identities", "user_id"),
                ("user_identities", "issuer"),
                ("user_identities", "subject"),
            ):
                assert connection.execute(
                    text(
                        "SELECT has_column_privilege(current_user,:table,:column,'INSERT')"
                    ),
                    {"table": f"app.{table}", "column": column},
                ).scalar_one()
        assert_isolated_head(engines[0], engines[1], Base.metadata)
        yield engines[0], engines[1]
    finally:
        for engine in engines:
            engine.dispose()


@dataclass(frozen=True)
class Scenario:
    principal: VerifiedPrincipal
    prefix: str

    @property
    def policy(self):
        return ProvisioningPolicy(frozenset({self.principal}))


def scenario_user_ids(connection, scenario):
    named = set(
        connection.scalars(
            select(User.id).where(User.display_name.startswith(scenario.prefix))
        )
    )
    mapped = set(
        connection.scalars(
            select(UserIdentity.user_id).where(
                UserIdentity.issuer == scenario.principal.issuer
            )
        )
    )
    return named | mapped


@pytest.fixture
def scenario(provisioning_engines):
    marker = f"provisioning-{uuid4().hex}-"
    value = Scenario(
        VerifiedPrincipal(f"https://provisioning.example/{marker}", "human"), marker
    )
    try:
        yield value
    finally:
        # Only this test's random namespace and known synthetic users are removed.
        # FK RESTRICT stops unexpected references; never broaden cleanup on failure.
        with provisioning_engines[0].begin() as connection:
            assert connection.execute(
                text("SELECT current_database()")
            ).scalar_one() == ("pipesentinel_test")
            ids = scenario_user_ids(connection, value)
            if ids:
                connection.execute(
                    delete(UserIdentity).where(
                        UserIdentity.user_id.in_(ids),
                        UserIdentity.issuer == value.principal.issuer,
                    )
                )
                connection.execute(delete(User).where(User.id.in_(ids)))


def call_provision(engine, scenario, *, name=None, policy=None):
    with Session(bind=engine, autoflush=False) as session:
        try:
            return provision_account(
                session,
                scenario.principal,
                name or f"{scenario.prefix}name",
                policy=scenario.policy if policy is None else policy,
            )
        finally:
            assert not session.in_transaction()


def counts(engine, scenario):
    with engine.connect() as connection:
        return (
            len(scenario_user_ids(connection, scenario)),
            connection.execute(
                select(func.count())
                .select_from(UserIdentity)
                .where(UserIdentity.issuer == scenario.principal.issuer)
            ).scalar_one(),
            connection.execute(
                select(func.count()).select_from(OrganizationMembership)
            ).scalar_one(),
        )


def seed_account(engine, scenario, *, status="active"):
    with engine.begin() as connection:
        user_id = connection.execute(
            insert(User)
            .values(
                display_name=f"{scenario.prefix}original",
                email="shared@example.invalid",
                status=status,
            )
            .returning(User.id)
        ).scalar_one()
        connection.execute(
            insert(UserIdentity).values(
                user_id=user_id,
                issuer=scenario.principal.issuer,
                subject=scenario.principal.subject,
            )
        )
    return user_id


def test_runtime_provisioning_commits_user_and_identity_without_membership(
    provisioning_engines,
    scenario,
):
    result = call_provision(provisioning_engines[1], scenario)
    assert result.created
    assert counts(provisioning_engines[0], scenario) == (1, 1, 0)
    with provisioning_engines[0].connect() as connection:
        assert connection.execute(
            select(User.status, User.email).where(User.id == result.user_id)
        ).one() == ("active", None)


def test_runtime_policy_denial_leaves_no_records(provisioning_engines, scenario):
    with pytest.raises(ProvisioningDenied):
        call_provision(provisioning_engines[1], scenario, policy=ProvisioningPolicy())
    assert counts(provisioning_engines[0], scenario) == (0, 0, 0)


def test_runtime_lost_response_retry_preserves_account_profile(
    provisioning_engines, scenario
):
    first = call_provision(provisioning_engines[1], scenario)
    second = call_provision(
        provisioning_engines[1], scenario, name="Ignored replacement"
    )
    assert first.created and not second.created and first.user_id == second.user_id
    assert counts(provisioning_engines[0], scenario) == (1, 1, 0)
    with provisioning_engines[0].connect() as connection:
        assert (
            connection.execute(
                select(User.display_name).where(User.id == first.user_id)
            ).scalar_one()
            == f"{scenario.prefix}name"
        )


def test_runtime_existing_identity_is_not_a_profile_update(
    provisioning_engines, scenario
):
    user_id = seed_account(provisioning_engines[0], scenario)
    result = call_provision(
        provisioning_engines[1], scenario, name="Ignored replacement"
    )
    assert result.user_id == user_id and not result.created
    with provisioning_engines[0].connect() as connection:
        assert connection.execute(
            select(User.display_name, User.email).where(User.id == user_id)
        ).one() == (f"{scenario.prefix}original", "shared@example.invalid")
    assert counts(provisioning_engines[0], scenario) == (1, 1, 0)


@pytest.mark.parametrize("status", ["suspended", "archived"])
def test_runtime_inactive_identity_is_not_reactivated(
    provisioning_engines, scenario, status
):
    user_id = seed_account(provisioning_engines[0], scenario, status=status)
    with pytest.raises(AccountUnavailable):
        call_provision(provisioning_engines[1], scenario)
    assert counts(provisioning_engines[0], scenario) == (1, 1, 0)
    with provisioning_engines[0].connect() as connection:
        assert (
            connection.execute(
                select(User.status).where(User.id == user_id)
            ).scalar_one()
            == status
        )


@pytest.mark.parametrize("fault_point", ["after_user", "after_identity"])
def test_runtime_failure_rolls_back_all_rows_and_allows_retry(
    provisioning_engines,
    scenario,
    monkeypatch,
    fault_point,
):
    method_name = "create_user" if fault_point == "after_user" else "insert_identity"
    original = getattr(IdentityRepository, method_name)

    def fail_after_write(self, *args):
        original(self, *args)
        raise OperationalError("synthetic fault", {}, Exception("private detail"))

    with monkeypatch.context() as patcher:
        patcher.setattr(IdentityRepository, method_name, fail_after_write)
        with pytest.raises(AccountProvisioningUnavailable):
            call_provision(provisioning_engines[1], scenario)
    assert counts(provisioning_engines[0], scenario) == (0, 0, 0)
    assert call_provision(provisioning_engines[1], scenario).created
    assert counts(provisioning_engines[0], scenario) == (1, 1, 0)


def test_eight_concurrent_runtime_requests_leave_one_account_and_no_orphans(
    provisioning_engines,
    scenario,
    monkeypatch,
):
    barrier = threading.Barrier(8)
    local = threading.local()
    original_find = IdentityRepository.find_account
    original_insert = IdentityRepository.insert_identity
    errors = []
    error_lock = threading.Lock()

    def simultaneous_absence(self, issuer, subject):
        result = original_find(self, issuer, subject)
        if not getattr(local, "queried", False):
            local.queried = True
            assert result is None
            barrier.wait(timeout=10)
        return result

    def observe_conflict(self, *args):
        try:
            return original_insert(self, *args)
        except IntegrityError as error:
            with error_lock:
                errors.append((error.orig.sqlstate, error.orig.diag.constraint_name))
            raise

    with monkeypatch.context() as patcher:
        patcher.setattr(IdentityRepository, "find_account", simultaneous_absence)
        patcher.setattr(IdentityRepository, "insert_identity", observe_conflict)
        with ThreadPoolExecutor(max_workers=8) as pool:
            futures = [
                pool.submit(
                    call_provision,
                    provisioning_engines[1],
                    scenario,
                    name=f"{scenario.prefix}contender-{index}",
                )
                for index in range(8)
            ]
            results = [future.result(timeout=20) for future in futures]
    assert len({result.user_id for result in results}) == 1
    assert sum(result.created for result in results) == 1
    assert errors == [("23505", "uq_user_identities_issuer_subject")] * 7
    assert counts(provisioning_engines[0], scenario) == (1, 1, 0)


def test_rolled_back_inserting_competitor_allows_waiting_runtime_request(
    provisioning_engines,
    scenario,
    monkeypatch,
):
    barrier = threading.Barrier(2)
    local = threading.local()
    inserted = threading.Event()
    contender_attempting = threading.Event()
    original_find = IdentityRepository.find_account
    original_insert = IdentityRepository.insert_identity

    def both_observe_absence(self, issuer, subject):
        result = original_find(self, issuer, subject)
        assert result is None
        barrier.wait(timeout=10)
        return result

    def fail_leader(self, *args):
        if local.leader:
            original_insert(self, *args)
            inserted.set()
            assert contender_attempting.wait(timeout=10)
            raise OperationalError(
                "synthetic rollback", {}, Exception("private detail")
            )
        assert inserted.wait(timeout=10)
        contender_attempting.set()
        return original_insert(self, *args)

    def run(leader):
        local.leader = leader
        return call_provision(provisioning_engines[1], scenario)

    with monkeypatch.context() as patcher:
        patcher.setattr(IdentityRepository, "find_account", both_observe_absence)
        patcher.setattr(IdentityRepository, "insert_identity", fail_leader)
        with ThreadPoolExecutor(max_workers=2) as pool:
            first, second = pool.submit(run, True), pool.submit(run, False)
            with pytest.raises(AccountProvisioningUnavailable):
                first.result(timeout=20)
            assert second.result(timeout=20).created
    assert counts(provisioning_engines[0], scenario) == (1, 1, 0)


def test_contact_email_never_selects_a_different_identity(
    provisioning_engines, scenario
):
    existing = seed_account(provisioning_engines[0], scenario)
    other = Scenario(
        VerifiedPrincipal(scenario.principal.issuer, "another-human"), scenario.prefix
    )
    result = call_provision(
        provisioning_engines[1], other, name="shared@example.invalid"
    )
    assert result.created and result.user_id != existing
    assert counts(provisioning_engines[0], scenario) == (2, 2, 0)
    with provisioning_engines[0].connect() as connection:
        assert (
            connection.execute(
                select(User.email).where(User.id == result.user_id)
            ).scalar_one()
            is None
        )
