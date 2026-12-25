"""Explicit metadata registration entrypoint for migrations and tooling only."""

from pipesentinel.identity.models import (
    Organization,
    OrganizationMembership,
    OrganizationProvisioningRequest,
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
    "OrganizationProvisioningRequest",
    "Pipeline",
    "ProducerCredential",
    "ProducerCredentialScope",
    "User",
    "UserIdentity",
    "Workspace",
    "WorkspaceMembership",
]
