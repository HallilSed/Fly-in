import argparse
import sys
from typing import Dict

class MapParser():

    def parse_file(self, file_path: str) -> Dict:

        parsed = argparse.ArgumentParser(description="Fly-in")
        parsed.add_argument("map", default="maps/easy/03_basic_capacity.txt")

        return parsed.parse_args(file_path)

    def validating_input_map(self) -> None:

        try:
            



def main() -> None:

    """The entry for the program"""

    parse = MapParser()
    graph = parse.parse_file("maps/easy")
    parse.validating_input_map()


if __name__ == "__main__":
    main()
    sys.exit(1)
