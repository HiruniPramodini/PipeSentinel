"""Human access-token verification and API authentication contracts."""

import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, cast

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from pipesentinel.api.main import create_app
from pipesentinel.identity.authentication import (
    AccessTokenVerifier,
    AuthenticationError,
    AuthenticationUnavailable,
    OIDCKeyProvider,
    VerifiedPrincipal,
)
from pipesentinel.platform.config import Settings

ISSUER = "http://127.0.0.1:8180/realms/pipesentinel-test"
AUDIENCE = "pipesentinel-api"


@pytest.fixture
def signing_key() -> Any:
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


class StaticKeyProvider:
    def __init__(self, key: Any):
        self.key = key
        self.requested_key_ids: list[str] = []

    def get_signing_key(self, key_id: str) -> Any:
        self.requested_key_ids.append(key_id)
        if key_id != "test-key":
            raise AuthenticationError("Unknown signing key.")
        return self.key


class UnavailableKeyProvider:
    def get_signing_key(self, _key_id: str) -> Any:
        raise AuthenticationUnavailable


def encode_token(
    key: Any,
    *,
    issuer: str = ISSUER,
    audience: str = AUDIENCE,
    expires_at: datetime | None = None,
    algorithm: str = "RS256",
    key_id: str | None = "test-key",
    token_type: str = "at+jwt",
    subject: object = "provider-subject-123",
    jti: object = "test-token-id",
    client_id: object = "pipesentinel-test-client",
) -> str:
    claims = {
        "iss": issuer,
        "sub": subject,
        "aud": audience,
        "iat": datetime.now(UTC),
        "exp": expires_at or datetime.now(UTC) + timedelta(minutes=5),
        "jti": jti,
        "client_id": client_id,
    }
    headers: dict[str, str] = {"typ": token_type}
    if key_id:
        headers["kid"] = key_id
    return jwt.encode(claims, key, algorithm=algorithm, headers=headers)


def make_verifier(key: Any) -> AccessTokenVerifier:
    return AccessTokenVerifier(
        issuer=ISSUER,
        audience=AUDIENCE,
        key_provider=StaticKeyProvider(key),
    )


def test_verifier_returns_only_verified_issuer_and_subject(signing_key: Any) -> None:
    verifier = make_verifier(signing_key.public_key())

    principal = verifier.verify(encode_token(signing_key))

    assert principal == VerifiedPrincipal(issuer=ISSUER, subject="provider-subject-123")


def test_wrong_audience_is_rejected(signing_key: Any) -> None:
    verifier = make_verifier(signing_key.public_key())

    with pytest.raises(AuthenticationError):
        verifier.verify(encode_token(signing_key, audience="another-api"))


def test_wrong_issuer_is_rejected(signing_key: Any) -> None:
    verifier = make_verifier(signing_key.public_key())

    with pytest.raises(AuthenticationError):
        verifier.verify(encode_token(signing_key, issuer="https://other.example/realm"))


def test_expired_token_is_rejected(signing_key: Any) -> None:
    verifier = make_verifier(signing_key.public_key())
    expired = datetime.now(UTC) - timedelta(seconds=5)

    with pytest.raises(AuthenticationError):
        verifier.verify(encode_token(signing_key, expires_at=expired))


def test_invalid_signature_is_rejected(signing_key: Any) -> None:
    verifier = make_verifier(signing_key.public_key())
    other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)

    with pytest.raises(AuthenticationError):
        verifier.verify(encode_token(other_key))


def test_required_expiration_claim_is_enforced(signing_key: Any) -> None:
    verifier = make_verifier(signing_key.public_key())
    token = jwt.encode(
        {
            "iss": ISSUER,
            "sub": "provider-subject-123",
            "aud": AUDIENCE,
            "iat": datetime.now(UTC),
            "jti": "test-token-id",
            "client_id": "pipesentinel-test-client",
        },
        signing_key,
        algorithm="RS256",
        headers={"typ": "at+jwt", "kid": "test-key"},
    )

    with pytest.raises(AuthenticationError):
        verifier.verify(token)


