from dataclasses import dataclass
from typing import Optional


@dataclass
class Drone:
    """Represent a drone in the simulation."""

    drone_id: int
    path: list[str]
    path_id: int
    path_index: int = 0
    delivered: bool = False
    in_transit: bool = False
    target_index: Optional[int] = None
    remaining_turns: int = 0
    connection_name: str | None = None

    @property
    def label(self) -> str:
        """Return drone label."""
        return f"D{self.drone_id}"
