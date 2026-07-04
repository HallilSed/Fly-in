from .drone import Drone
from .graph import Graph


class Simulation:
    """Run a simple drone simulation on one path."""

    def __init__(self, graph: Graph, path: list[str]) -> None:
        """Initialize the simulation."""
        self.graph = graph
        self.path = path
        self.drones: list[Drone] = [
            Drone(drone_id=i)
            for i in range(1, graph.nb_drones + 1)
        ]

    def run(self) -> list[str]:
        """Run the simulation and return output lines."""
        output: list[str] = []

        while not self.all_delivered():
            moves = self.run_turn()

            if not moves:
                raise RuntimeError("simulation stuck: no drones could move")

            output.append(" ".join(moves))

        return output

    def run_turn(self) -> list[str]:
        """Run one simulation turn."""
        moves: list[str] = []
        occupancy = self.build_occupancy()

        active_drones = sorted(
            [drone for drone in self.drones if not drone.delivered],
            key=lambda drone: drone.path_index,
            reverse=True,
        )

        for drone in active_drones:
            next_index = drone.path_index + 1

            if next_index >= len(self.path):
                drone.delivered = True
                continue

            current_zone = self.path[drone.path_index]
            next_zone = self.path[next_index]

            if not self.has_capacity(next_zone, occupancy):
                continue

            occupancy[current_zone] -= 1
            occupancy[next_zone] = occupancy.get(next_zone, 0) + 1

            drone.path_index = next_index
            moves.append(f"{drone.label}-{next_zone}")

            if next_zone == self.graph.end_zone:
                drone.delivered = True
                occupancy[next_zone] -= 1

        return moves

    def has_capacity(
        self,
        zone_name: str,
        occupancy: dict[str, int],
    ) -> bool:
        """Return True if zone has available capacity."""
        if zone_name == self.graph.end_zone:
            return True

        if zone_name == self.graph.start_zone:
            return True

        zone = self.graph.zones[zone_name]
        return occupancy.get(zone_name, 0) < zone.max_drones

    def build_occupancy(self) -> dict[str, int]:
        """Build current zone occupancy."""
        occupancy: dict[str, int] = {
            zone_name: 0 for zone_name in self.graph.zones
        }

        for drone in self.drones:
            if drone.delivered:
                continue

            zone_name = self.path[drone.path_index]
            occupancy[zone_name] += 1

        return occupancy

    def all_delivered(self) -> bool:
        """Return True if all drones reached the end."""
        return all(drone.delivered for drone in self.drones)