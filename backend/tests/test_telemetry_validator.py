from copy import deepcopy

import pytest
from pydantic import ValidationError

from pipesentinel.telemetry.contracts import (
    RunCompletedEvent,
    RunFailedEvent,
    RunStartedEvent,
)
from pipesentinel.telemetry.validator import validate_telemetry_event


def make_event(
    event_type: str = "run_completed",
    payload: dict | None = None,
) -> dict:
    if payload is None:
        payload = {
            "rows_processed": 100,
            "duration_seconds": 2.5,
            "missing_values": 0,
            "duplicate_rows": 0,
        }

    return {
        "contract_version": "1.0",
        "source_id": "source-001",
        "event_id": "event-001",
        "pipeline_external_id": "pipeline-001",
        "run_id": "run-001",
        "attempt_id": "attempt-001",
        "occurred_at": "2027-01-01T07:30:00+05:30",
        "event_type": event_type,
        "payload": payload,
    }


def test_valid_completed_event_returns_completed_event() -> None:
    event = validate_telemetry_event(make_event())

    assert isinstance(event, RunCompletedEvent)
    assert event.event_type == "run_completed"
    assert event.payload.rows_processed == 100


def test_valid_started_event_returns_started_event() -> None:
    data = make_event(
        event_type="run_started",
        payload={},
    )

    event = validate_telemetry_event(data)

    assert isinstance(event, RunStartedEvent)
    assert event.event_type == "run_started"


def test_valid_failed_event_returns_failed_event() -> None:
    data = make_event(
        event_type="run_failed",
        payload={
            "error_code": "CONNECTION_TIMEOUT",
            "retryable": True,
        },
    )

    event = validate_telemetry_event(data)

    assert isinstance(event, RunFailedEvent)
    assert event.event_type == "run_failed"
    assert event.payload.retryable is True


def test_invalid_event_raises_validation_error() -> None:
    data = make_event()
    data["payload"]["rows_processed"] = -1

    with pytest.raises(ValidationError):
        validate_telemetry_event(data)


def test_unknown_event_type_raises_validation_error() -> None:
    data = make_event(event_type="unknown_event")

    with pytest.raises(ValidationError):
        validate_telemetry_event(data)


def test_validator_does_not_modify_input() -> None:
    data = make_event()
    original_data = deepcopy(data)

    validate_telemetry_event(data)

    assert data == original_data


def test_validator_returns_pydantic_model() -> None:
    event = validate_telemetry_event(make_event())

    assert hasattr(event, "model_dump")
