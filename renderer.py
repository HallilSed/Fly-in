from graph import Graph


class Renderer:
    """Terminal graphics utility for simulation output streams.

    Provides clean, colorized ANSI output indicating drone transitions,
    zone arrivals, and total turn metrics.
    """

    colors = {
        "black": "\033[30m",
        "red": "\033[31m",
        "green": "\033[32m",
        "yellow": "\033[33m",
        "blue": "\033[34m",
        "purple": "\033[35m",
        "cyan": "\033[36m",
        "orange": "\033[38;5;208m",
        "brown": "\033[38;5;94m",
        "gold": "\033[38;5;220m",
        "maroon": "\033[38;5;88m",
        "darkred": "\033[38;5;124m",
        "violet": "\033[38;5;177m",
        "crimson": "\033[38;5;197m",
        "rainbow": "\033[38;5;51m",
        "bold": "\033[1m",
        "reset": "\033[0m",
        }

    def __init__(self, graph: Graph, use_color: bool = True) -> None:
        """Initialize the stream rendering utility.

        Args:
            graph (Graph): The underlying graph model for dynamic color
            resolution.
            use_color (bool): If False, suppresses ANSI color formatting
            escapes.
        """
        self.graph = graph
        self.use_color = use_color

    def _colorize(self, text: str, color_key: str) -> str:
        """Apply terminal color sequences securely if enabled.

        Args:
            text (str): The string content to format.
            color_key (str): The targeted key in the ANSI colors table.

        Returns:
            str: The color-wrapped text, or the raw text if colors are
            disabled.
        """
        if not self.use_color:
            return text

        if color_key == "rainbow":
            rainbow_codes = [
                "\033[31m",
                "\033[38;5;208m",
                "\033[33m",
                "\033[32m",
                "\033[34m",
                "\033[35m",
            ]
            return "".join(
                f"{rainbow_codes[i % len(rainbow_codes)]}{char}"
                for i, char in enumerate(text)
            ) + self.colors["reset"]

        if color_key not in self.colors:
            return text
        return f"{self.colors[color_key]}{text}{self.colors['reset']}"

    # def print_paths(self, paths: list[list[str]]) -> None:
    #     """Print raw candidate route tracks."""
    #     print(f"\n{self._colorize('Candidate Pathways:', 'bold')}")
    #     for index, path in enumerate(paths, start=1):
    #         print(f"  Path {index:02d}: {' -> '.join(path)}")

    def print_simulation(self, output: list[str]) -> None:
        """Print simulation turn deltas inline with dynamic zone and transit
        coloring.

        Decodes raw simulator moves and highlights zones dynamically according
        to their configuration file attributes.

        Args:
            output (list[str]): The collected turn-by-turn move outputs from
            the simulation.
        """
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
                    zone_obj = self.graph.zones.get(destination)
                    zone_color = zone_obj.color if zone_obj else None

                    if destination == self.graph.end_zone:
                        color_key = zone_color if zone_color else "rainbow"
                    elif zone_color:
                        color_key = zone_color
                    elif zone_obj and zone_obj.zone_type == "restricted":
                        color_key = "orange"
                    else:
                        color_key = "cyan"

                    dest_str = self._colorize(destination, color_key)

                formatted_moves.append(f"{drone_str}-{dest_str}")

            turn_prefix = self._colorize(f"Turn {turn:02d}:", "yellow")
            moves_payload = " | ".join(formatted_moves)
            print(f"{turn_prefix} {moves_payload}")

    def print_summary(self, output: list[str]) -> None:
        """Print the final run metrics footprint.

        Displays the total steps taken by the drones in a clean formatted
        block.

        Args:
            output (list[str]): The list of completed turn logs.
        """
        print(f"\n{self._colorize('Total turns:', 'bold')}", end=" ")
        print(f"{self._colorize(str(len(output)), 'green')}\n")
