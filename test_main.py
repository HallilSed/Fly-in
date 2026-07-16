import argparse
from exceptions import ParsingError, PathNotFoundError
from parser import MapParser
from pathfinder import Pathfinder
from renderer import Renderer
from simulation import Simulation


class SimulationRunner:
    """Orchestrates the lifecycle of the drone pathfinding simulation.

    Handles argument parsing, map text decoding, parallel route discovery,
    space-time multi-agent execution, and final terminal rendering loops.
    """

    def __init__(self) -> None:
        """Initialize the simulation runner and setup CLI parameters."""
        self.parser = argparse.ArgumentParser(
            description="Run the drone pathfinding simulation."
        )
        self._setup_arguments()

    def _setup_arguments(self) -> None:
        """Configure command line interface positional and optional arguments."""
        self.parser.add_argument(
            "target_file",
            help="Path to the map file (e.g. maps/easy/01_basic_test.txt)"
        )
        self.parser.add_argument(
            "--capacity-info",
            action="store_true",
            help="Display zone capacity info"
        )

    def run(self, args_list: list[str] | None = None) -> None:
        """Execute the core pipeline steps of the simulation.

        Args:
            args_list (list[str] | None): Optional explicit arguments list.
                Defaults to sys.argv if None.
        """
        args = self.parser.parse_args(args_list)
        map_path = args.target_file

        map_parser = MapParser()

        try:
            graph = map_parser.parse_file(map_path)

            pathfinder = Pathfinder(graph)
            candidate_paths = pathfinder.find_candidate_paths(
                max_paths=100,
                max_extra_cost=30,
            )

            simulation = Simulation(graph, candidate_paths)
            output = simulation.run()

            renderer = Renderer(graph, use_color=True)

        except (ParsingError,
                PathNotFoundError,
                RuntimeError,
                ValueError) as error:
            print(f"Failed: {error}")
            return

        print("\nRendered simulation:")
        capacity_info = simulation.time_expanded_occupancy if args.capacity_info else None
        renderer.print_simulation(output, capacity_info, graph)

        print("\nRendered summary:")
        renderer.print_summary(output)


if __name__ == "__main__":
    runner = SimulationRunner()
    runner.run()