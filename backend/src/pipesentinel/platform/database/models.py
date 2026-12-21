"""Explicit metadata registration entrypoint for migrations and tooling only."""

from pipesentinel.identity.models import (
    Organization,
    OrganizationMembership,
    User,
    UserIdentity,
    Workspace,
    WorkspaceMembership,
)
from pipesentinel.integrations.models import ProducerCredential, ProducerCredentialScope
from pipesentinel.registry.models import Pipeline

__all__ = [
    "Organization",
    "OrganizationMembership",
    "Pipeline",
    "ProducerCredential",
    "ProducerCredentialScope",
    "User",
    "UserIdentity",
    "Workspace",
    "WorkspaceMembership",
]
