import sys


class FlyInError(Exception):
    """Base Exception for the Fly-in project"""


class PathNotFoundError(FlyInError):
    """Raise when no path found"""


class ParsingError(FlyInError):
    """Raised when parsing the map file fails."""

    def __init__(self, line_nbr: int, msg: str) -> str:
        """initilize a parsing error with a line information"""

        self.line_nbr = line_nbr
        self.msg = msg
        super().__init__(f"Parsing error on line {line_nbr}: {msg}")


class MapValidationError(FlyInError):
    """Raise when the parsed map is structurally invalid"""

    def __init__(self, line_nbr: int, message: str) -> None:
        """Initize a parsing error"""

        self.line_nbr = line_nbr
        self.message = message
        print(f"Parsing error on line {line_nbr}: {message}")
        sys.exit(1)
