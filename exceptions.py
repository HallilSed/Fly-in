class FlyInError(Exception):
    """Base Exception for the Fly-in project"""


class PathNotFoundError(FlyInError):
    """Raise when no path found"""


class ParsingError(FlyInError):
    """Raised when parsing the map file fails."""

    def __init__(self, line_nbr: int | None, msg: str) -> None:
        """initilize a parsing error with a line information"""

        self.line_nbr = line_nbr
        self.msg = msg
        super().__init__(f"Parsing error on line {line_nbr}: {msg}")


class MapValidationError(FlyInError):
    """Raise when the parsed map is structurally invalid"""

    def __init__(self, line_nbr: int | None, message: str) -> None:
        """Initialize a map context verification structure anomaly
        exception instance.

        Args:
            line_nbr (int | None): The file row tracking location marker
            targeting the error zone.
            message (str): Explanatory text mapping out the specific
            validation requirement failure.

        Raises:
            ParsingError: Automatically wraps and raises a ParsingError
            translation context layer.
        """

        self.line_nbr = line_nbr
        self.message = message
        raise ParsingError(line_nbr, message)
