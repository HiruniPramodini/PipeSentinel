"""OIDC configuration must be complete and transport-safe."""

from typing import Any

import pytest
from pydantic import ValidationError

from pipesentinel.platform.config import Settings


def settings(**values: Any) -> Settings:
    return Settings(
        _env_file=None,
        database_url="postgresql+psycopg://dummy:dummy@127.0.0.1:1/unit",
        **values,
    )


def test_oidc_is_disabled_only_when_issuer_and_audience_are_both_absent() -> None:
    configured = settings()
    assert configured.oidc_issuer is None
    assert configured.oidc_audience is None
    assert configured.oidc_jwks_cache_seconds == 300
    assert configured.oidc_http_timeout_seconds == 3
    assert configured.oidc_jwks_refresh_cooldown_seconds == 5


@pytest.mark.parametrize(
    "values",
    [
        {"oidc_issuer": "https://id.example.test/realm"},
        {"oidc_audience": "pipesentinel-api"},
        {"oidc_issuer": "https://id.example.test/realm", "oidc_audience": " "},
    ],
)
def test_incomplete_or_blank_oidc_settings_are_rejected(
    values: dict[str, str],
) -> None:
    with pytest.raises(ValidationError):
        settings(**values)


def test_local_development_may_use_loopback_http_issuer() -> None:
    configured = settings(
        oidc_issuer="http://127.0.0.1:8180/realms/pipesentinel",
        oidc_audience="pipesentinel-api",
    )
    assert configured.oidc_issuer == "http://127.0.0.1:8180/realms/pipesentinel"


def test_non_development_issuer_requires_https() -> None:
    with pytest.raises(ValidationError):
        settings(
            environment="production",
            oidc_issuer="http://127.0.0.1:8180/realms/pipesentinel",
            oidc_audience="pipesentinel-api",
        )


def test_oidc_issuer_rejects_credentials_and_query() -> None:
    with pytest.raises(ValidationError):
        settings(
            oidc_issuer="https://user:pass@id.example.test/realm?next=x",
            oidc_audience="pipesentinel-api",
        )


@pytest.mark.parametrize(
    "values",
    [
        {"oidc_jwks_cache_seconds": 4},
        {"oidc_jwks_cache_seconds": 86401},
        {"oidc_http_timeout_seconds": 0},
        {"oidc_jwks_refresh_cooldown_seconds": 0},
        {"oidc_jwks_refresh_cooldown_seconds": -1},
    ],
)
def test_oidc_network_settings_are_bounded(values: dict[str, int]) -> None:
    with pytest.raises(ValidationError):
        settings(**values)
