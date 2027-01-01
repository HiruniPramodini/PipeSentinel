from datetime import UTC, datetime
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

Identifier = Annotated[
    str,
    Field(
        min_length=1,
        max_length=128,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]*$",
    ),
]

ErrorCode = Annotated[
    str,
    Field(
        min_length=1,
        max_length=64,
        pattern=r"^[A-Za-z0-9][A-Za-z0-9._:-]*$",
    ),
]


class TelemetryPayload(BaseModel):
    """Base configuration shared by telemetry payloads."""

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
    )


class RunStartedPayload(TelemetryPayload):
    """Payload describing a pipeline run starting."""


class RunCompletedPayload(TelemetryPayload):
    """Payload describing a successfully completed pipeline run."""

    rows_processed: int = Field(ge=0, le=10**15)
    duration_seconds: float = Field(
        ge=0,
        le=10**12,
        allow_inf_nan=False,
    )
    missing_values: int = Field(default=0, ge=0, le=10**15)
    duplicate_rows: int = Field(default=0, ge=0, le=10**15)


class RunFailedPayload(TelemetryPayload):
    """Payload describing a failed pipeline run."""

    error_code: ErrorCode
    retryable: bool


class TelemetryEventBase(BaseModel):
    """Common envelope shared by all telemetry events."""

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
    )

    contract_version: Literal["1.0"]
    source_id: Identifier
    event_id: Identifier
    pipeline_external_id: Identifier
    run_id: Identifier
    attempt_id: Identifier
    occurred_at: datetime = Field(strict=False)

    @field_validator("occurred_at")
    @classmethod
    def validate_occurred_at(cls, value: datetime) -> datetime:
        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError("occurred_at must include a timezone")

        return value.astimezone(UTC)


class RunStartedEvent(TelemetryEventBase):
    event_type: Literal["run_started"]
    payload: RunStartedPayload


class RunCompletedEvent(TelemetryEventBase):
    event_type: Literal["run_completed"]
    payload: RunCompletedPayload


class RunFailedEvent(TelemetryEventBase):
    event_type: Literal["run_failed"]
    payload: RunFailedPayload


TelemetryEvent = Annotated[
    RunStartedEvent | RunCompletedEvent | RunFailedEvent,
    Field(discriminator="event_type"),
]
