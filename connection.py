from dataclasses import dataclass


@dataclass(frozen=True)
class Connection:
    """Represents an immutable bidirectional connection edge between two graph
    zones.

    Attributes:
        zone_a (str): The identifier name of the first zone.
        zone_b (str): The identifier name of the second zone.
        max_link_capacity (int): The maximum number of drones allowed
        to traverse the link simultaneously.
    """

    zone_a: str
    zone_b: str
    max_link_capacity: int

    def key(self) -> tuple[str, str]:
        """Return normalized connection key"""

        if self.zone_a < self.zone_b:
            return self.zone_a, self.zone_b
        return self.zone_b, self.zone_a
