import heapq
from math import inf

from .exceptions import PathNotFoundError
from .graph import Graph


class Pathfinder:
    """Find paths in a drone zone graph."""

    def __init__(self, graph: Graph) -> None:
        """Initialize the pathfinder."""
        self.graph = graph

    def find_shortest_path(self) -> list[str]:
        """Find one preferred shortest weighted path from start to end."""
        paths = self.find_shortest_paths(max_paths=50)
        return paths[0]

    def find_shortest_paths(self, max_paths: int = 50) -> list[list[str]]:
        """Find equal-cost shortest weighted paths from start to end.

        This uses Dijkstra's algorithm and stores multiple previous nodes
        whenever two routes reach the same zone with the same total cost.
        """
        if max_paths <= 0:
            raise ValueError("max_paths must be positive")

        start, end = self._get_start_end()

        distances: dict[str, float] = {
            zone_name: inf for zone_name in self.graph.zones
        }
        previous: dict[str, list[str]] = {
            zone_name: [] for zone_name in self.graph.zones
        }

        distances[start] = 0.0

        queue: list[tuple[float, str]] = []
        heapq.heappush(queue, (0.0, start))

        while queue:
            current_cost, current_zone = heapq.heappop(queue)

            if current_cost > distances[current_zone]:
                continue

            for neighbor in self.graph.get_neighbors(current_zone):
                neighbor_zone = self.graph.zones[neighbor]

                if neighbor_zone.is_blocked:
                    continue

                new_cost = current_cost + neighbor_zone.movement_cost

                if new_cost < distances[neighbor]:
                    distances[neighbor] = new_cost
                    previous[neighbor] = [current_zone]
                    heapq.heappush(queue, (new_cost, neighbor))

                elif new_cost == distances[neighbor]:
                    previous[neighbor].append(current_zone)

        if distances[end] == inf:
            raise PathNotFoundError(f"No path found from {start} to {end}")

        paths = self.reconstruct_paths(previous, start, end, max_paths)

        if not paths:
            raise PathNotFoundError(f"No path found from {start} to {end}")

        return self.sorted_paths(paths)

    def find_candidate_paths(
        self,
        max_paths: int = 100,
        max_extra_cost: int = 8,
    ) -> list[list[str]]:
        """Find diverse alternative paths ensuring multiple entry points are
        utilized."""
        if max_paths <= 0:
            raise ValueError("max_paths must be positive")

        start, end = self._get_start_end()

        shortest_path = self.find_shortest_path()
        shortest_cost = self.calculate_path_cost(shortest_path)
        max_allowed_cost = shortest_cost + max_extra_cost

        all_collected_paths: list[list[str]] = []

        entry_gates = [
            n for n in self.graph.get_neighbors(start)
            if not self.graph.zones[n].is_blocked
        ]

        for gate in entry_gates:
            distances = {z: float('inf') for z in self.graph.zones}
            previous = {z: [] for z in self.graph.zones}

            gate_cost = self.graph.zones[gate].movement_cost
            distances[gate] = float(gate_cost)

            queue: list[tuple[float, str]] = [(float(gate_cost), gate)]
            heapq.heapify(queue)

            while queue:
                current_cost, current_zone = heapq.heappop(queue)

                if current_cost > distances[current_zone]:
                    continue

                for neighbor in self.graph.get_neighbors(current_zone):
                    if neighbor == start:
                        continue

                    neighbor_zone = self.graph.zones[neighbor]
                    if neighbor_zone.is_blocked:
                        continue

                    next_cost = current_cost + neighbor_zone.movement_cost
                    if next_cost > max_allowed_cost:
                        continue

                    if next_cost < distances[neighbor]:
                        distances[neighbor] = next_cost
                        previous[neighbor] = [current_zone]
                        heapq.heappush(queue, (next_cost, neighbor))
                    elif next_cost == distances[neighbor]:
                        if current_zone not in previous[neighbor]:
                            previous[neighbor].append(current_zone)

            if previous[end]:
                gate_paths: list[list[str]] = []

                def backtrack(curr: str,
                              current_built_path: list[str]) -> None:
                    if curr == gate:
                        gate_paths.append([start] + list(reversed(current_built_path)))
                        return
                    for prev_node in previous[curr]:
                        backtrack(prev_node, current_built_path + [prev_node])

                backtrack(end, [end])
                all_collected_paths.extend(gate_paths)

        unique_paths: list[list[str]] = []
        seen = set()
        for p in all_collected_paths:
            p_tuple = tuple(p)
            if p_tuple not in seen and p[-1] == end:
                seen.add(p_tuple)
                unique_paths.append(p)

        if not unique_paths:
            raise PathNotFoundError(f"No alternative candidate paths could be verified.")

        return self.sorted_paths(unique_paths)[:max_paths]

    def _dfs_candidate_paths(
        self,
        current: str,
        end: str,
        path: list[str],
        visited: set[str],
        current_cost: int,
        max_allowed_cost: int,
        max_paths: int,
        paths: list[list[str]],
    ) -> None:
        """DFS search for candidate paths within max allowed cost."""
        if len(paths) >= max_paths:
            return

        if current == end:
            paths.append(path.copy())
            return

        for neighbor in self.graph.get_neighbors(current):
            if neighbor in visited:
                continue

            neighbor_zone = self.graph.zones[neighbor]

            if neighbor_zone.is_blocked:
                continue

            new_cost = current_cost + neighbor_zone.movement_cost

            if new_cost > max_allowed_cost:
                continue

            visited.add(neighbor)
            path.append(neighbor)

            self._dfs_candidate_paths(
                current=neighbor,
                end=end,
                path=path,
                visited=visited,
                current_cost=new_cost,
                max_allowed_cost=max_allowed_cost,
                max_paths=max_paths,
                paths=paths,
            )

            path.pop()
            visited.remove(neighbor)

    def sorted_paths(self, paths: list[list[str]]) -> list[list[str]]:
        """Sort paths by cost and preferences, ensuring they reach
        the destination."""
        valid_paths = [p for p in paths if p and p[-1] == self.graph.end_zone]
        return sorted(
            valid_paths,
            key=lambda path: (
                self.calculate_path_cost(path),
                -self.count_priority_zones(path),
                self.count_restricted_zones(path),
                len(path),
            ),
        )

    def count_priority_zones(self, path: list[str]) -> int:
        """Count priority zones in a path."""
        return sum(
            1
            for zone_name in path[1:]
            if self.graph.zones[zone_name].zone_type == "priority"
        )

    def count_restricted_zones(self, path: list[str]) -> int:
        """Count restricted zones in a path."""
        return sum(
            1
            for zone_name in path[1:]
            if self.graph.zones[zone_name].zone_type == "restricted"
        )

    def calculate_path_cost(self, path: list[str]) -> int:
        """Calculate total movement cost of a path."""
        total = 0

        for zone_name in path[1:]:
            zone = self.graph.zones[zone_name]
            total += zone.movement_cost

        return total

    def reconstruct_paths(
        self,
        previous: dict[str, list[str]],
        start: str,
        end: str,
        max_paths: int,
    ) -> list[list[str]]:
        """Reconstruct paths from Dijkstra previous-node table."""
        paths: list[list[str]] = []

        def backtrack(current: str, path: list[str]) -> None:
            if len(paths) >= max_paths:
                return

            if current == start:
                paths.append(list(reversed(path)))
                return

            for prev_zone in previous[current]:
                backtrack(prev_zone, path + [prev_zone])

        backtrack(end, [end])

        return paths

    def _get_start_end(self) -> tuple[str, str]:
        """Return validated start and end zone names."""
        start = self.graph.start_zone
        end = self.graph.end_zone

        if start is None:
            raise PathNotFoundError("missing start zone")

        if end is None:
            raise PathNotFoundError("missing end zone")

        return start, end
