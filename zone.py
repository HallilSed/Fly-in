from dataclasses import dataclass
from validating_data import ZoneType


@dataclass
class Zone:
    """Represent a zone in the drone network"""

    name: str
    x: int
    y: int
    color: str | None
    max_drones: int
    zone_type: ZoneType

    @property
    def movement_cost(self) -> int:
        """return movement cost to enter this zone"""

        if self.zone_type == ZoneType.RESTRICTED:
            return 2
        return 1

    @property
    def is_blocked(self) -> bool:
        """Return True is this zone is blocked"""

        return self.zone_type == ZoneType.BLOCKED
