from pydantic import BaseModel, Field, ConfigDict, model_validator, \
    field_validator
from enum import Enum


class ZoneType(Enum):
    """Enumeration of recognized behavioral zone types in the network."""
    NORMAL = "normal"
    BLOCKED = "blocked"
    RESTRICTED = "restricted"
    PRIORITY = "priority"


class ZoneData(BaseModel):
    """Validated data model for structural integrity of a zone/hub.

    Enforces data constraints on spatial coordinates, names, color markers,
    and maximum drone concurrency capacities prior to graph ingestion.
    """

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
        """Validate that a zone name contains no invalid formatting characters.

        Args:
            value (str): The raw string parsed for the zone's name.

        Returns:
            str: The validated zone name string.

        Raises:
            ValueError: If the name is empty, contains spaces, or contains
            dashes.
        """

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
        """Validate that the optional color metadata follows layout
        requirements.

        Args:
            value (str | None): The raw parsed color value, if any.

        Returns:
            str | None: The validated color name, or None if omitted.

        Raises:
            ValueError: If the color argument is an empty string or contains
            spaces.
        """

        if value is None:
            return None
        if not value:
            raise ValueError("color cannot be empty")
        if " " in value:
            raise ValueError("color must be a single-word string")

        return value


class ConnectionData(BaseModel):
    """Validated data model for a bidirectional link connection between
    two nodes.

    Verifies connection schemas, link routing identities, and parallel flight
    link capacities.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    zone_a: str
    zone_b: str
    max_link_capacity: int = Field(default=1, gt=0)

    @field_validator("zone_a", "zone_b")
    @classmethod
    def validate_zone_name(cls, value: str) -> str:
        """Validate the structural syntax of zone identifiers used inside
        links.

        Args:
            value (str): The target zone identity name inside a pairing tuple.

        Returns:
            str: The verified zone name string.

        Raises:
            ValueError: If the identifier string is empty, contains spaces,
                or contains dashes.
        """

        if not value:
            raise ValueError("connection zone name cannot be empty")
        if " " in value:
            raise ValueError("connection zone name cannot contain spaces")
        if "-" in value:
            raise ValueError("conncetion zone name cannot contain dishes")

        return value

    # @model_validator(mode="after")
    # def not_self_connected_zone(self) -> "ConnectionData":
    #     """Validate a zone not connected to itself"""

    #     if self.zone_a == self.zone_b:
    #         raise ValueError("Connection cannot link a zone to itself")
    #     return self
