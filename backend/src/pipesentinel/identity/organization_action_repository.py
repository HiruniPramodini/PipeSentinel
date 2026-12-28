"""One bounded evidence SELECT; no writers, directory listing or lock expansion."""

from sqlalchemy import and_, select
from sqlalchemy.orm import Session, aliased

from pipesentinel.identity.errors import InvalidIdentityState
from pipesentinel.identity.models import (
    Organization,
    OrganizationMembership,
    User,
    UserIdentity,
)
from pipesentinel.identity.organization_actions import (
    MEMBERSHIP_TARGET_ACTIONS,
    OrganizationAction,
    OrganizationAssessmentRequest,
    _OrganizationEvidence,
)
from pipesentinel.identity.principal import VerifiedPrincipal


class OrganizationActionRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def resolve(
        self,
        principal: VerifiedPrincipal,
        command: OrganizationAssessmentRequest,
        action: OrganizationAction,
    ) -> _OrganizationEvidence | None:
        actor_membership = aliased(OrganizationMembership)
        statement = (
            select(
                UserIdentity.user_id.label("mapped_user_id"),
                User.id.label("actor_user_id"),
                User.status.label("actor_status"),
                Organization.id.label("organization_id"),
                Organization.status.label("organization_status"),
                actor_membership.id.label("actor_membership_id"),
                actor_membership.organization_id.label("actor_member_org_id"),
                actor_membership.user_id.label("actor_member_user_id"),
                actor_membership.role.label("actor_role"),
                actor_membership.status.label("actor_member_status"),
            )
            .select_from(UserIdentity)
            .outerjoin(User, User.id == UserIdentity.user_id)
            .outerjoin(Organization, Organization.id == command.organization_id)
            .outerjoin(
                actor_membership,
                and_(
                    actor_membership.organization_id == command.organization_id,
                    actor_membership.user_id == User.id,
                ),
            )
            .where(
                UserIdentity.issuer == principal.issuer,
                UserIdentity.subject == principal.subject,
            )
        )
        actor_eligible = and_(
            User.status == "active",
            Organization.status == "active",
            actor_membership.status == "active",
            actor_membership.role.in_(("owner", "admin", "member")),
        )
        if action in MEMBERSHIP_TARGET_ACTIONS:
            target = aliased(OrganizationMembership)
            target_user = aliased(User)
            statement = (
                statement.add_columns(
                    target.id.label("target_membership_id"),
                    target.organization_id.label("target_org_id"),
                    target.user_id.label("target_member_user_id"),
                    target.role.label("target_role"),
                    target.status.label("target_member_status"),
                    target_user.id.label("target_user_id"),
                    target_user.status.label("target_user_status"),
                )
                .outerjoin(
                    target,
                    and_(
                        target.id == command.target_membership_id,
                        target.organization_id == command.organization_id,
                        actor_eligible,
                    ),
                )
                .outerjoin(target_user, target_user.id == target.user_id)
            )
        elif action == OrganizationAction.MEMBER_ADD:
            candidate = aliased(User)
            candidate_membership = aliased(OrganizationMembership)
            statement = (
                statement.add_columns(
                    candidate.id.label("target_user_id"),
                    candidate.status.label("target_user_status"),
                    candidate_membership.id.label("candidate_membership_id"),
                )
                .outerjoin(
                    candidate,
                    and_(candidate.id == command.target_user_id, actor_eligible),
                )
                .outerjoin(
                    candidate_membership,
                    and_(
                        candidate_membership.user_id == candidate.id,
                        candidate_membership.organization_id == command.organization_id,
                    ),
                )
            )
        with self._session.no_autoflush:
            rows = self._session.execute(statement.limit(2)).all()
        if not rows:
            return None
        if len(rows) != 1:
            raise InvalidIdentityState
        return _OrganizationEvidence(**rows[0]._mapping)
