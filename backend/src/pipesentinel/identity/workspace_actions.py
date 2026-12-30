"""Workspace assessment contracts and exact read response projections."""

from dataclasses import dataclass
from enum import StrEnum
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

from pipesentinel.identity.organization_actions import AssessmentDecision


class WorkspaceAction(StrEnum):
    VIEW_DETAILS = "workspace.view_details"
    VIEW_CONFIGURATION = "workspace.view_configuration"
    PIPELINE_LIST = "pipeline.list"
    PIPELINE_VIEW_DETAILS = "pipeline.view_details"
    PIPELINE_VIEW_CONFIGURATION = "pipeline.view_configuration"
    PIPELINE_VIEW_METRICS = "pipeline.view_metrics"
    PIPELINE_CREATE = "pipeline.create"
    PIPELINE_UPDATE_METADATA = "pipeline.update_metadata"
    PIPELINE_UPDATE_CONFIGURATION = "pipeline.update_configuration"
    PIPELINE_PAUSE = "pipeline.pause"
    PIPELINE_RESUME = "pipeline.resume"
    PIPELINE_TRIGGER_EXECUTION = "pipeline.trigger_execution"
    PIPELINE_DELETE = "pipeline.delete"
    INCIDENT_VIEW_DETAILS = "incident.view_details"
    INCIDENT_ACKNOWLEDGE = "incident.acknowledge"
    INCIDENT_RESOLVE = "incident.resolve"


PIPELINE_TARGET_ACTIONS = frozenset(
    {
        WorkspaceAction.PIPELINE_VIEW_DETAILS,
        WorkspaceAction.PIPELINE_VIEW_CONFIGURATION,
        WorkspaceAction.PIPELINE_VIEW_METRICS,
        WorkspaceAction.PIPELINE_UPDATE_METADATA,
        WorkspaceAction.PIPELINE_UPDATE_CONFIGURATION,
        WorkspaceAction.PIPELINE_PAUSE,
        WorkspaceAction.PIPELINE_RESUME,
        WorkspaceAction.PIPELINE_TRIGGER_EXECUTION,
        WorkspaceAction.PIPELINE_DELETE,
    }
)


class WorkspaceAssessmentReason(StrEnum):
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
    WORKSPACE_MISSING = "workspace_missing"
    WORKSPACE_INACTIVE = "workspace_inactive"
    GRANT_MISSING = "workspace_grant_missing"
    GRANT_REVOKED = "workspace_grant_revoked"
    GRANT_ROLE_DENIED = "workspace_grant_role_denied"
    PIPELINE_UNAVAILABLE = "pipeline_unavailable"
    PIPELINE_INACTIVE = "pipeline_inactive"
    ROLE_DENIED = "role_denied"
    WORKFLOW_DEFERRED = "workflow_deferred"


class WorkspaceAssessmentRequest(BaseModel):
    """Untrusted selectors and pagination only; never accepts role/status claims."""

    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    action: str = Field(min_length=1, max_length=128)
    organization_id: UUID
    workspace_id: UUID
    pipeline_id: UUID | None = None
    page_size: int = Field(default=50, ge=1, le=100)
    offset: int = Field(default=0, ge=0, le=2_147_483_647)

    @field_validator("organization_id", "workspace_id", "pipeline_id")
    @classmethod
    def nonzero_uuid(cls, value: UUID | None) -> UUID | None:
        if value is not None and value.int == 0:
            raise ValueError("Nonzero identifier required")
        return value


@dataclass(frozen=True, slots=True)
class WorkspaceDetail:
    id: UUID
    name: str
    slug: str
    description: str | None


@dataclass(frozen=True, slots=True)
class PipelineDetail:
    id: UUID
    external_id: str
    name: str
    slug: str
    pipeline_type: str
    description: str | None


@dataclass(frozen=True, slots=True)
class PipelineListItem:
    id: UUID
    external_id: str
    name: str
    slug: str
    pipeline_type: str


AssessmentPayload = WorkspaceDetail | PipelineDetail | tuple[PipelineListItem, ...]


@dataclass(frozen=True, slots=True)
class WorkspaceAssessment:
    """Ephemeral read assessment; never an executable or reusable permission."""

    decision: AssessmentDecision
    reason: WorkspaceAssessmentReason
    payload: AssessmentPayload | None = None

    @property
    def operation_available(self) -> Literal[False]:
        return False

    @property
    def safe_code(self) -> str:
        if self.decision == AssessmentDecision.ALLOW:
            return "workspace_assessment_eligible"
        if self.decision == AssessmentDecision.DEFERRED:
            return "workspace_workflow_deferred"
        return "workspace_assessment_denied"

    def __bool__(self) -> bool:
        raise TypeError("Assessment is not an executable authorization grant")


class WorkspaceAssessmentUnavailable(Exception):
    def __init__(self) -> None:
        super().__init__("workspace_assessment_unavailable")


__all__ = [
    "PIPELINE_TARGET_ACTIONS",
    "AssessmentDecision",
    "PipelineDetail",
    "PipelineListItem",
    "WorkspaceAction",
    "WorkspaceAssessment",
    "WorkspaceAssessmentReason",
    "WorkspaceAssessmentRequest",
    "WorkspaceAssessmentUnavailable",
    "WorkspaceDetail",
]
