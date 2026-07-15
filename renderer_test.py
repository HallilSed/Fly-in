from graph import Graph


class Renderer:
    """Render a clean, performance-optimized, colorized terminal
    simulation stream."""

    colors = {
        "yellow": "\033[33m",
        "green": "\033[32m",
        "cyan": "\033[36m",
        "orange": "\033[38;5;208m",
        "purple": "\033[35m",
        "bold": "\033[1m",
        "reset": "\033[0m",
    }

    def __init__(self, graph: Graph, use_color: bool = True) -> None:
        """Initialize the stream renderer module."""
        self.graph = graph
        self.use_color = use_color

    def _colorize(self, text: str, color_key: str) -> str:
        """Apply terminal color formatting to text blocks securely."""
        if not self.use_color or color_key not in self.colors:
            return text
        return f"{self.colors[color_key]}{text}{self.colors['reset']}"

    def print_paths(self, paths: list[list[str]]) -> None:
        """Print raw candidate route tracks."""
        print(f"\n{self._colorize('Candidate Pathways:', 'bold')}")
        for index, path in enumerate(paths, start=1):
            print(f"  Path {index:02d}: {' -> '.join(path)}")

    def print_simulation(self,
                         output: list[str],
                         capacity_info: dict | None = None,
                         graph = None) -> None:
        """Print the simulation engine output using clean inline turn
        deltas."""
        print(f"\n{self._colorize('Simulation:', 'bold')}")

        for turn, line in enumerate(output, start=1):
            if not line.strip():
                continue

            parts = line.split()
            formatted_moves = []

            for part in parts:
                if "-" not in part:
                    formatted_moves.append(part)
                    continue

                drone_id, destination = part.split("-", 1)
                drone_str = self._colorize(drone_id, "bold")

                if "-" in destination:
                    src, dest = destination.split("-", 1)
                    arrow = self._colorize("-", "orange")
                    dest_str = f"{src}{arrow}{self._colorize(dest, 'orange')}"
                else:
                    if destination == self.graph.end_zone:
                        dest_str = self._colorize(destination, "green")
                    elif ((self.graph.zones.get(destination)
                          and self.graph.zones[destination].zone_type)
                            == "restricted"):
                        dest_str = self._colorize(destination, "orange")
                    else:
                        dest_str = self._colorize(destination, "cyan")

                formatted_moves.append(f"{drone_str}-{dest_str}")

            turn_prefix = self._colorize(f"Turn {turn:02d}:", "yellow")
            moves_payload = " | ".join(formatted_moves)
            print(f"{turn_prefix} {moves_payload}")

            # Print capacity info if provided
            if capacity_info and turn in capacity_info:
                occupancy = capacity_info[turn]
                cap_str = " | ".join(
                    f"{zone}: {occupancy[zone]}/{self.graph.zones[zone].max_drones}"
                    for zone in sorted(occupancy.keys())
                )
                print(f"  Capacity: {cap_str}")

    def print_summary(self, output: list[str]) -> None:
        """Print total turn metrics footprint."""
        print(f"\n{self._colorize('Total turns:', 'bold')}", end=" ")
        print(f"{self._colorize(str(len(output)), 'green')}\n")
