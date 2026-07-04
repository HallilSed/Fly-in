from src.simulation import Simulation
from src.exceptions import ParsingError, PathNotFoundError
from src.parser import MapParser
from src.pathfinder import Pathfinder


# def main() -> None:
#     """Test parser output."""
#     parser = MapParser()

#     try:
#         graph = parser.parse_file("maps/easy/03_basic_capacity.txt")
#     except ParsingError as error:
#         print(f"Parser failed: {error}")
#         return

#     print("Parser succeeded.")
#     print(f"Drones: {graph.nbr_drones}")
#     print(f"Start: {graph.start_zone}")
#     print(f"End: {graph.end_zone}")

#     print("\nZones:")
#     for zone_name, zone in graph.zones.items():
#         print(
#             f"  {zone_name}: "
#             f"x={zone.x}, y={zone.y}, "
#             f"type={zone.zone_type}, "
#             f"color={zone.color}, "
#             f"max_drones={zone.max_drones}"
#         )

#     print("\nConnections:")
#     for key, connection in graph.connections.items():
#         print(
#             f"  {key}: "
#             f"{connection.zone_a} <-> {connection.zone_b}, "
#             f"max_link_capacity={connection.max_link_capacity}"
#         )

#     print("\nAdjacency:")
#     for zone_name, neighbors in graph.adjacency.items():
#         print(f"  {zone_name}: {neighbors}")


# def main() -> None:
#     """Test parser and pathfinding."""
#     parser = MapParser()

#     try:
#         graph = parser.parse_file("maps/easy/03_basic_capacity.txt")
#         pathfinder = Pathfinder(graph)
#         path = pathfinder.find_shortest_path()
#         cost = pathfinder.calculate_path_cost(path)

#     except (ParsingError, PathNotFoundError) as error:
#         print(f"Failed: {error}")
#         return

#     print("Parser succeeded.")
#     print(f"Drones: {graph.nbr_drones}")
#     print(f"Start: {graph.start_zone}")
#     print(f"End: {graph.end_zone}")

#     print("\nShortest path:")
#     print(" -> ".join(path))
#     print(f"Cost: {cost}")


# if __name__ == "__main__":
#     main()




# def main() -> None:
#     """Test parser, pathfinding, and simulation."""
#     parser = MapParser()

#     try:
#         graph = parser.parse_file("maps/easy/03_basic_capacity.txt")

#         pathfinder = Pathfinder(graph)
#         path = pathfinder.find_shortest_path()
#         cost = pathfinder.calculate_path_cost(path)

#         simulation = Simulation(graph, path)
#         output = simulation.run()

#     except (ParsingError, PathNotFoundError) as error:
#         print(f"Failed: {error}")
#         return

#     print("Parser succeeded.")
#     print(f"Drones: {graph.nbr_drones}")
#     print(f"Start: {graph.start_zone}")
#     print(f"End: {graph.end_zone}")

#     print("\nShortest path:")
#     print(" -> ".join(path))
#     print(f"Cost: {cost}")

#     print("\nSimulation:")
#     for line in output:
#         print(line)


# if __name__ == "__main__":
#     main()

def main() -> None:
    """Test parser, pathfinding, and simulation."""
    parser = MapParser()
    map_path = "maps/easy/03_basic_capacity.txt"

    try:
        graph = parser.parse_file(map_path)

        pathfinder = Pathfinder(graph)
        path = pathfinder.find_shortest_path()

        simulation = Simulation(graph, path)
        output = simulation.run()

    except (ParsingError, PathNotFoundError, RuntimeError) as error:
        print(f"Failed: {error}")
        return

    print("Shortest path:")
    print(" -> ".join(path))

    print("\nSimulation:")
    for line in output:
        print(line)


if __name__ == "__main__":
    main()
