from connection import Connection
from zone import Zone
from exceptions import MapValidationError
from typing import Dict, List


class Graph:
    """Represents the complete spatial drone map graph layout.

    Manages spatial nodes (zones), bidirectional edges (connections),
    adjacency lists, and validates global configuration parameters like
    starting hubs, target endpoints,
    and drone counts[cite: 16].
    """

    def __init__(self) -> None:
        """Initialize an empty graph infrastructure with structural
        storage collections."""

        self.zones: Dict[str, Zone] = {}
        self.connections: Dict[tuple[str, str], Connection] = {}
        self.adjacency: Dict[str, List[str]] = {}
        self.start_zone: str | None = None
        self.end_zone: str | None = None
        self.nbr_drones: int = 0
        self.zone_line_nbrs: Dict[str, int] = {}

    def add_zone(self, zone: Zone, line_nbr: int, is_start: bool = False,
                 is_end: bool = False) -> None:
        """Register a validated spatial zone node into the network topology
        tracker[cite: 16].

        Updates tracking inventories, sets role properties (start or end hubs),
        and initial adjacency lists while preventing name duplicates[cite: 16].

        Args:
            zone (Zone): The prepared spatial node entity data object.
            line_nbr (int): The source file row index footprint for error
            handling.
            is_start (bool): If True, designates this node as the global
            flight start point.
            is_end (bool): If True, designates this node as the global
            flight target endpoint.

        Raises:
            MapValidationError: If a zone name is duplicated or if multiple
            starting/ending hubs are declared across the network[cite: 16].
        """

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

    def add_connection(self, line_nbr: int, connection: Connection) -> None:
        """Map a bidirectional edge route corridor between two existing graph
        node zones.

        Ensures linked references exist in the topology and appends the edge
        identities to reciprocal adjacency lookups[cite: 16].

        Args:
            line_nbr (int): The active map file track row pointer index for
            context error tracing.
            connection (Connection): The parsed bidirectional link instance
            containing path terminals[cite: 16].

        Raises:
            MapValidationError: If either connection node is unrecognized,
            or if a duplicate connection corridor profile has already been
            registered.
        """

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
        """Verify the global completeness, structural integrity, and logic
        constraints of the compiled graph[cite: 16].

        Performs root validation post-parsing to confirm asset presence,
        minimum operational drone limits, and verifies that terminal
        operational hubs have not been flagged with blocked status attributes.

        Args:
            line_nuber (int): The terminal file loop row baseline indicator
            for context trace messaging.

        Raises:
            MapValidationError: If drone requirements fall below baseline
            levels, hubs are absent, or key departure/destination hubs are
            configured as blocked.
        """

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
        """Retrieve all adjacent node targets linked directly to the requested
        zone.

        Args:
            zone_name (str): The identifier label name of the origin zone to
            query.

        Returns:
            List[str]: A list containing the identifier names of all
            immediately neighboring zones.
        """

        return self.adjacency.get(zone_name, [])
