"""OIDC discovery and cached JWKS key lookup."""

import json
import threading
from typing import Any
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from jwt import PyJWKClient, PyJWKClientConnectionError, PyJWKClientError

from pipesentinel.identity.auth_errors import (
    AuthenticationError,
    AuthenticationUnavailable,
)

_MAX_METADATA_BYTES = 1_000_000


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_args: Any, **_kwargs: Any) -> None:
        return None


def _fetch_json(url: str, timeout_seconds: int) -> dict[str, Any]:
    """Fetch bounded JSON from a configured provider endpoint."""
    request = Request(url, headers={"Accept": "application/json"})
    opener = build_opener(_NoRedirect)
    with opener.open(request, timeout=timeout_seconds) as response:
        payload = response.read(_MAX_METADATA_BYTES + 1)
    if len(payload) > _MAX_METADATA_BYTES:
        raise ValueError("OIDC metadata exceeds the configured size limit")
    value = json.loads(payload)
    if not isinstance(value, dict):
        raise TypeError("OIDC metadata must be a JSON object")
    return value


def _valid_endpoint(url: str, *, allow_local_http: bool) -> bool:
    parsed = urlsplit(url)
    if (
        parsed.scheme not in {"https", "http"}
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.fragment
    ):
        return False
    return parsed.scheme == "https" or (
        allow_local_http and parsed.hostname in {"localhost", "127.0.0.1", "::1"}
    )


class OIDCKeyProvider:
    """Discover issuer JWKS and use PyJWT's bounded cache and unknown-kid refresh."""

    def __init__(
        self,
        issuer: str,
        cache_seconds: int = 300,
        timeout_seconds: int = 3,
        refresh_cooldown_seconds: int = 5,
    ) -> None:
        self.issuer = issuer
        self.cache_seconds = cache_seconds
        self.timeout_seconds = timeout_seconds
        self.refresh_cooldown_seconds = refresh_cooldown_seconds
        self._client: PyJWKClient | None = None
        self._lock = threading.Lock()
        issuer_parts = urlsplit(issuer)
        self._allow_local_http = issuer_parts.hostname in {
            "localhost",
            "127.0.0.1",
            "::1",
        }

    def _get_client(self) -> PyJWKClient:
        if self._client is not None:
            return self._client
        with self._lock:
            if self._client is not None:
                return self._client
            discovery_url = (
                f"{self.issuer.rstrip('/')}/.well-known/openid-configuration"
            )
            try:
                metadata = _fetch_json(discovery_url, self.timeout_seconds)
            except (
                OSError,
                URLError,
                TimeoutError,
                ValueError,
                TypeError,
                json.JSONDecodeError,
            ):
                raise AuthenticationUnavailable from None
            jwks_uri = metadata.get("jwks_uri")
            if metadata.get("issuer") != self.issuer or not isinstance(jwks_uri, str):
                raise AuthenticationUnavailable
            if not _valid_endpoint(jwks_uri, allow_local_http=self._allow_local_http):
                raise AuthenticationUnavailable
            try:
                self._client = PyJWKClient(
                    jwks_uri,
                    cache_keys=False,
                    cache_jwk_set=True,
                    lifespan=self.cache_seconds,
                    timeout=self.timeout_seconds,
                    headers={"Accept": "application/json"},
                    cooldown_duration=self.refresh_cooldown_seconds,
                )
            except (TypeError, ValueError):
                raise AuthenticationUnavailable from None
            return self._client

    def get_signing_key(self, key_id: str) -> Any:
        """Return the exact kid's public key, refreshing JWKS on an unknown kid."""
        try:
            signing_key = self._get_client().get_signing_key(key_id)
        except PyJWKClientConnectionError:
            raise AuthenticationUnavailable from None
        except PyJWKClientError:
            raise AuthenticationError from None
        return signing_key.key


__all__ = ["OIDCKeyProvider"]
