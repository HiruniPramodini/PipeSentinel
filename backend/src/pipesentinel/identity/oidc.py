"""OIDC discovery and process-wide, bounded JWKS key lookup."""

from __future__ import annotations

import http.client
import json
import threading
import time
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener
from weakref import WeakValueDictionary

from jwt import (
    PyJWKClient,
    PyJWKClientConnectionError,
    PyJWKClientError,
)

from pipesentinel.identity.auth_errors import (
    AuthenticationError,
    AuthenticationUnavailable,
)

_MAX_METADATA_BYTES = 1_000_000
_MAX_JWKS_BYTES = 1_000_000
_MAX_JWKS_KEYS = 100
_MAX_KID_LENGTH = 128


class _NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *_args: Any, **_kwargs: Any) -> None:
        return None


def _fetch_json(url: str, timeout_seconds: int) -> dict[str, Any]:
    """Fetch bounded JSON metadata without following provider redirects."""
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


class _ProviderState:
    """One client and retry gate shared by providers for one configured issuer."""

    def __init__(self, configuration: tuple[int, int, int]) -> None:
        self.configuration = configuration
        self.lock = threading.RLock()
        self.jwks_attempt_lock = threading.Lock()
        self.client: _BoundedPyJWKClient | None = None
        self.last_discovery_attempt: float | None = None
        self.last_jwks_attempt: float | None = None


_STATES: WeakValueDictionary[str, _ProviderState] = WeakValueDictionary()
_STATES_LOCK = threading.Lock()


class _BoundedPyJWKClient(PyJWKClient):
    def __init__(
        self,
        uri: str,
        *,
        state: _ProviderState,
        max_bytes: int,
        max_keys: int,
        **kwargs: Any,
    ) -> None:
        super().__init__(uri, **kwargs)
        self._provider_state = state
        self._max_bytes = max_bytes
        self._max_keys = max_keys

    def fetch_data(self) -> Any:
        """Read a capped JWKS and rate-limit every attempt, including failures."""
        state = self._provider_state
        with state.jwks_attempt_lock:
            now = time.monotonic()
            last_attempt = state.last_jwks_attempt
            if last_attempt is not None and now - last_attempt < self.cooldown_duration:
                raise PyJWKClientConnectionError("JWKS refresh is cooling down")
            state.last_jwks_attempt = now

            try:
                request = Request(self.uri, headers=self.headers)
                opener = build_opener(_NoRedirect)
                with opener.open(request, timeout=self.timeout) as response:
                    payload = response.read(self._max_bytes + 1)
                if len(payload) > self._max_bytes:
                    raise ValueError("JWKS response exceeds the configured size limit")
                jwk_set = json.loads(payload)
                self._validate_jwk_set(jwk_set)
                jwk_set = self._as_jwk_set_payload(jwk_set)
            except (URLError, TimeoutError, http.client.HTTPException) as error:
                if isinstance(error, HTTPError):
                    error.close()
                raise PyJWKClientConnectionError("JWKS endpoint unavailable") from None
            except PyJWKClientError:
                raise PyJWKClientConnectionError("Invalid JWKS response") from None
            except (UnicodeDecodeError, json.JSONDecodeError, TypeError, ValueError):
                raise PyJWKClientConnectionError("Invalid JWKS response") from None

            if self.jwk_set_cache is not None:
                self.jwk_set_cache.put(jwk_set)
            self._last_successful_fetch = time.monotonic()
            return jwk_set

    def _validate_jwk_set(self, jwk_set: object) -> None:
        if not isinstance(jwk_set, dict):
            raise TypeError
        keys = jwk_set.get("keys")
        if not isinstance(keys, list) or len(keys) > self._max_keys:
            raise ValueError
        signing_kids: set[str] = set()
        for key in keys:
            if not isinstance(key, dict):
                raise TypeError
            if key.get("use") not in {None, "sig"}:
                continue
            kid = key.get("kid")
            if kid is None:
                continue
            if not isinstance(kid, str) or not kid or len(kid) > _MAX_KID_LENGTH:
                raise ValueError
            if kid in signing_kids:
                raise ValueError
            signing_kids.add(kid)


class OIDCKeyProvider:
    """Discover trusted issuer keys with per-process shared bounds.

    Instances for the same issuer share a client, JWKS cache and refresh gate.
    This bounds refreshes within one process; it is not distributed coordination
    across multiple API processes.
    """

    def __init__(
        self,
        issuer: str,
        cache_seconds: int = 300,
        timeout_seconds: int = 3,
        refresh_cooldown_seconds: int = 5,
    ) -> None:
        if not 5 <= cache_seconds <= 86_400:
            raise ValueError("Invalid JWKS cache duration")
        if not 1 <= timeout_seconds <= 30:
            raise ValueError("Invalid OIDC HTTP timeout")
        if not 1 <= refresh_cooldown_seconds <= 300:
            raise ValueError("Invalid JWKS refresh cooldown")
        self.issuer = issuer
        self.cache_seconds = cache_seconds
        self.timeout_seconds = timeout_seconds
        self.refresh_cooldown_seconds = refresh_cooldown_seconds
        self._configuration = (
            cache_seconds,
            timeout_seconds,
            refresh_cooldown_seconds,
        )
        with _STATES_LOCK:
            state = _STATES.get(issuer)
            if state is not None and state.configuration != self._configuration:
                raise ValueError("Conflicting OIDC settings for one issuer")
            if state is None:
                state = _ProviderState(self._configuration)
                _STATES[issuer] = state
            self._state = state
        issuer_parts = urlsplit(issuer)
        self._allow_local_http = issuer_parts.hostname in {
            "localhost",
            "127.0.0.1",
            "::1",
        }

    def _get_client(self) -> PyJWKClient:
        state = self._state
        with state.lock:
            if state.client is not None:
                return state.client
            now = time.monotonic()
            if (
                state.last_discovery_attempt is not None
                and now - state.last_discovery_attempt < self.refresh_cooldown_seconds
            ):
                raise AuthenticationUnavailable
            state.last_discovery_attempt = now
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
                state.client = _BoundedPyJWKClient(
                    jwks_uri,
                    state=state,
                    max_bytes=_MAX_JWKS_BYTES,
                    max_keys=_MAX_JWKS_KEYS,
                    cache_keys=False,
                    cache_jwk_set=True,
                    lifespan=self.cache_seconds,
                    timeout=self.timeout_seconds,
                    headers={"Accept": "application/json"},
                    cooldown_duration=self.refresh_cooldown_seconds,
                )
            except (TypeError, ValueError):
                raise AuthenticationUnavailable from None
            return state.client

    def get_signing_key(self, key_id: str) -> Any:
        """Return the exact `kid` public key, refreshing only within the gate."""
        try:
            signing_key = self._get_client().get_signing_key(key_id)
        except PyJWKClientConnectionError:
            raise AuthenticationUnavailable from None
        except PyJWKClientError:
            raise AuthenticationError from None
        return signing_key.key


__all__ = ["OIDCKeyProvider"]