def test_not_yet_valid_token_is_rejected(signing_key: Any) -> None:
    verifier = make_verifier(signing_key.public_key())
    token = jwt.encode(
        {
            "iss": ISSUER,
            "sub": "provider-subject-123",
            "aud": AUDIENCE,
            "iat": datetime.now(UTC) + timedelta(minutes=2),
            "nbf": datetime.now(UTC) + timedelta(minutes=2),
            "exp": datetime.now(UTC) + timedelta(minutes=5),
            "jti": "test-token-id",
            "client_id": "pipesentinel-test-client",
        },
        signing_key,
        algorithm="RS256",
        headers={"typ": "at+jwt", "kid": "test-key"},
    )

    with pytest.raises(AuthenticationError):
        verifier.verify(token)


def test_missing_kid_and_unapproved_algorithm_are_rejected(signing_key: Any) -> None:
    provider = StaticKeyProvider(signing_key.public_key())
    verifier = AccessTokenVerifier(
        issuer=ISSUER, audience=AUDIENCE, key_provider=provider
    )

    with pytest.raises(AuthenticationError):
        verifier.verify(encode_token(signing_key, key_id=None))
    with pytest.raises(AuthenticationError):
        verifier.verify(encode_token(signing_key, algorithm="RS384"))

    assert provider.requested_key_ids == []


def test_empty_subject_is_rejected(signing_key: Any) -> None:
    with pytest.raises(AuthenticationError):
        make_verifier(signing_key.public_key()).verify(
            encode_token(signing_key, subject=" ")
        )


@pytest.mark.parametrize(
    "token_type", ["JWT", "", "application/jwt", "at+jwt; charset=utf-8"]
)
def test_id_token_and_other_jwt_types_are_rejected_before_key_lookup(
    signing_key: Any, token_type: str
) -> None:
    provider = StaticKeyProvider(signing_key.public_key())
    verifier = AccessTokenVerifier(ISSUER, AUDIENCE, provider)

    with pytest.raises(AuthenticationError):
        verifier.verify(encode_token(signing_key, token_type=token_type))

    assert provider.requested_key_ids == []


@pytest.mark.parametrize(
    "subject",
    ["s" * 256, "user-☃", "line\nbreak", [], 1],
)
def test_invalid_human_subject_identifier_is_rejected(
    signing_key: Any, subject: object
) -> None:
    with pytest.raises(AuthenticationError):
        make_verifier(signing_key.public_key()).verify(
            encode_token(signing_key, subject=subject)
        )


def test_rfc9068_token_type_case_is_accepted(signing_key: Any) -> None:
    principal = make_verifier(signing_key.public_key()).verify(
        encode_token(signing_key, token_type="application/AT+JWT")
    )
    assert principal.subject == "provider-subject-123"


@pytest.mark.parametrize("missing", ["iat", "jti", "client_id"])
def test_rfc9068_profile_claims_are_required(signing_key: Any, missing: str) -> None:
    claims = jwt.decode(
        encode_token(signing_key),
        options={"verify_signature": False, "verify_exp": False},
        algorithms=["RS256"],
    )
    claims.pop(missing)
    token = jwt.encode(
        claims,
        signing_key,
        algorithm="RS256",
        headers={"typ": "at+jwt", "kid": "test-key"},
    )

    with pytest.raises(AuthenticationError):
        make_verifier(signing_key.public_key()).verify(token)


def test_unsupported_critical_header_is_rejected_before_key_lookup(
    signing_key: Any,
) -> None:
    provider = StaticKeyProvider(signing_key.public_key())
    token = jwt.encode(
        {
            "iss": ISSUER,
            "sub": "provider-subject-123",
            "aud": AUDIENCE,
            "iat": datetime.now(UTC),
            "exp": datetime.now(UTC) + timedelta(minutes=5),
            "jti": "test-token-id",
            "client_id": "pipesentinel-test-client",
        },
        signing_key,
        algorithm="RS256",
        headers={"typ": "at+jwt", "kid": "test-key", "crit": ["private"]},
    )

    with pytest.raises(AuthenticationError):
        AccessTokenVerifier(ISSUER, AUDIENCE, provider).verify(token)
    assert provider.requested_key_ids == []


