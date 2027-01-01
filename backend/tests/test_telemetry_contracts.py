from datetime import UTC, datetime

import pytest
from pydantic import TypeAdapter, ValidationError

from pipesentinel.telemetry.contracts import TelemetryEvent

event_adapter = TypeAdapter(TelemetryEvent)

MAX_ROWS = 10**15
MAX_DURATION = 10**12
MAX_ERROR_CODE_LENGTH = 64


def make_event(
    event_type: str = "run_completed",
    payload: dict | None = None,
) -> dict:
    if payload is None:
        payload = {
            "rows_processed": 12000,
            "duration_seconds": 4.5,
            "missing_values": 12,
            "duplicate_rows": 3,
        }

    return {
        "contract_version": "1.0",
        "source_id": "producer-001",
        "event_id": "event-001",
        "pipeline_external_id": "customer-etl",
        "run_id": "run-001",
        "attempt_id": "attempt-001",
        "event_type": event_type,
        "occurred_at": datetime(2026, 12, 31, 10, 30, tzinfo=UTC),
        "payload": payload,
    }


def test_valid_run_completed_event_is_accepted() -> None:
    event = event_adapter.validate_python(make_event())

    assert event.event_type == "run_completed"
    assert event.payload.rows_processed == 12000
    assert event.payload.duration_seconds == 4.5


def test_valid_run_started_event_is_accepted() -> None:
    event = event_adapter.validate_python(make_event("run_started", {}))

    assert event.event_type == "run_started"


def test_valid_run_failed_event_is_accepted() -> None:
    event = event_adapter.validate_python(
        make_event(
            "run_failed",
            {
                "error_code": "DATABASE_ERROR",
                "retryable": True,
            },
        )
    )

    assert event.event_type == "run_failed"
    assert event.payload.retryable is True


def test_unsupported_event_type_is_rejected() -> None:
    with pytest.raises(ValidationError):
        event_adapter.validate_python(make_event("run_cancelled", {}))


def test_unsupported_contract_version_is_rejected() -> None:
    data = make_event()
    data["contract_version"] = "2.0"

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)


def test_missing_contract_version_is_rejected() -> None:
    data = make_event()
    del data["contract_version"]

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)


def test_empty_identifier_is_rejected() -> None:
    data = make_event()
    data["event_id"] = ""

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)


def test_identifier_with_whitespace_is_rejected() -> None:
    data = make_event()
    data["source_id"] = " producer-001"

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)


def test_identifier_longer_than_128_characters_is_rejected() -> None:
    data = make_event()
    data["pipeline_external_id"] = "a" * 129

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)


def test_missing_required_event_identifier_is_rejected() -> None:
    data = make_event()
    del data["event_id"]

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)


def test_unknown_envelope_field_is_rejected() -> None:
    data = make_event()
    data["unexpected_field"] = "not-allowed"

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)


def test_unknown_payload_field_is_rejected() -> None:
    data = make_event()
    data["payload"]["unexpected_metric"] = 100

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)


def test_negative_rows_processed_is_rejected() -> None:
    data = make_event()
    data["payload"]["rows_processed"] = -1

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)


def test_boolean_is_rejected_as_rows_processed() -> None:
    data = make_event()
    data["payload"]["rows_processed"] = True

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)


def test_negative_duration_is_rejected() -> None:
    data = make_event()
    data["payload"]["duration_seconds"] = -1.0

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)


@pytest.mark.parametrize(
    "duration",
    [float("nan"), float("inf"), float("-inf")],
)
def test_non_finite_duration_is_rejected(duration: float) -> None:
    data = make_event()
    data["payload"]["duration_seconds"] = duration

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)


@pytest.mark.parametrize("field", ["missing_values", "duplicate_rows"])
def test_negative_quality_metrics_are_rejected(field: str) -> None:
    data = make_event()
    data["payload"][field] = -1

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)


def test_timezone_is_required() -> None:
    data = make_event()
    data["occurred_at"] = datetime(2026, 12, 31, 10, 30)

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)


def test_timestamp_is_normalized_to_utc() -> None:
    data = make_event()
    data["occurred_at"] = datetime.fromisoformat("2026-12-31T16:00:00+05:30")

    event = event_adapter.validate_python(data)

    offset = event.occurred_at.utcoffset()

    assert offset is not None
    assert offset.total_seconds() == 0
    assert event.occurred_at.hour == 10
    assert event.occurred_at.minute == 30


def test_invalid_failed_event_error_code_is_rejected() -> None:
    data = make_event(
        "run_failed",
        {
            "error_code": " invalid-error",
            "retryable": True,
        },
    )

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)


def test_invalid_retryable_type_is_rejected() -> None:
    data = make_event(
        "run_failed",
        {
            "error_code": "DATABASE_ERROR",
            "retryable": "yes",
        },
    )

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)


# Boundary tests


def test_maximum_rows_processed_is_accepted() -> None:
    data = make_event()
    data["payload"]["rows_processed"] = MAX_ROWS

    event = event_adapter.validate_python(data)

    assert event.event_type == "run_completed"
    assert event.payload.rows_processed == MAX_ROWS


def test_rows_processed_above_maximum_is_rejected() -> None:
    data = make_event()
    data["payload"]["rows_processed"] = MAX_ROWS + 1

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)


def test_maximum_duration_is_accepted() -> None:
    data = make_event()
    data["payload"]["duration_seconds"] = float(MAX_DURATION)

    event = event_adapter.validate_python(data)

    assert event.event_type == "run_completed"
    assert event.payload.duration_seconds == float(MAX_DURATION)


def test_duration_above_maximum_is_rejected() -> None:
    data = make_event()
    data["payload"]["duration_seconds"] = float(MAX_DURATION + 1)

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)


@pytest.mark.parametrize("field", ["missing_values", "duplicate_rows"])
def test_maximum_quality_metric_is_accepted(field: str) -> None:
    data = make_event()
    data["payload"][field] = MAX_ROWS

    event = event_adapter.validate_python(data)

    assert event.event_type == "run_completed"
    assert getattr(event.payload, field) == MAX_ROWS


@pytest.mark.parametrize("field", ["missing_values", "duplicate_rows"])
def test_quality_metric_above_maximum_is_rejected(field: str) -> None:
    data = make_event()
    data["payload"][field] = MAX_ROWS + 1

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)


def test_maximum_error_code_length_is_accepted() -> None:
    data = make_event(
        "run_failed",
        {
            "error_code": "A" * MAX_ERROR_CODE_LENGTH,
            "retryable": True,
        },
    )

    event = event_adapter.validate_python(data)

    assert event.event_type == "run_failed"
    assert len(event.payload.error_code) == MAX_ERROR_CODE_LENGTH


def test_error_code_above_maximum_length_is_rejected() -> None:
    data = make_event(
        "run_failed",
        {
            "error_code": "A" * (MAX_ERROR_CODE_LENGTH + 1),
            "retryable": True,
        },
    )

    with pytest.raises(ValidationError):
        event_adapter.validate_python(data)
