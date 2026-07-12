from pydantic import BaseModel, Field, ConfigDict, model_validator, \
    field_validator
from enum import Enum


class ZoneType(Enum):
    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class ZoneData(BaseModel):
    """Validated data for a zone/hub"""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(..., pattern=r"^[^-]+$")
    x: int
    y: int
    color: str | None = None
    max_drones: int = Field(default=1, gt=0)
    zone_type: ZoneType

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        """Validate that a zone name does not contain a space or dashes."""

        if not value:
            raise ValueError("zone name cannot be empty")
        if " " in value:
            raise ValueError("zone name contains a space")
        if "-" in value:
            raise ValueError("zone name contains a dashe")

        return value

    @field_validator("color")
    @classmethod
    def validate_color(cls, value: str | None) -> str | None:
        """Validate that color is a single-word when provided"""

        if value is None:
            return None
        if not value:
            raise ValueError("color cannot be empty")
        if " " in value:
            raise ValueError("color must be a single-word string")

        return value


class ConnectionData(BaseModel):
    """Validate data for a Bidirectional connection"""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    zone_a: str
    zone_b: str
    max_link_capacity: int = Field(default=1, gt=0)

    @field_validator("zone_a", "zone_b")
    @classmethod
    def validate_zone_name(cls, value: str) -> str:
        """Validate zone name used in a connection"""

        if not value:
            raise ValueError("connection zone name cannot be empty")
        if " " in value:
            raise ValueError("connection zone name cannot contain spaces")
        if "-" in value:
            raise ValueError("conncetion zone name cannot contain dishes")

        return value

    @model_validator(mode="after")
    def not_self_connected_zone(self) -> "ConnectionData":
        """Validate a zone not connected to itself"""

        if self.zone_a == self.zone_b:
            raise ValueError("Connection cannot link a zone to itself")
        return self