@pytest.fixture
def local_oidc_provider(signing_key: Any):
    public_jwk = json.loads(
        jwt.algorithms.RSAAlgorithm.to_jwk(signing_key.public_key())
    )
    public_jwk.update({"kid": "test-key", "use": "sig", "alg": "RS256"})
    state: dict[str, Any] = {
        "keys": [public_jwk],
        "jwks_response": None,
        "jwks_status": 200,
        "discovery_requests": 0,
        "jwks_requests": 0,
        "lock": threading.Lock(),
    }

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if (
                self.path
                == "/realms/pipesentinel-test/.well-known/openid-configuration"
            ):
                state["discovery_requests"] += 1
                body = {
                    "issuer": state["issuer"],
                    "jwks_uri": f"http://127.0.0.1:{cast(Any, self.server).server_port}/jwks",
                }
                status = 200
                content = json.dumps(body).encode()
            elif self.path == "/jwks":
                with state["lock"]:
                    state["jwks_requests"] += 1
                status = state["jwks_status"]
                body = state["jwks_response"]
                if body is None:
                    body = {"keys": state["keys"]}
                content = body if isinstance(body, bytes) else json.dumps(body).encode()
            else:
                self.send_error(404)
                return
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

        def log_message(self, _format: str, *_args: Any) -> None:
            return

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    worker = threading.Thread(target=server.serve_forever, daemon=True)
    worker.start()
    try:
        issuer = f"http://127.0.0.1:{server.server_port}/realms/pipesentinel-test"
        state["issuer"] = issuer
        provider = OIDCKeyProvider(
            issuer=issuer,
            cache_seconds=300,
            timeout_seconds=2,
            refresh_cooldown_seconds=1,
        )
        yield provider, state, server, worker
    finally:
        server.shutdown()
        server.server_close()
        worker.join(timeout=2)


def test_oidc_discovery_and_jwks_key_loading(local_oidc_provider: Any) -> None:
    provider, state, _server, _worker = local_oidc_provider

    loaded_key = provider.get_signing_key("test-key")

    assert loaded_key.key_size == 2048
    assert state["discovery_requests"] == 1


def test_jwks_unknown_key_triggers_rotation_refresh(
    local_oidc_provider: Any,
) -> None:
    provider, state, _server, _worker = local_oidc_provider
    provider.get_signing_key("test-key")
    rotated = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    rotated_jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(rotated.public_key()))
    rotated_jwk.update({"kid": "rotated-key", "use": "sig", "alg": "RS256"})
    state["keys"] = [rotated_jwk]
    time.sleep(1.05)

    rotated_verifier = AccessTokenVerifier(
        issuer=provider.issuer,
        audience=AUDIENCE,
        key_provider=provider,
    )
    principal = rotated_verifier.verify(
        encode_token(rotated, issuer=provider.issuer, key_id="rotated-key")
    )

    assert principal == VerifiedPrincipal(
        issuer=provider.issuer, subject="provider-subject-123"
    )
    assert state["discovery_requests"] == 1


def test_concurrent_unknown_kid_refresh_is_serialized(
    local_oidc_provider: Any,
) -> None:
    provider, state, _server, _worker = local_oidc_provider
    provider.get_signing_key("test-key")
    rotated = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    rotated_jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(rotated.public_key()))
    rotated_jwk.update({"kid": "concurrent-rotation", "use": "sig", "alg": "RS256"})
    state["keys"] = [rotated_jwk]
    time.sleep(1.05)

    with ThreadPoolExecutor(max_workers=8) as executor:
        keys = list(
            executor.map(
                provider.get_signing_key,
                ["concurrent-rotation"] * 8,
            )
        )

    assert len(keys) == 8
    assert all(
        key.public_numbers() == rotated.public_key().public_numbers() for key in keys
    )
    assert state["jwks_requests"] == 2


