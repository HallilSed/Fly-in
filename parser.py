from connection import Connection
from validating_data import ZoneData, ConnectionData
from zone import Zone
from graph import Graph
from typing import Dict
from exceptions import ParsingError, MapValidationError
from pydantic import ValidationError
from pydantic_core import ErrorDetails
from validating_data import ZoneType


class MapParser:
    """Parse map file into a Graph object"""

    zone_metadata_keys = {"zone", "color", "max_drones"}
    connection_metadata_keys = {"max_link_capacity"}
    valid_colors = {
        "black", "red", "green", "yellow", "blue", "purple", "cyan",
        "orange", "brown", "gold", "maroon", "darkred",
        "violet", "crimson", "rainbow",
        }

    def __init__(self) -> None:
        self.seen_content_line = False

    def parse_file(self, file_path: str) -> Graph:
        """Parse a map file and return a Graph"""

        try:
            self.seen_content_line = False
            with open(file_path, "r", encoding='utf-8') as file:
                graph = Graph()
                line_number = 0
                for line_number, raw_line in enumerate(file, start=1):
                    line = self._remove_comments(raw_line)

                    if not line:
                        continue
                    if not self.seen_content_line:
                        if not line.startswith("nb_drones"):
                            raise ParsingError(
                                line_number,
                                "first line must be nb_drones"
                            )
                        self.seen_content_line = True
                    self._parse_line(graph, line, line_number)
            if line_number == 0:
                raise ParsingError(0, "file is empty")

            graph.complete_graph_validation(line_number)
        except OSError as error:
            raise ParsingError(0, f"cannot read file: {error}") from error
        except MapValidationError as error:
            raise ParsingError(0, str(error)) from error

        return graph

    def _remove_comments(self, line: str) -> str:
        """remove comments from a line"""

        return line.split('#', 1)[0].strip()

    def _parse_int(self, raw_val: str, line_nbr: int, field: str) -> int:
        """parse string as an integer"""

        try:
            return int(raw_val)

        except ValueError as error:
            raise ParsingError(
                line_nbr,
                f"{field} must be an integer",
            ) from error

    def _parse_positive_int(self,
                            raw_val: str, line_nbr: int, field: str) -> int:
        """Parse string as a positive integer"""

        parsed_value = self._parse_int(raw_val, line_nbr, field)

        if parsed_value <= 0:
            raise ParsingError(
                line_nbr,
                f"{field} must be a positive integer",
            )

        return parsed_value

    def _parse_drones_nbr(self, graph: Graph, line: str,
                          line_nbr: int) -> None:
        """Parse number of drones"""

        if "[" in line or "]" in line:
            raise ParsingError(
                line_nbr, "nb_drones line cannot contain metadata"
                )
        raw_val = line.removeprefix("nb_drones:").strip()
        if not raw_val:
            raise ParsingError(
                line_nbr, "missing a number of drones")
        if " " in raw_val:
            raise ParsingError(
                line_nbr, "nb_drone must contain a single-positive integer")

        n_drones = self._parse_positive_int(raw_val, line_nbr, "nb_drones")
        if graph.nbr_drones != 0:
            raise ParsingError(
                line_nbr, "duplicate nb_drones definition"
            )
        graph.nbr_drones = n_drones

    def _split_metadata(self, line: str,
                        line_nbr: int) -> tuple[str, Dict[str, str]]:
        """Parse metadata block into a dictionary"""

        has_open = "[" in line
        has_close = "]" in line

        if not has_open and not has_close:
            return line.strip(), {}

        if line.count("[") != 1 or line.count("]") != 1:
            raise ParsingError(
                line_nbr, "metadata must contain exactly one '[' and ']'")
        opened_idx = line.index("[")
        closed_idx = line.index("]")

        if closed_idx < opened_idx:
            raise ParsingError(
                line_nbr,
                "metadata closing bracket appears before opening bracket"
            )
        trailing = line[closed_idx + 1:].strip()
        if trailing:
            raise ParsingError(
                line_nbr, "unexpected content after metadata block"
            )
        content = line[:opened_idx].strip()
        metadata_text = line[opened_idx + 1: closed_idx].strip()

        if not content:
            raise ParsingError(
                line_nbr, "missing content before metadata"
            )
        metadata = self._parse_metadata(metadata_text, line_nbr)

        return content, metadata

    def _parse_metadata(self, metadata_text: str,
                        line_nbr: int) -> Dict[str, str]:
        """Parse metdata block into a dictionary"""

        metadata: Dict[str, str] = {}

        if not metadata_text:
            return metadata

        items = metadata_text.split()
        for item in items:
            if item.count('=') != 1:
                raise ParsingError(
                    line_nbr,
                    f"Invalid metadata item: {item}"
                )
            key, val = item.split('=', 1)
            if not key:
                raise ParsingError(
                    line_nbr,
                    f"metadata key cannot be empty in item: {item}"
                )
            if not val:
                raise ParsingError(
                    line_nbr,
                    f"metadata value cannot be empty in item: {item}"
                )
            if key in metadata:
                raise ParsingError(
                    line_nbr,
                    f"duplicate metadata key: {key}"
                )
            metadata[key] = val
        return metadata

    def _parse_zone_line(self, content: str,
                         metadata: Dict[str, str], line_nbr: int) -> Zone:
        """Parse a zone line"""

        self._validate_metadata_keys(metadata, self.zone_metadata_keys,
                                     line_nbr)

        raw_zone = content.split(":", 1)[1].strip()
        parts = raw_zone.split()

        if len(parts) != 3:
            raise ParsingError(
                line_nbr,
                "zone format must be: <name> <x> <y>"
            )
        name, raw_x, raw_y = parts
        x = self._parse_int(raw_x, line_nbr, "x coordinate")
        y = self._parse_int(raw_y, line_nbr, "y coordinate")

        raw_zone_type = metadata.get("zone", "normal")

        try:
            zone_type = ZoneType(raw_zone_type)
        except ValueError:
            raise ParsingError(
                line_nbr,
                f"invalid zone type '{raw_zone_type}'. "
                "Expected one of: normal, blocked, restricted, priority",
            )
        color = metadata.get("color")
        max_drones = 1

        if color and color not in self.valid_colors:
            raise ParsingError(
                line_nbr,
                f"invalid color '{color}'. "
                f"Expected one of: {', '.join(sorted(self.valid_colors))}"
            )

        if "max_drones" in metadata:
            max_drones = self._parse_positive_int(
                metadata["max_drones"],
                line_nbr,
                "max_drones",
            )
        try:
            zone_data = ZoneData(
                name=name,
                x=x,
                y=y,
                color=color,
                max_drones=max_drones,
                zone_type=zone_type,
            )
        except ValidationError as error:
            raise ParsingError(
                line_nbr,
                self._format_pydantic_error(error),
            ) from error

        return Zone(
            name=zone_data.name,
            x=zone_data.x,
            y=zone_data.y,
            color=zone_data.color,
            max_drones=zone_data.max_drones,
            zone_type=zone_data.zone_type,
        )

    def _parse_connection_line(self, content: str,
                               metadata: Dict[str, str],
                               line_nbr: int) -> Connection:
        """Parse a connection line"""

        self._validate_metadata_keys(metadata, self.connection_metadata_keys,
                                     line_nbr)

        raw_connection = content.removeprefix("connection:").strip()
        if not raw_connection:
            raise ParsingError(line_nbr, "missing connection value")
        if " " in raw_connection:
            raise ParsingError(
                line_nbr, "connection must use format <zone1>-<zone2>"
                )
        if raw_connection.count("-") != 1:
            raise ParsingError(
                line_nbr, "connection must contain one dash separator"
            )

        zone_a, zone_b = raw_connection.split("-", 1)
        max_link_capacity = 1
        if "max_link_capacity" in metadata:
            max_link_capacity = self._parse_positive_int(
                metadata["max_link_capacity"],
                line_nbr,
                "max_link_capacity",
            )
        try:
            connection_data = ConnectionData(
                zone_a=zone_a,
                zone_b=zone_b,
                max_link_capacity=max_link_capacity,
            )
        except ValidationError as error:
            raise ParsingError(
                line_nbr,
                self._format_pydantic_error(error),
            ) from error

        return Connection(
            zone_a=connection_data.zone_a,
            zone_b=connection_data.zone_b,
            max_link_capacity=connection_data.max_link_capacity,
        )

    def _format_pydantic_error(self, error: ValidationError) -> str:
        """Convert a pydantic error into a short readable message"""

        first_error: ErrorDetails = error.errors()[0]
        location = ".".join(str(part) for part in first_error["loc"])
        message = str(first_error["msg"])

        return f"{location}: {message}"

    def _parse_line(self, graph: Graph, line: str, line_nbr: int) -> None:
        """Parnse non-empty line"""

        if line.startswith("nb_drones:"):
            self._parse_drones_nbr(graph, line, line_nbr)
            return
        content, metadata = self._split_metadata(line, line_nbr)

        try:
            if content.startswith("start_hub:"):
                zone = self._parse_zone_line(content, metadata, line_nbr)
                graph.add_zone(zone, line_nbr, is_start=True)
                return
            if content.startswith("end_hub:"):
                zone = self._parse_zone_line(content, metadata, line_nbr)
                graph.add_zone(zone, line_nbr, is_end=True)
                return
            if content.startswith("hub:"):
                zone = self._parse_zone_line(content, metadata, line_nbr)
                graph.add_zone(zone, line_nbr)
                return
            if content.startswith("connection:"):
                connection = self._parse_connection_line(content,
                                                         metadata,
                                                         line_nbr)
                graph.add_connection(line_nbr, connection)
                return

        except MapValidationError as error:
            raise ParsingError(line_nbr, str(error)) from error
        raise ParsingError(line_nbr, f"Unkown line type: {line}")

    def _validate_metadata_keys(self, metadata: Dict[str, str],
                                allowed_keys: set[str], line_nbr: int) -> None:
        """Validate metadata that contains only alowed keys"""

        for key in metadata:
            if key not in allowed_keys:
                raise ParsingError(
                    line_nbr,
                    f"Unknow metadata key: {key}"
                )
