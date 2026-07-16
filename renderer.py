from graph import Graph
import colored


class Renderer:
    """Terminal graphics utility for simulation output streams.

    Provides clean, colorized ANSI output indicating drone transitions,
    zone arrivals, and total turn metrics.
    """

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

    def _get_dynamic_color(self, color_key: str) -> str:
        """Dynamic color library resolver using the 'colored' package.
        
        Falls back to standard white if the library does not recognize 
        the color name or throws an exception.
        """
        try:
            return colored.fg(color_key)
        except Exception:
            try:
                return colored.fg("white")
            except Exception:
                return "\033[37m"

    def _colorize(self, text: str, color_key: str) -> str:
        """Apply terminal color sequences securely if enabled."""
        if not self.use_color:
            return text

        reset_code = colored.attr("reset")

        if color_key == "bold":
            return f"{colored.attr('bold')}{text}{reset_code}"
        if color_key == "reset":
            return f"{reset_code}{text}"

        if color_key == "rainbow":
            rainbow_colors = ["red", "orange", "yellow", "green", "blue", "purple"]
            rainbow_codes = [self._get_dynamic_color(c) for c in rainbow_colors]
            
            return "".join(
                f"{rainbow_codes[i % len(rainbow_codes)]}{char}"
                for i, char in enumerate(text)
            ) + reset_code

        color_code = self._get_dynamic_color(color_key)
        return f"{color_code}{text}{reset_code}"

    def print_simulation(self, output: list[str], capacity_info: dict,
                         graph: Graph) -> None:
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

            if capacity_info:
                cap = []
                turn_occ = capacity_info.get(turn, {})
                for zone_name in sorted(graph.zones.keys()):
                    zone_obj = graph.zones[zone_name]
                    curr_occ = turn_occ.get(zone_name, 0)
                    max_cap = zone_obj.max_drones
                    cap.append(f" {zone_name} : {curr_occ} / {max_cap}")
                print(f"Capacity : {' | '.join(cap)}")

    def print_summary(self, output: list[str]) -> None:
        """Print the final run metrics footprint.

        Displays the total steps taken by the drones in a clean formatted
        block.

        Args:
            output (list[str]): The list of completed turn logs.
        """
        print(f"\n{self._colorize('Total turns:', 'bold')}", end=" ")
        print(f"{self._colorize(str(len(output)), 'green')}\n")