def test_jwks_refresh_gate_is_shared_across_provider_instances(
    local_oidc_provider: Any,
) -> None:
    provider, state, _server, _worker = local_oidc_provider
    provider.get_signing_key("test-key")
    second_provider = OIDCKeyProvider(
        issuer=provider.issuer,
        cache_seconds=300,
        timeout_seconds=2,
        refresh_cooldown_seconds=1,
    )
    rotated = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    rotated_jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(rotated.public_key()))
    rotated_jwk.update({"kid": "shared-rotation", "use": "sig", "alg": "RS256"})
    state["keys"] = [rotated_jwk]

    with pytest.raises(AuthenticationError):
        second_provider.get_signing_key("shared-rotation")
    assert state["jwks_requests"] == 1

    time.sleep(1.05)
    loaded_key = second_provider.get_signing_key("shared-rotation")
    assert loaded_key.public_numbers() == rotated.public_key().public_numbers()
    assert provider.get_signing_key("shared-rotation").public_numbers() == (
        rotated.public_key().public_numbers()
    )
    assert state["jwks_requests"] == 2


def test_oversized_jwks_is_rejected_without_parsing_or_echoing_payload(
    local_oidc_provider: Any,
) -> None:
    provider, state, _server, _worker = local_oidc_provider
    state["jwks_response"] = b"{" + b" " * 1_000_000 + b"}"

    with pytest.raises(AuthenticationUnavailable) as failure:
        provider.get_signing_key("test-key")

    assert " " * 50 not in str(failure.value)
    assert state["jwks_requests"] == 1


def test_jwks_key_count_limit_fails_closed(
    local_oidc_provider: Any,
) -> None:
    provider, state, _server, _worker = local_oidc_provider
    state["jwks_response"] = {
        "keys": [{"kid": f"key-{number}", "use": "sig"} for number in range(101)]
    }
    with pytest.raises(AuthenticationUnavailable):
        provider.get_signing_key("test-key")


def test_duplicate_jwks_signing_kids_fail_closed(local_oidc_provider: Any) -> None:
    provider, state, _server, _worker = local_oidc_provider
    state["jwks_response"] = {
        "keys": [
            {"kid": "same", "use": "sig"},
            {"kid": "same", "use": "sig"},
        ]
    }
    with pytest.raises(AuthenticationUnavailable):
        provider.get_signing_key("same")


def test_failed_jwks_fetches_are_rate_limited_across_providers(
    local_oidc_provider: Any,
) -> None:
    provider, state, _server, _worker = local_oidc_provider
    state["jwks_status"] = 503
    second_provider = OIDCKeyProvider(
        issuer=provider.issuer,
        cache_seconds=300,
        timeout_seconds=2,
        refresh_cooldown_seconds=1,
    )

    for candidate in (provider, second_provider):
        with pytest.raises(AuthenticationUnavailable):
            candidate.get_signing_key("test-key")
    assert state["jwks_requests"] == 1


def test_invalid_json_jwks_is_reported_as_provider_unavailable(
    local_oidc_provider: Any,
) -> None:
    provider, state, _server, _worker = local_oidc_provider
    state["jwks_response"] = b"{invalid-json"

    with pytest.raises(AuthenticationUnavailable):
        provider.get_signing_key("test-key")

    assert state["jwks_requests"] == 1


