"""Internal account lifecycle failures, separate from token authentication."""


class AccountNotProvisioned(Exception):
    """The verified external identity has no internal mapping."""

    def __init__(self) -> None:
        super().__init__("account_not_provisioned")


class AccountUnavailable(Exception):
    """The mapped account is suspended or archived."""

    def __init__(self) -> None:
        super().__init__("account_unavailable")


class InvalidIdentityState(Exception):
    """The principal or persisted mapping cannot safely identify one account."""

    def __init__(self) -> None:
        super().__init__("invalid_identity_state")


class IdentityResolutionUnavailable(Exception):
    """Persistence could not complete resolution; never fall back to provisioning."""

    def __init__(self) -> None:
        super().__init__("identity_resolution_unavailable")


class ProvisioningDenied(Exception):
    """Verified identity is not explicitly admitted to this command."""

    def __init__(self) -> None:
        super().__init__("account_provisioning_denied")


class InvalidAccountProfile(Exception):
    """The proposed display name is invalid; never include its value."""

    def __init__(self) -> None:
        super().__init__("invalid_account_profile")


class AccountProvisioningUnavailable(Exception):
    """Provisioning failed or bounded contention retries were exhausted."""

    def __init__(self) -> None:
        super().__init__("account_provisioning_unavailable")


class OrganizationProvisioningDenied(Exception):
    def __init__(self) -> None:
        super().__init__("organization_provisioning_denied")


class InvalidOrganizationRequest(Exception):
    def __init__(self) -> None:
        super().__init__("invalid_organization_request")


class OrganizationConflict(Exception):
    def __init__(self) -> None:
        super().__init__("organization_conflict")


class OrganizationIdempotencyConflict(Exception):
    def __init__(self) -> None:
        super().__init__("organization_idempotency_conflict")


class OrganizationUnavailable(Exception):
    def __init__(self) -> None:
        super().__init__("organization_unavailable")


class OrganizationProvisioningUnavailable(Exception):
    def __init__(self) -> None:
        super().__init__("organization_provisioning_unavailable")
