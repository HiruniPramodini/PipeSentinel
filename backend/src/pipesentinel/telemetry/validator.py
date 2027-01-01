from typing import Any

from pydantic import TypeAdapter

from pipesentinel.telemetry.contracts import TelemetryEvent

_telemetry_event_adapter = TypeAdapter(TelemetryEvent)


def validate_telemetry_event(data: Any) -> TelemetryEvent:
    """Validate an incoming telemetry event against the v1.0 contract."""

    return _telemetry_event_adapter.validate_python(data)
