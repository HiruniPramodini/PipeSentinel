"""Server-owned admission to organization creation, separate from account admission."""

from dataclasses import dataclass
from uuid import UUID

from pipesentinel.identity.errors import OrganizationProvisioningDenied


@dataclass(frozen=True, slots=True)
class OrganizationProvisioningPolicy:
    allowed_user_ids: frozenset[UUID] = frozenset()

    def __post_init__(self) -> None:
        if not isinstance(self.allowed_user_ids, frozenset) or any(
            not isinstance(value, UUID) for value in self.allowed_user_ids
        ):
            raise OrganizationProvisioningDenied

    def require_eligible(self, user_id: UUID) -> None:
        if user_id not in self.allowed_user_ids:
            raise OrganizationProvisioningDenied
