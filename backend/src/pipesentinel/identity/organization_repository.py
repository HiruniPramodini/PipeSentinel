"""Narrow organization persistence; no commits, policy or unscoped list helpers."""

from dataclasses import dataclass
from typing import cast
from uuid import UUID

from sqlalchemy import Table, insert, select, text
from sqlalchemy.orm import Session

from pipesentinel.identity.models import (
    Organization,
    OrganizationMembership,
    OrganizationProvisioningRequest,
)
from pipesentinel.identity.organization_schemas import OrganizationProvisionRequest
from pipesentinel.identity.repository import IdentityAccountRecord


@dataclass(frozen=True, slots=True)
class OrganizationRequestRecord:
    name: str
    slug: str
    organization_id: UUID
    organization_status: str | None
    membership_id: UUID | None
    member_user_id: UUID | None
    membership_role: str | None
    membership_status: str | None


class OrganizationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def lock_actor(self, user_id: UUID) -> IdentityAccountRecord:
        row = self._session.execute(
            text("SELECT id, status FROM app.lock_provisioning_actor(:actor_id)"),
            {"actor_id": user_id},
        ).one_or_none()
        return IdentityAccountRecord(
            user_id, row[0] if row else None, row[1] if row else None
        )

    def find_request(
        self, actor_id: UUID, key: UUID
    ) -> OrganizationRequestRecord | None:
        receipt = OrganizationProvisioningRequest
        row = self._session.execute(
            select(
                receipt.name,
                receipt.slug,
                receipt.organization_id,
                Organization.status,
                OrganizationMembership.id,
                OrganizationMembership.user_id,
                OrganizationMembership.role,
                OrganizationMembership.status,
            )
            .select_from(receipt)
            .outerjoin(Organization, Organization.id == receipt.organization_id)
            .outerjoin(
                OrganizationMembership,
                (
                    (OrganizationMembership.organization_id == receipt.organization_id)
                    & (OrganizationMembership.user_id == receipt.creator_user_id)
                ),
            )
            .where(receipt.creator_user_id == actor_id, receipt.request_key == key)
        ).one_or_none()
        return OrganizationRequestRecord(*row) if row else None

    def create_organization(self, request: OrganizationProvisionRequest) -> UUID:
        return self._session.execute(
            insert(cast(Table, Organization.__table__))
            .values(name=request.name, slug=request.slug)
            .returning(Organization.id)
        ).scalar_one()

    def create_initial_owner(self, organization_id: UUID, actor_id: UUID) -> UUID:
        return self._session.execute(
            insert(cast(Table, OrganizationMembership.__table__))
            .values(organization_id=organization_id, user_id=actor_id, role="owner")
            .returning(OrganizationMembership.id)
        ).scalar_one()

    def record_request(
        self,
        actor_id: UUID,
        organization_id: UUID,
        request: OrganizationProvisionRequest,
    ) -> None:
        self._session.execute(
            insert(cast(Table, OrganizationProvisioningRequest.__table__))
            .inline()
            .values(
                creator_user_id=actor_id,
                request_key=request.request_key,
                name=request.name,
                slug=request.slug,
                organization_id=organization_id,
            )
        )
