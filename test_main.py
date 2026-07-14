import argparse
from exceptions import ParsingError, PathNotFoundError
from parser import MapParser
from pathfinder import Pathfinder
from renderer import Renderer
from simulation import Simulation


def main() -> None:
    """Test parser, pathfinding, simulation, and rendering."""

    cli = argparse.ArgumentParser(
        description="Run the drone pathfinding simulation."
    )

    cli.add_argument(
        "target_file",
        help="Path to the map file (e.g. maps/easy/01_basic_test.txt)"
    )

    cli.add_argument(
        "--capacity-info",
        action="store_true",
        help="Display zone capacity info"
    )

    args = cli.parse_args()

    map_path = args.target_file

    parser = MapParser()

    try:
        graph = parser.parse_file(map_path)

        pathfinder = Pathfinder(graph)

        # shortest_path = pathfinder.find_shortest_path()
        # shortest_cost = pathfinder.calculate_path_cost(shortest_path)

        # shortest_paths = pathfinder.find_shortest_path()

        candidate_paths = pathfinder.find_candidate_paths(
            max_paths=100,
            max_extra_cost=30,
        )

        simulation = Simulation(graph, candidate_paths)
        output = simulation.run()

        renderer = Renderer(graph, use_color=True)

    except (
            ParsingError,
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
    main()
