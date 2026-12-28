"""Assessment contracts, not executable commands or reusable authorization grants."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class OrganizationAction(StrEnum):
    METADATA_READ = "organization.metadata.read"
    METADATA_UPDATE = "organization.metadata.update"
    DIRECTORY_READ = "organization.member_directory.read"
    MEMBER_ADD = "membership.member.add"
    MEMBER_REMOVE = "membership.member.remove"
    ADMIN_PROMOTE = "membership.admin.promote"
    ADMIN_DEMOTE = "membership.admin.demote"
    ADMIN_REMOVE = "membership.admin.remove"
    SELF_LEAVE = "membership.self.leave"
    SELF_ROLE_CHANGE = "membership.self.role_change"
    OWNER_ADD = "membership.owner.add"
    OWNER_CHANGE = "membership.owner.demote_or_remove"
    OWNERSHIP_TRANSFER = "organization.ownership.transfer"
    ORGANIZATION_DELETE = "organization.delete"
    MEMBERSHIP_LIFECYCLE = "membership.lifecycle.restore_or_suspend"
    ACCOUNT_STATUS = "account.status.manage"
    IDENTITY_LINK = "identity.link"
    WORKSPACE_CREATE = "workspace.create"
    WORKSPACE_GRANT_MANAGE = "workspace.grant.manage"
    WORKSPACE_SELF_GRANT = "workspace.grant.self_grant"
    PIPELINE_READ = "pipeline.read"
    PIPELINE_MUTATE = "pipeline.mutate"
    INCIDENT_READ = "incident.read"
    INCIDENT_MUTATE = "incident.mutate"
    PRODUCER_CREDENTIAL_MANAGE = "producer.credentials.manage"
    OBSERVATIONS_SUBMIT = "observations.submit"


class AssessmentDecision(StrEnum):
    ALLOW = "allow"
    DENY = "deny"
    DEFERRED = "deferred"


class AssessmentReason(StrEnum):
    ELIGIBLE = "eligible"
    INVALID_REQUEST = "invalid_request"
    UNKNOWN_ACTION = "unknown_action"
    UNTRUSTED_PRINCIPAL = "untrusted_principal"
    INVALID_EVIDENCE = "invalid_evidence"
    ACCOUNT_MISSING = "account_missing"
    ACTOR_INACTIVE = "actor_inactive"
    ORGANIZATION_MISSING = "organization_missing"
    ORGANIZATION_INACTIVE = "organization_inactive"
    MEMBERSHIP_MISSING = "membership_missing"
    MEMBERSHIP_INACTIVE = "membership_inactive"
    ROLE_DENIED = "role_denied"
    TARGET_UNAVAILABLE = "target_unavailable"
    TARGET_INACTIVE = "target_inactive"
    SELF_ACTION_DENIED = "self_action_denied"
    PROTECTED_FIELDS = "protected_fields"
    WORKFLOW_DEFERRED = "workflow_deferred"
    WORKSPACE_EVIDENCE_UNAVAILABLE = "workspace_evidence_unavailable"
    PRINCIPAL_KIND_DENIED = "principal_kind_denied"


class OrganizationAssessmentRequest(BaseModel):
    """Untrusted selectors/intended changes only. Roles/statuses are never evidence."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    action: str = Field(min_length=1, max_length=128)
    organization_id: UUID
    target_membership_id: UUID | None = None
    target_user_id: UUID | None = None
    requested_role: str | None = Field(default=None, min_length=1, max_length=20)
    changed_fields: frozenset[str] = frozenset()

    @field_validator("organization_id", "target_membership_id", "target_user_id")
    @classmethod
    def nonzero_uuid(cls, value: UUID | None) -> UUID | None:
        if value is not None and value.int == 0:
            raise ValueError("Nonzero identifier required")
        return value

    @field_validator("changed_fields")
    @classmethod
    def bounded_fields(cls, value: frozenset[str]) -> frozenset[str]:
        if len(value) > 8 or any(not 1 <= len(field) <= 64 for field in value):
            raise ValueError("Invalid field selection")
        return value


@dataclass(frozen=True, slots=True)
class OrganizationAssessment:
    """Diagnostic eligibility snapshot only; contains no actor/target data or grant."""

    decision: AssessmentDecision
    reason: AssessmentReason  # Internal only; do not expose in a future HTTP adapter.

    @property
    def operation_available(self) -> Literal[False]:
        return False

    @property
    def safe_code(self) -> str:
        if self.decision == AssessmentDecision.ALLOW:
            return "organization_assessment_eligible"
        if self.decision == AssessmentDecision.DEFERRED:
            return "organization_workflow_deferred"
        return "organization_assessment_denied"

    def __bool__(self) -> bool:
        raise TypeError("Assessment is not an executable authorization grant")


class OrganizationAssessmentUnavailable(Exception):
    def __init__(self) -> None:
        super().__init__("organization_assessment_unavailable")


MEMBERSHIP_TARGET_ACTIONS = frozenset(
    {
        OrganizationAction.MEMBER_REMOVE,
        OrganizationAction.ADMIN_PROMOTE,
        OrganizationAction.ADMIN_DEMOTE,
        OrganizationAction.ADMIN_REMOVE,
        OrganizationAction.SELF_LEAVE,
        OrganizationAction.SELF_ROLE_CHANGE,
        OrganizationAction.OWNER_ADD,
        OrganizationAction.OWNER_CHANGE,
        OrganizationAction.OWNERSHIP_TRANSFER,
        OrganizationAction.MEMBERSHIP_LIFECYCLE,
    }
)


@dataclass(frozen=True, slots=True)
class _OrganizationEvidence:
    """Private repository projection; never an accepted public service argument.

    Python privacy/immutability is not a boundary against malicious in-process code.
    Only the resolver-backed service may supply evidence to the private evaluator.
    """

    mapped_user_id: UUID | None
    actor_user_id: UUID | None
    actor_status: str | None
    organization_id: UUID | None
    organization_status: str | None
    actor_membership_id: UUID | None
    actor_member_org_id: UUID | None
    actor_member_user_id: UUID | None
    actor_role: str | None
    actor_member_status: str | None
    target_membership_id: UUID | None = None
    target_org_id: UUID | None = None
    target_member_user_id: UUID | None = None
    target_role: str | None = None
    target_member_status: str | None = None
    target_user_id: UUID | None = None
    target_user_status: str | None = None
    candidate_membership_id: UUID | None = None
