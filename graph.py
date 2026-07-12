from connection import Connection
from zone import Zone
from exceptions import MapValidationError
from typing import Dict, List


class Graph:
    """Represent the complete drone map graph"""

    def __init__(self) -> None:
        """Initialize an empty graph"""

        self.zones: Dict[str, Zone] = {}
        self.connections: Dict[tuple[str, str], Connection] = {}
        self.adjacency: Dict[str, List[str]] = {}
        self.start_zone: str | None = None
        self.end_zone: str | None = None
        self.nbr_drones: int = 0
        self.zone_line_nbrs: Dict[str, int] = {}

    def add_zone(self, zone: Zone, line_nbr: int, is_start: bool = False,
                 is_end: bool = False) -> None:
        """Add zone to the graph"""

        if zone.name in self.zones:
            raise MapValidationError(
                line_nbr,
                f"Duplicate zone name: {zone.name}"
                )

        if is_start:
            if self.start_zone in self.zones:
                raise MapValidationError(
                    line_nbr,
                    "Multiple 'start_hub' zones found"
                    )
            self.start_zone = zone.name

        if is_end:
            if self.end_zone in self.zones:
                raise MapValidationError(
                    line_nbr,
                    "Multiple 'end_hub' zones found"
                    )
            self.end_zone = zone.name

        self.zones[zone.name] = zone
        self.adjacency[zone.name] = []
        self.zone_line_nbrs[zone.name] = line_nbr

    # def get_connection(self, zone_a: str, zone_b: str) -> Connection:
    #     """Return the connection between two zones"""

    #     key = self.key_connection(zone_a, zone_b)

    #     if not key:
    #         raise KeyError(f"no connection between {zone_a} and {zone_b}")
    #     return self.connections[key]

    # def key_connection(self, zone_a: str, zone_b: str) -> tuple[str, str]:
    #     """Return normalized key for a biddirectional connection"""

    #     if zone_a < zone_b:
    #         return zone_a, zone_b
    #     return zone_b, zone_a

    def add_connection(self, line_nbr: int, connection: Connection) -> None:
        """Add a bideirectional connection to the graph"""

        if connection.zone_a not in self.zones:
            raise MapValidationError(
                line_nbr,
                f"Unknown zone in connection: {connection.zone_a}")

        if connection.zone_b not in self.zones:
            raise MapValidationError(
                line_nbr,
                f"Unknown zone in connection: {connection.zone_b}"
            )

        key = connection.key()
        if key in self.connections:
            raise MapValidationError(
                line_nbr,
                f"Duplicate connection:{connection.zone_a}-{connection.zone_b}"
            )

        self.connections[key] = connection
        self.adjacency[connection.zone_a].append(connection.zone_b)
        self.adjacency[connection.zone_b].append(connection.zone_a)

    def complete_graph_validation(self, line_nuber: int) -> None:
        """Validate that graph has all required global data"""

        if self.nbr_drones <= 0:
            raise MapValidationError(
                line_nuber,
                "Number of drones must be a positive integer"
            )
        if self.start_zone is None:
            raise MapValidationError(line_nuber, "Missing 'start_hub'")
        if self.end_zone is None:
            raise MapValidationError(line_nuber, "Missing 'end_hub'")

        start = self.zones[self.start_zone]
        end = self.zones[self.end_zone]

        if start.is_blocked:
            line_nbr = self.zone_line_nbrs.get(start.name)
            raise MapValidationError(
                line_nbr,
                "'start_hub' cannot be blocked"
            )
        if end.is_blocked:
            line_nbr = self.zone_line_nbrs.get(end.name)
            raise MapValidationError(
                line_nbr,
                "'end_hub' cannot be blocked"
            )

    def get_neighbors(self, zone_name: str) -> List[str]:
        """Return all neighbors of a zone_name"""

        return self.adjacency.get(zone_name, [])
