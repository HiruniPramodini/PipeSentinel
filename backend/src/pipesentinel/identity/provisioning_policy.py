"""Explicit admission to account provisioning, not organization authorization."""

from dataclasses import dataclass

from pipesentinel.identity.errors import ProvisioningDenied
from pipesentinel.identity.principal import VerifiedPrincipal
from pipesentinel.identity.validation import validate_principal


@dataclass(frozen=True, slots=True)
class ProvisioningPolicy:
    """Default deny; only trusted server composition may supply admitted identities.

    Never build this allowlist from HTTP input, email, a token's roles or its issuer
    alone. An operator must approve each exact human identity against the trusted
    provider's subject contract. No policy is configured/enabled by this slice.
    Revocation requires replacing the policy at the trusted composition boundary.
    """

    allowed_identities: frozenset[VerifiedPrincipal] = frozenset()

    def __post_init__(self) -> None:
        if not isinstance(self.allowed_identities, frozenset):
            raise ProvisioningDenied
        for identity in self.allowed_identities:
            validate_principal(identity)

    def require_eligible(self, principal: VerifiedPrincipal) -> None:
        validate_principal(principal)
        if principal not in self.allowed_identities:
            raise ProvisioningDenied
