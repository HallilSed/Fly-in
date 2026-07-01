from src.exceptions import ParsingError
from src.parser import MapParser


def main() -> None:
    """Manually test parser."""
    parser = MapParser()

    try:
        graph = parser.parse_file("maps/easy/03_basic_capacity.txt")
    except ParsingError as error:
        print(f"Parser failed: {error}")
        return

    print("Parser succeeded.")
    print(f"Drones: {graph.nbr_drones}")
    print(f"Start: {graph.start_zone}")
    print(f"End: {graph.end_zone}")


if __name__ == "__main__":
    main()
