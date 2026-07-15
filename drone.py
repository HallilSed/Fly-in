from dataclasses import dataclass
from typing import Optional


@dataclass
class Drone:
    """Represents an active drone agent tracking its own progress within the
    simulation loop.

    Attributes:
        drone_id (int): A unique identification integer number for the drone
        agent.
        path (list[str]): The complete sequence of ordered zone names this
        drone must follow.
        path_id (int): The reference index of the path chosen from the
        candidate collection.
        path_index (int): The current position index of the drone along its
        designated path sequence.
        delivered (bool): Flag indicating if the drone has safely reached its
        terminal destination hub.
        in_transit (bool): Flag indicating if the drone is mid-travel between
        two distinct hub zones.
        target_index (Optional[int]): The next destination path index location
        when moving between hubs.
        remaining_turns (int): Countdown timer representing turns left until
        arrival at a restricted target hub.
        connection_name (str | None): A string tracking identifier matching
        the layout of the route link.
    """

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
        """Get the formal simulation output token string identifier
        matching this drone agent.

        Returns:
            str: The identifier label code string (e.g., "D1", "D42").
        """
        return f"D{self.drone_id}"
