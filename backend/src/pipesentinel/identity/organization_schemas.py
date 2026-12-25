"""Internal organization command schema; no HTTP route is introduced."""

import unicodedata
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class OrganizationProvisionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)

    request_key: UUID
    name: str = Field(min_length=1, max_length=150)
    slug: str = Field(min_length=1, max_length=100, pattern=r"^[a-z0-9]+(-[a-z0-9]+)*$")

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        if any(unicodedata.category(character).startswith("C") for character in value):
            raise ValueError("Invalid organization name")
        value = value.strip()
        if not value:
            raise ValueError("Organization name required")
        return value

    @field_validator("request_key")
    @classmethod
    def reject_nil_key(cls, value: UUID) -> UUID:
        if value.int == 0:
            raise ValueError("Nonzero request key required")
        return value
