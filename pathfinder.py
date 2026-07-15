import heapq
from math import inf
from exceptions import PathNotFoundError
from graph import Graph


class Pathfinder:
    """A weighted routing engine using iterative, penalized search.

    Discovers multiple diverse, parallel, and collision-minimized routing
    candidates across the spatial graph network.
    """

    def __init__(self, graph: Graph) -> None:
        """Initialize the pathfinder with a target spatial graph.

        Args:
            graph (Graph): The validated graph of zones and connections.
        """
        self.graph = graph

    def find_shortest_path(self) -> list[str]:
        """Find the single absolute shortest path from start to end hub.

        Uses unpenalized Dijkstra's algorithm.

        Returns:
            list[str]: An ordered list of zone names representing the path.

        Raises:
            PathNotFoundError: If start/end hubs are missing or unreachable.
        """
        start = self.graph.start_zone
        end = self.graph.end_zone
        if start is None or end is None:
            raise PathNotFoundError("Missing start_hub or end_hub config.")

        path, _ = self._run_dijkstra(start, end, {}, {})
        if not path:
            raise PathNotFoundError(
                "No valid path exists between start and end."
                )

        return path

    def find_candidate_paths(
        self,
        max_paths: int = 100,
        max_extra_cost: int = 8,
    ) -> list[list[str]]:
        """Extract a diverse set of alternative paths using edge/node
        penalization.

        Repeatedly runs Dijkstra's algorithm, dynamically taxing traversed
        nodes and connections in each pass to discover wide parallel
        bypasses and detour routes.

        Args:
            max_paths (int): The maximum number of alternate routing passes
            to run.
            max_extra_cost (int): The maximum permissible extra turn cost over
            the base
            shortest path. Bypasses longer than this are discarded.

        Returns:
            list[list[str]]: A list of unique candidate paths.

        Raises:
            PathNotFoundError: If no viable routes can be generated.
        """
        start = self.graph.start_zone
        end = self.graph.end_zone
        if start is None or end is None:
            raise PathNotFoundError("Missing start_hub or end_hub config.")

        base_path = self.find_shortest_path()
        base_cost = self.calculate_path_cost(base_path)
        max_allowed_cost = base_cost + max_extra_cost

        unique_paths: list[list[str]] = []
        seen_paths = set()

        zone_penalties: dict[str, int] = {}
        connection_penalties: dict[tuple[str, str], int] = {}

        for _ in range(max_paths):
            path, cost = self._run_dijkstra(start, end, zone_penalties,
                                            connection_penalties)

            if not path or cost > max_allowed_cost:
                break

            path_tuple = tuple(path)
            if path_tuple not in seen_paths:
                seen_paths.add(path_tuple)
                unique_paths.append(path)

            for i in range(len(path)):
                z = path[i]
                p_len = len(z)
                if z != start and z != end:
                    zone_penalties[z] = zone_penalties.get(z, 0) + 0.2 / p_len

                if i < len(path) - 1:
                    node_a, node_b = sorted([path[i], path[i + 1]])
                    conn_key: tuple[str, str] = (node_a, node_b)
                    tmp = connection_penalties.get(conn_key, 0) + 20
                    connection_penalties[conn_key] = tmp

        if not unique_paths:
            raise PathNotFoundError(
                "No diverse candidate paths could be extracted.")

        return unique_paths

    def _run_dijkstra(
        self,
        start: str,
        end: str,
        zone_penalties: dict[str, int],
        connection_penalties: dict[tuple[str, str], int],
    ) -> tuple[list[str] | None, float]:
        """Execute a single-source Dijkstra search utilizing external penalty
        layers.

        Integrates physical zone weight, connection constraints, and
        search-pass penalties to compute the temporary cheapest path.

        Args:
            start (str): The starting zone name.
            end (str): The target destination zone name.
            zone_penalties (dict[str, int]): Dynamic node congestion weights.
            connection_penalties (dict[tuple[str, str], int]):
            Dynamic edge weights.

        Returns:
            tuple[list[str] | None, float]: A tuple containing:
                - The optimal path list (or None if unreachable).
                - The total actual traversal cost (excluding penalties).
        """
        distances: dict[str, float] = {z: inf for z in self.graph.zones}
        previous: dict[str, str | None] = {z: None for z in self.graph.zones}

        distances[start] = 0.0
        queue: list[tuple[float, str]] = [(0.0, start)]

        while queue:
            current_cost, current_zone = heapq.heappop(queue)

            if current_zone == end:
                break

            if current_cost > distances[current_zone]:
                continue

            for neighbor in self.graph.get_neighbors(current_zone):
                neighbor_obj = self.graph.zones[neighbor]
                if neighbor_obj.is_blocked:
                    continue

                base_move_cost = neighbor_obj.movement_cost

                z_penalty = zone_penalties.get(neighbor, 0)
                node_zone, neighbor_zone = sorted([current_zone, neighbor])
                conn_key: tuple[str, str] = (node_zone, neighbor_zone)
                c_penalty = connection_penalties.get(conn_key, 0)

                total_edge_weight = base_move_cost + z_penalty + c_penalty
                next_cost = current_cost + total_edge_weight

                if next_cost < distances[neighbor]:
                    distances[neighbor] = next_cost
                    previous[neighbor] = current_zone
                    heapq.heappush(queue, (next_cost, neighbor))

        if distances[end] == inf:
            return None, inf

        path = []
        curr: str | None = end
        while curr is not None:
            path.append(curr)
            curr = previous[curr]
        path.reverse()

        actual_cost = self.calculate_path_cost(path)
        return path, actual_cost

    def calculate_path_cost(self, path: list[str]) -> int:
        """Calculate the static turn cost of a given path.

        Sums the natural movement costs of entering each zone along the route.

        Args:
            path (list[str]): List of zone names representing the path.

        Returns:
            int: Total traversal cost in turns.
        """
        total = 0
        for zone_name in path[1:]:
            total += self.graph.zones[zone_name].movement_cost
        return total
