from dataclasses import dataclass
from validating_data import ZoneType


@dataclass
class Zone:
    """Represents a spatial node (zone) in the drone flight network.

    Coordinates physical attributes, drone capacity, and traversal cost
    heuristics based on the zone type.
    """

    name: str
    x: int
    y: int
    color: str | None
    max_drones: int
    zone_type: ZoneType

    @property
    def movement_cost(self) -> int:
        """Calculate the turn cost incurred when a drone enters this zone.

        Restricted zones require double the traversal time compared to normal
        zones.

        Returns:
            int: 2 if the zone is restricted, otherwise 1.
        """

        if self.zone_type == ZoneType.RESTRICTED:
            return 2
        return 1

    @property
    def is_blocked(self) -> bool:
        """Determine if this zone is entirely impassable to drones.

        Returns:
            bool: True if the zone is blocked, False otherwise.
        """

        return self.zone_type == ZoneType.BLOCKED
