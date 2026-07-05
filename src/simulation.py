from .drone import Drone
from .graph import Graph

class Simulation:
    """Run a drone simulation using one or more paths with time-expanded reservations."""

    def __init__(self, graph: Graph, paths: list[list[str]]) -> None:
        """Initialize the simulation."""
        if not paths:
            raise ValueError("simulation requires at least one path")

        self.graph = graph
        self.paths = paths
        # Track space reservations per zone per specific turn: dict[turn, dict[zone_name, count]]
        self.time_expanded_occupancy: dict[int, dict[str, int]] = {}
        self.drones: list[Drone] = self.create_drones()
        self.current_turn = 1

    def create_drones(self) -> list[Drone]:
        """Create drones and distribute them across alternative entry gates."""
        drones: list[Drone] = []
        path_loads = [0 for _ in self.paths]
        gate_loads: dict[str, int] = {}

        for drone_id in range(1, self.graph.nbr_drones + 1):
            path_id = self.choose_path(path_loads, gate_loads)
            path_loads[path_id] += 1
            
            # Record which gate this drone uses on its first hop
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

    def choose_path(self, path_loads: list[int], gate_loads: dict[str, int]) -> int:
        """Choose a path, applying a strict load penalty to entryways to enforce splaying."""
        best_path_id = 0
        best_score = float("inf")

        for path_id, path in enumerate(self.paths):
            # Base cost score
            score = len(path) + path_loads[path_id] * 2
            
            # Factor in initial entrance congestion
            if len(path) > 1:
                first_gate = path[1]
                # Apply an aggressive multiplier penalty to separate initial queues
                score += gate_loads.get(first_gate, 0) * 8

            if score < best_score:
                best_score = score
                best_path_id = path_id

        return best_path_id

    def get_occupancy_at_turn(self, turn: int) -> dict[str, int]:
        """Get or initialize the spatial capacity map for a specific turn number."""
        if turn not in self.time_expanded_occupancy:
            self.time_expanded_occupancy[turn] = {
                zone_name: 0 for zone_name in self.graph.zones
            }
        return self.time_expanded_occupancy[turn]

    def run(self) -> list[str]:
        """Run the complete multi-turn simulation loop."""
        output: list[str] = []
        max_safety_turns = 1000

        while not self.all_delivered():
            if self.current_turn > max_safety_turns:
                raise RuntimeError("Simulation exceeded maximum safety turn limit.")

            turn_moves = self.run_turn()
            if turn_moves:
                output.append(" ".join(turn_moves))
            else:
                # If no drone can move, but some aren't delivered, we hit a structural deadlock
                if not self.all_delivered():
                    raise RuntimeError("simulation stuck: no drones could move")
            
            self.current_turn += 1

        return output

    def run_turn(self) -> list[str]:
        """Execute a single turn using advanced step-pipelining order."""
        moves: list[str] = []
        
        # Sort active drones: process drones further along their paths first 
        # to clear intermediate hubs out for trailing queues.
        active_drones = [d for d in self.drones if not d.delivered]
        active_drones.sort(key=lambda d: d.path_index, reverse=True)

        # Build current turn connection tracking maps
        connection_usage: dict[tuple[str, str], int] = {}

        for drone in active_drones:
            if drone.in_transit:
                # Handle drones already traveling along a restricted connection link
                drone.remaining_turns -= 1
                if drone.remaining_turns <= 0:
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

            # If a drone is already at the end zone, mark delivered
            if current_zone == self.graph.end_zone:
                drone.delivered = True
                continue

            # If the path array layout is completed, skip
            if next_index >= len(drone.path):
                continue

            next_zone = drone.path[next_index]
            next_zone_obj = self.graph.zones[next_zone]

            # Verify link capacities
            conn_key = tuple(sorted([current_zone, next_zone]))
            current_conn_usage = connection_usage.get(conn_key, 0)
            max_link_cap = 1
            if conn_key in self.graph.connections:
                max_link_cap = self.graph.connections[conn_key].max_link_capacity

            if current_conn_usage >= max_link_cap:
                continue  # Link is fully occupied this turn, drone must wait

            # Calculate future arrival turn timings
            arrival_turn = self.current_turn + (2 if next_zone_obj.zone_type == "restricted" else 1)
            future_occupancy = self.get_occupancy_at_turn(arrival_turn)

            # Check target capacity boundaries (exclude infinite end_hub zone rules)
            if next_zone != self.graph.end_zone:
                if future_occupancy[next_zone] >= next_zone_obj.max_drones:
                    continue  # Target space will be full at arrival time, wait here

            # Commit the movement and update reservations
            connection_usage[conn_key] = current_conn_usage + 1
            
            if next_zone_obj.zone_type == "restricted":
                drone.in_transit = True
                drone.remaining_turns = 1  # Spends this turn on the link, arrives next turn
                drone.target_index = next_index
                drone.connection_name = f"{current_zone}-{next_zone}"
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
        """Return True if all drones reached the destination end_hub."""
        return all(drone.delivered for drone in self.drones)