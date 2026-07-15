from drone import Drone
from graph import Graph


class Simulation:
    """A space-time multi-agent simulation coordinator.

    Handles dynamic scheduling, path assignment, congestion avoidance, and
    turn-by-turn coordinate execution of drones across the network.
    """

    def __init__(self, graph: Graph, paths: list[list[str]]) -> None:
        """Initialize the multi-agent simulator with the graph and candidate
        paths.

        Args:
            graph (Graph): The spatial zone map containing nodes, connections,
                and drone limits.
            paths (list[list[str]]): A list of discovered candidate routing
            paths, where each path is a list of zone names.

        Raises:
            ValueError: If the provided paths list is empty.
        """
        if not paths:
            raise ValueError("simulation requires at least one path")

        self.graph = graph
        self.paths = paths
        self.time_expanded_occupancy: dict[int, dict[str, int]] = {}
        self.drones: list[Drone] = self.create_drones()
        self.current_turn = 1

    def create_drones(self) -> list[Drone]:
        """Instantiate and distribute drones across the discovered routing
        paths.

        Iterates through the required number of drones, uses the path selection
        heuristic to balance gate and path loads, and instantiates the 'Drone'
        objects.

        Returns:
            list[Drone]: The fully populated list of scheduled drones.
        """
        drones: list[Drone] = []
        path_loads = [0 for _ in self.paths]
        gate_loads: dict[str, int] = {}

        for drone_id in range(1, self.graph.nbr_drones + 1):
            path_id = self.choose_path(path_loads, gate_loads)
            path_loads[path_id] += 1

            if len(self.paths[path_id]) > 1:
                first_gate = self.paths[path_id][1]
                gate_loads[first_gate] = gate_loads.get(first_gate, 0) + 1

            drones.append(
                Drone(
                    drone_id=drone_id,
                    path=self.paths[path_id],
                    path_id=path_id,
                )
            )

        return drones

    def choose_path(self, path_loads: list[int],
                    gate_loads: dict[str, int]) -> int:
        """Select the best path index using a bottleneck-conscious load
        balancer.

        Calculates a path score based on route length, active path assignments,
        and first-hop gateway congestion to spread drones evenly across
        parallel routes.

        Args:
            path_loads (list[int]): The count of drones currently assigned to
                each path index.
            gate_loads (dict[str, int]): The current drone load allocated to
            the immediate first-step hubs.

        Returns:
            int: The index of the path with the lowest traffic congestion
            score.
        """

        best_path_id = 0
        best_score = float("inf")

        for path_id, path in enumerate(self.paths):
            score = len(path) + path_loads[path_id] * 2
            if len(path) > 1:
                first_gate = path[1]
                score += gate_loads.get(first_gate, 0) * 8

            if score < best_score:
                best_score = score
                best_path_id = path_id

        return best_path_id

    def get_occupancy_at_turn(self, turn: int) -> dict[str, int]:
        """Fetch or initialize the spatial zone capacity map for a specific
        turn.

        Creates an empty spatial occupancy layout mapping all zone names to
        zero on-the-fly if the turn record does not already exist.

        Args:
            turn (int): The target future turn number.

        Returns:
            dict[str, int]: A dictionary mapping zone names to their registered
                drone counts for that turn.
        """

        if turn not in self.time_expanded_occupancy:
            self.time_expanded_occupancy[turn] = {
                zone_name: 0 for zone_name in self.graph.zones
            }
        return self.time_expanded_occupancy[turn]

    def run(self) -> list[str]:
        """Execute the complete multi-turn simulation loop to completion.

        Coordinates turns sequentially, compiles executed moves, and monitors
        progress until all drones are delivered.

        Returns:
            list[str]: A list of space-separated move strings representing
                the action of each turn.

        Raises:
            RuntimeError: If the safety turn limit is exceeded,
            or if the simulation enters a deadlock where no drones can advance.
        """
        output: list[str] = []
        max_safety_turns = 1000

        while not self.all_delivered():
            if self.current_turn > max_safety_turns:
                raise RuntimeError(
                    "Simulation exceeded maximum safety turn limit."
                    )

            turn_moves = self.run_turn()
            if turn_moves:
                output.append(" ".join(turn_moves))
            else:
                if not self.all_delivered():
                    raise RuntimeError(
                        "simulation stuck: no drones could move"
                        )

            self.current_turn += 1

        return output

    def run_turn(self) -> list[str]:
        """Process one atomic turn cycle for all active drones in the network.

        Steps through active drones in reverse priority (deepest in path first)
        to naturally clear downstream lanes. Evaluates link limits,
        manages mid-transit counts for restricted zones, and registers
        space-time capacity bookings.

        Returns:
            list[str]: Formatted movement actions performed during this turn
                (e.g., ["D1-zoneA", "D2-zoneB-zoneC"]).
        """
        moves: list[str] = []

        active_drones = [d for d in self.drones if not d.delivered]
        active_drones.sort(key=lambda d: d.path_index, reverse=True)

        connection_usage: dict[tuple[str, str], int] = {}

        for drone in active_drones:
            if drone.in_transit:
                drone.remaining_turns -= 1
                if drone.remaining_turns <= 0:
                    assert drone.target_index is not None
                    target_zone = drone.path[drone.target_index]
                    drone.path_index = drone.target_index
                    drone.in_transit = False
                    drone.target_index = None
                    drone.connection_name = None
                    moves.append(f"{drone.label}-{target_zone}")

                    if target_zone == self.graph.end_zone:
                        drone.delivered = True
                continue

            current_zone = drone.path[drone.path_index]
            next_index = drone.path_index + 1

            if current_zone == self.graph.end_zone:
                drone.delivered = True
                continue

            if next_index >= len(drone.path):
                continue

            next_zone = drone.path[next_index]
            next_zone_obj = self.graph.zones[next_zone]

            curr_z, n_zone = sorted([current_zone, next_zone])
            conn_key: tuple[str, str] = (curr_z, n_zone)
            current_conn_usage = connection_usage.get(conn_key, 0)
            max_link_cap = 1
            if conn_key in self.graph.connections:
                tmp = self.graph.connections[conn_key].max_link_capacity
                max_link_cap = tmp

            if current_conn_usage >= max_link_cap:
                continue

            z_type = getattr(
                next_zone_obj.zone_type, "value", str(next_zone_obj.zone_type))

            arrival_turn = self.current_turn + (
                2 if z_type == "restricted" else 1)
            future_occupancy = self.get_occupancy_at_turn(arrival_turn)

            if next_zone != self.graph.end_zone:
                if future_occupancy[next_zone] >= next_zone_obj.max_drones:
                    continue
                if z_type == "restricted":
                    interim_occ = self.get_occupancy_at_turn(
                        self.current_turn + 1)
                    if interim_occ[next_zone] >= next_zone_obj.max_drones:
                        continue

            connection_usage[conn_key] = current_conn_usage + 1

            if z_type == "restricted":
                drone.in_transit = True
                drone.remaining_turns = 1
                drone.target_index = next_index
                drone.connection_name = f"{current_zone}-{next_zone}"

                self.get_occupancy_at_turn(
                    self.current_turn + 1)[next_zone] += 1
                future_occupancy[next_zone] += 1

                moves.append(f"{drone.label}-{drone.connection_name}")
            else:
                drone.path_index = next_index
                future_occupancy[next_zone] += 1
                moves.append(f"{drone.label}-{next_zone}")

                if next_zone == self.graph.end_zone:
                    drone.delivered = True
        return moves

    def all_delivered(self) -> bool:
        """Check if every drone has successfully arrived at the destination
        zone.

        Returns:
            bool: True if all simulated drones are delivered, False otherwise.
        """
        return all(drone.delivered for drone in self.drones)
