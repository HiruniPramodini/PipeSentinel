"""Unit tests must not consume the owner's environment or local dotenv."""

import os

import pytest

from pipesentinel.platform.config import MigrationSettings, Settings, get_settings


@pytest.fixture(autouse=True)
def isolated_settings(request: pytest.FixtureRequest, monkeypatch: pytest.MonkeyPatch):
    if request.node.get_closest_marker("integration"):
        yield
        return
    for name in list(os.environ):
        if name.startswith("PIPESENTINEL_") or name in {
            "DATABASE_URL",
            "MIGRATION_DATABASE_URL",
            "PORT",
            "HOST",
            "LOG_LEVEL",
            "DB_POOL_SIZE",
            "DB_MAX_OVERFLOW",
        }:
            monkeypatch.delenv(name, raising=False)
    monkeypatch.setitem(Settings.model_config, "env_file", None)
    monkeypatch.setitem(MigrationSettings.model_config, "env_file", None)
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()
