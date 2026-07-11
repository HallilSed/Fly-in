from dataclasses import dataclass


@dataclass(frozen=True)
class Connection:
    """Represent a bidirectional connection between two zones"""

    zone_a: str
    zone_b: str
    max_link_capacity: int

    def key(self) -> tuple[str, str]:
        """Return normalized connection key"""

        if self.zone_a < self.zone_b:
            return self.zone_a, self.zone_b
        return self.zone_b, self.zone_a

    def other_side(self, zone_name: str) -> str:
        """Return the opposite zone connected to zone_name"""

        if zone_name == self.zone_a:
            return self.zone_b
        if zone_name == self.zone_b:
            return self.zone_a

        raise ValueError(f"Zone {zone_name} is not part of this connection")
