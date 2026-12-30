"""One-statement, narrow read snapshots for workspace authorization assessments."""

from dataclasses import dataclass
from uuid import UUID

from sqlalchemy import and_, select
from sqlalchemy.orm import Session

from pipesentinel.identity.errors import InvalidIdentityState
from pipesentinel.identity.models import (
    Organization,
    OrganizationMembership,
    User,
    UserIdentity,
    Workspace,
    WorkspaceMembership,
)
from pipesentinel.identity.principal import VerifiedPrincipal
from pipesentinel.identity.workspace_action_policy import (
    _WorkspaceAuthorizationEvidence,
)
from pipesentinel.identity.workspace_actions import (
    PipelineDetail,
    PipelineListItem,
    WorkspaceAction,
    WorkspaceAssessmentRequest,
)
from pipesentinel.registry.models import Pipeline

_EVIDENCE_COLUMNS = (
    "mapped_user_id",
    "user_id",
    "user_status",
    "organization_id",
    "organization_status",
    "organization_membership_id",
    "membership_organization_id",
    "membership_user_id",
    "organization_role",
    "membership_status",
    "workspace_id",
    "workspace_organization_id",
    "workspace_is_active",
    "workspace_name",
    "workspace_slug",
    "workspace_description",
    "grant_organization_id",
    "grant_workspace_id",
    "grant_organization_membership_id",
    "grant_role",
    "grant_status",
)


@dataclass(frozen=True, slots=True)
class _WorkspaceResolution:
    evidence: _WorkspaceAuthorizationEvidence
    pipeline_detail: PipelineDetail | None = None
    pipeline_inactive: bool = False
    pipeline_list: tuple[PipelineListItem, ...] | None = None


def _evidence_columns():
    return (
        UserIdentity.user_id.label("mapped_user_id"),
        User.id.label("user_id"),
        User.status.label("user_status"),
        Organization.id.label("organization_id"),
        Organization.status.label("organization_status"),
        OrganizationMembership.id.label("organization_membership_id"),
        OrganizationMembership.organization_id.label("membership_organization_id"),
        OrganizationMembership.user_id.label("membership_user_id"),
        OrganizationMembership.role.label("organization_role"),
        OrganizationMembership.status.label("membership_status"),
        Workspace.id.label("workspace_id"),
        Workspace.organization_id.label("workspace_organization_id"),
        Workspace.is_active.label("workspace_is_active"),
        Workspace.name.label("workspace_name"),
        Workspace.slug.label("workspace_slug"),
        Workspace.description.label("workspace_description"),
        WorkspaceMembership.organization_id.label("grant_organization_id"),
        WorkspaceMembership.workspace_id.label("grant_workspace_id"),
        WorkspaceMembership.organization_membership_id.label(
            "grant_organization_membership_id"
        ),
        WorkspaceMembership.role.label("grant_role"),
        WorkspaceMembership.status.label("grant_status"),
    )


class WorkspaceActionRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def resolve(
        self,
        principal: VerifiedPrincipal,
        request: WorkspaceAssessmentRequest,
        action: WorkspaceAction,
    ) -> _WorkspaceResolution | None:
        statement = (
            select(*_evidence_columns())
            .select_from(UserIdentity)
            .outerjoin(User, User.id == UserIdentity.user_id)
            .outerjoin(Organization, Organization.id == request.organization_id)
            .outerjoin(
                OrganizationMembership,
                and_(
                    OrganizationMembership.organization_id == Organization.id,
                    OrganizationMembership.user_id == User.id,
                ),
            )
            .outerjoin(
                Workspace,
                and_(
                    Workspace.id == request.workspace_id,
                    Workspace.organization_id == Organization.id,
                ),
            )
            .outerjoin(
                WorkspaceMembership,
                and_(
                    WorkspaceMembership.organization_id == Organization.id,
                    WorkspaceMembership.workspace_id == Workspace.id,
                    WorkspaceMembership.organization_membership_id
                    == OrganizationMembership.id,
                ),
            )
            .where(
                UserIdentity.issuer == principal.issuer,
                UserIdentity.subject == principal.subject,
            )
        )
        pipeline_mode = action in {
            WorkspaceAction.PIPELINE_LIST,
            WorkspaceAction.PIPELINE_VIEW_DETAILS,
        }
        if action == WorkspaceAction.PIPELINE_LIST:
            statement = (
                statement.add_columns(
                    Pipeline.id.label("pipeline_id"),
                    Pipeline.external_id.label("pipeline_external_id"),
                    Pipeline.name.label("pipeline_name"),
                    Pipeline.slug.label("pipeline_slug"),
                    Pipeline.pipeline_type.label("pipeline_type"),
                )
                .outerjoin(
                    Pipeline,
                    and_(
                        Pipeline.organization_id == Organization.id,
                        Pipeline.workspace_id == Workspace.id,
                        Pipeline.is_active.is_(True),
                    ),
                )
                .order_by(Pipeline.id)
                .limit(request.page_size)
                .offset(request.offset)
            )
        elif action == WorkspaceAction.PIPELINE_VIEW_DETAILS:
            statement = (
                statement.add_columns(
                    Pipeline.id.label("pipeline_id"),
                    Pipeline.external_id.label("pipeline_external_id"),
                    Pipeline.name.label("pipeline_name"),
                    Pipeline.slug.label("pipeline_slug"),
                    Pipeline.pipeline_type.label("pipeline_type"),
                    Pipeline.description.label("pipeline_description"),
                    Pipeline.is_active.label("pipeline_is_active"),
                )
                .outerjoin(
                    Pipeline,
                    and_(
                        Pipeline.id == request.pipeline_id,
                        Pipeline.organization_id == Organization.id,
                        Pipeline.workspace_id == Workspace.id,
                    ),
                )
                .limit(2)
            )
        elif not pipeline_mode:
            statement = statement.limit(2)

        with self._session.no_autoflush:
            rows = self._session.execute(statement).all()
        if not rows:
            return None
        if action != WorkspaceAction.PIPELINE_LIST and len(rows) != 1:
            raise InvalidIdentityState

        evidence_values = {name: rows[0]._mapping[name] for name in _EVIDENCE_COLUMNS}
        for row in rows[1:]:
            if any(
                row._mapping[name] != evidence_values[name]
                for name in _EVIDENCE_COLUMNS
            ):
                raise InvalidIdentityState
        evidence = _WorkspaceAuthorizationEvidence(**evidence_values)

        if action == WorkspaceAction.PIPELINE_LIST:
            pipeline_ids = [row._mapping["pipeline_id"] for row in rows]
            if len(set(pipeline_ids)) != len(pipeline_ids):
                # Identical duplicate joins can otherwise look like an ordinary
                # page and hide duplicate identity, membership, or grant rows.
                raise InvalidIdentityState
            items = tuple(
                PipelineListItem(
                    id=row._mapping["pipeline_id"],
                    external_id=row._mapping["pipeline_external_id"],
                    name=row._mapping["pipeline_name"],
                    slug=row._mapping["pipeline_slug"],
                    pipeline_type=row._mapping["pipeline_type"],
                )
                for row in rows
                if row._mapping["pipeline_id"] is not None
            )
            if any(
                not isinstance(item.id, UUID)
                or not all(
                    isinstance(value, str)
                    for value in (
                        item.external_id,
                        item.name,
                        item.slug,
                        item.pipeline_type,
                    )
                )
                for item in items
            ):
                raise InvalidIdentityState
            return _WorkspaceResolution(evidence, pipeline_list=items)
        if action == WorkspaceAction.PIPELINE_VIEW_DETAILS:
            mapping = rows[0]._mapping
            pipeline_id = mapping["pipeline_id"]
            if pipeline_id is None:
                return _WorkspaceResolution(evidence)
            if not isinstance(pipeline_id, UUID):
                raise InvalidIdentityState
            if not isinstance(mapping["pipeline_is_active"], bool):
                raise InvalidIdentityState
            if not mapping["pipeline_is_active"]:
                return _WorkspaceResolution(evidence, pipeline_inactive=True)
            values = (
                mapping["pipeline_external_id"],
                mapping["pipeline_name"],
                mapping["pipeline_slug"],
                mapping["pipeline_type"],
            )
            if not all(isinstance(value, str) and value for value in values):
                raise InvalidIdentityState
            if mapping["pipeline_description"] is not None and not isinstance(
                mapping["pipeline_description"], str
            ):
                raise InvalidIdentityState
            detail = PipelineDetail(
                id=pipeline_id,
                external_id=values[0],
                name=values[1],
                slug=values[2],
                pipeline_type=values[3],
                description=mapping["pipeline_description"],
            )
            return _WorkspaceResolution(evidence, pipeline_detail=detail)
        return _WorkspaceResolution(evidence)


__all__ = ["WorkspaceActionRepository"]
