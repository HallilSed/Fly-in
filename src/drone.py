from dataclasses import dataclass


@dataclass
class Drone:
    """Represent a drone moving through the graph"""

    drone_id: int
    path_index: int = 0
    delivered: bool = False

    @property
    def label(self) -> str:
        """Return drone display label."""
        return f"D{self.drone_id}"