def test_failed_discovery_is_rate_limited_while_provider_is_live(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from pipesentinel.identity import oidc

    calls = 0

    def fail_fetch(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
        nonlocal calls
        calls += 1
        raise TimeoutError

    monkeypatch.setattr(oidc, "_fetch_json", fail_fetch)
    provider = OIDCKeyProvider(issuer=ISSUER, cache_seconds=300, timeout_seconds=1)

    for _ in range(2):
        with pytest.raises(AuthenticationUnavailable):
            provider.get_signing_key("test-key")
    assert calls == 1


def test_discovery_issuer_mismatch_fails_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from pipesentinel.identity import oidc

    monkeypatch.setattr(
        oidc,
        "_fetch_json",
        lambda *_args, **_kwargs: {
            "issuer": "https://attacker.example/realm",
            "jwks_uri": "https://attacker.example/keys",
        },
    )
    provider = OIDCKeyProvider(issuer=ISSUER, cache_seconds=300, timeout_seconds=2)

    with pytest.raises(AuthenticationUnavailable):
        provider.get_signing_key("test-key")


def test_discovery_network_failure_fails_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from pipesentinel.identity import oidc

    def fail_fetch(*_args: Any, **_kwargs: Any) -> dict[str, Any]:
        raise TimeoutError

    monkeypatch.setattr(oidc, "_fetch_json", fail_fetch)
    provider = OIDCKeyProvider(issuer=ISSUER, cache_seconds=300, timeout_seconds=1)

    with pytest.raises(AuthenticationUnavailable):
        provider.get_signing_key("test-key")


def test_unknown_kid_is_rejected_after_refresh(local_oidc_provider: Any) -> None:
    provider, _state, _server, _worker = local_oidc_provider

    with pytest.raises(AuthenticationError):
        provider.get_signing_key("not-published")


def test_unconfigured_authentication_route_fails_closed() -> None:
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://dummy:dummy@127.0.0.1:1/unit",
    )

    with TestClient(create_app(settings)) as client:
        response = client.get("/api/v1/auth/me")

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "authentication_unavailable"


def test_identity_provider_outage_returns_sanitized_service_error(
    signing_key: Any,
) -> None:
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://dummy:dummy@127.0.0.1:1/unit",
        oidc_issuer=ISSUER,
        oidc_audience=AUDIENCE,
    )
    verifier = AccessTokenVerifier(
        issuer=ISSUER,
        audience=AUDIENCE,
        key_provider=UnavailableKeyProvider(),
    )
    token = encode_token(signing_key)

    with TestClient(create_app(settings, token_verifier=verifier)) as client:
        response = client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
        )

    assert response.status_code == 503
    assert token not in response.text
    assert response.json()["detail"]["code"] == "authentication_unavailable"


def test_fastapi_authentication_success_and_safe_failure(signing_key: Any) -> None:
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://dummy:dummy@127.0.0.1:1/unit",
        oidc_issuer=ISSUER,
        oidc_audience=AUDIENCE,
    )
    verifier = make_verifier(signing_key.public_key())
    with TestClient(create_app(settings, token_verifier=verifier)) as client:
        missing = client.get("/api/v1/auth/me")
        accepted = client.get(
            "/api/v1/auth/me",
            headers={"Authorization": f"Bearer {encode_token(signing_key)}"},
        )

    assert missing.status_code == 401
    assert missing.headers["www-authenticate"] == "Bearer"
    assert "token" not in missing.text.lower()
    assert accepted.status_code == 200
    assert accepted.json() == {"issuer": ISSUER, "subject": "provider-subject-123"}


def test_fastapi_does_not_expose_token_on_verification_failure(
    signing_key: Any, caplog: pytest.LogCaptureFixture
) -> None:
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://dummy:dummy@127.0.0.1:1/unit",
        oidc_issuer=ISSUER,
        oidc_audience=AUDIENCE,
    )
    verifier = make_verifier(signing_key.public_key())
    token = encode_token(signing_key, audience="wrong-audience")
    with TestClient(create_app(settings, token_verifier=verifier)) as client:
        response = client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
        )

    assert response.status_code == 401
    assert token not in response.text
    assert response.json() == {
        "detail": {"code": "authentication_failed", "message": "Authentication failed."}
    }
    assert token not in caplog.text


def test_fastapi_rejects_malformed_bearer_without_echoing_credential() -> None:
    settings = Settings(
        _env_file=None,
        database_url="postgresql+psycopg://dummy:dummy@127.0.0.1:1/unit",
        oidc_issuer=ISSUER,
        oidc_audience=AUDIENCE,
    )
    token = "not-a-jwt-secret-value"
    with TestClient(create_app(settings, token_verifier=make_verifier(None))) as client:
        response = client.get(
            "/api/v1/auth/me", headers={"Authorization": f"Bearer {token}"}
        )

    assert response.status_code == 401
    assert token not in response.text
