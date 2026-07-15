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
