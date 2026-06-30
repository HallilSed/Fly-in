class FlyInError(Exception):
    """Base Exception for the Fly-in project"""


class ParsingError(FlyInError):
    """Raised when parsing the map file fails."""

    def __init__(self, line_nbr: int, msg: str) -> str:
        """initilize a parsing error with a line information"""

        self.line_nbr = line_nbr
        self.msg = msg
        super().__init__(f"Prasing error on line {line_nbr}: {msg}")


class MapValidationError(FlyInError):
    """Raise when the parsed map is structurally invalid"""
