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
    """A map configuration file text parser.

    Processes line-by-line plaintext maps, handles key-value bracket metadata
    extractions, performs type formatting, and uses Pydantic validation schemas
    to compile a complete, verified spatial Graph network.
    """

    zone_metadata_keys = {"zone", "color", "max_drones"}
    connection_metadata_keys = {"max_link_capacity"}
    valid_colors = {
        "black", "red", "green", "yellow", "blue", "purple", "cyan",
        "orange", "brown", "gold", "maroon", "darkred",
        "violet", "crimson", "rainbow",
        }

    def __init__(self) -> None:
        """Initialize the map configuration parser instance layout states."""
        self.seen_content_line = False

    def parse_file(self, file_path: str) -> Graph:
        """Read a structured configuration file path and parse it into a
        network Graph.

        Manages file streams, orchestrates comment filtering, enforces file
        header constraints
        (e.g., drone counts must precede spatial data), and coordinates final
        global graph checks.

        Args:
            file_path (str): The relative or absolute platform path to
            the target map file.

        Returns:
            Graph: The fully populated and syntactically validated network
            layout model.

        Raises:
            ParsingError: If file access fails, syntax schemas are violated,
            or graph topology
                constraints fail verification rules.
        """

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
            if not self.seen_content_line:
                raise ParsingError(0, "file is empty")
            
            if graph.start_zone and graph.end_zone:
                start_hub = graph.zones.get(graph.start_zone)
                end_hub = graph.zones.get(graph.end_zone)
                
                if start_hub and end_hub:
                    if start_hub.x == end_hub.x and start_hub.y == end_hub.y:
                        raise MapValidationError(
                            line_number,
                            (f"both {graph.start_zone} and " + 
                             f"{graph.end_zone} should have unique coordinates")
                        )

            graph.complete_graph_validation(line_number)
        except OSError as error:
            raise ParsingError(0, f"cannot read file: {error}") from error
        except MapValidationError as error:
            raise ParsingError(0, str(error)) from error

        return graph

    def _remove_comments(self, line: str) -> str:
        """Strip inline and trailing shell-style '#' comments from a line.

        Args:
            line (str): The raw text line extracted from the configuration
            file stream.

        Returns:
            str: The stripped line string with leading, trailing, and comment
            spaces cleared.
        """

        return line.split('#', 1)[0].strip()

    def _parse_int(self, raw_val: str, line_nbr: int, field: str) -> int:
        """Cast a raw configuration value token safely into an integer value.

        Args:
            raw_val (str): The text fragment representing a numeric value.
            line_nbr (int): The current file line number position index for
            debugging context.
            field (str): The text designation label of the target attribute
            being extracted.

        Returns:
            int: The calculated integer representation value.

        Raises:
            ParsingError: If cast conversions fail string validation checks.
        """

        try:
            return int(raw_val)

        except ValueError as error:
            raise ParsingError(
                line_nbr,
                f"{field} must be an integer",
            ) from error

    def _parse_positive_int(self,
                            raw_val: str, line_nbr: int, field: str) -> int:
        """Verify and cast a raw text sequence token into a strictly positive
        integer.

        Args:
            raw_val (str): The text fragment representing a numeric value.
            line_nbr (int): The current file line number position index for
            debugging context.
            field (str): The text designation label of the target attribute
            being extracted.

        Returns:
            int: The validated positive integer value.

        Raises:
            ParsingError: If values evaluate equal to or less than zero, or if
            cast parsing fails.
        """

        parsed_value = self._parse_int(raw_val, line_nbr, field)

        if parsed_value <= 0:
            raise ParsingError(
                line_nbr,
                f"{field} must be a positive integer",
            )

        return parsed_value

    def _parse_drones_nbr(self, graph: Graph, line: str,
                          line_nbr: int) -> None:
        """Validate and apply the operational total drone constraint for
        the simulation graph.

        Args:
            graph (Graph): The network storage model under compilation.
            line (str): The processed string content line.
            line_nbr (int): The absolute file tracking line index location.

        Raises:
            ParsingError: If metadata brackets are present, parameters
            are missing, formatting syntax is breached, or if duplicate
            configuration declarations are encountered.
        """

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
        """Isolate bracketed inline metadata blocks from standard line
        statements.

        Args:
            line (str): The raw processed statement line to evaluate.
            line_nbr (int): The absolute file tracking line index location.

        Returns:
            tuple[str, Dict[str, str]]: A tuple containing:
                - The primary content body token string with metadata blocks
                cleared.
                - A mapped dictionary of key-value parameters parsed inside
                the brackets.

        Raises:
            ParsingError: If bracket bounds mismatch, contain trailing trash
            text, or lack structural content.
        """

        if "]" not in line:
            return line.strip(), {}

        opened_idx = line.rfind("[")
        closed_idx = line.rfind("]")

        if opened_idx == -1 or closed_idx == -1:
            return line.strip(), {}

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
        """Convert a continuous block of text parameters into structured
        key-value configurations.

        Parses space-separated parameter lists formatted as `key=value`.

        Args:
            metadata_text (str): The inner content extracted from structural
            bracket groups.
            line_nbr (int): The current tracking line number for contextual
            trace reports.

        Returns:
            Dict[str, str]: A dynamic mapping configuration dictionary
            containing parsed parameters.

        Raises:
            ParsingError: If assignment operators are missing, fields contain
            empty tokens, or if duplicate configuration options are declared.
        """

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
        """Parse, validate, and construct a functional network zone node
        object.

        Evaluates space-separated layout syntax rules, ensures color
        parameters fall within recognized palettes, maps special behavior
        flags, and passes values to Pydantic objects.

        Args:
            content (str): The primary line body indicating spatial and
            positional definitions.
            metadata (Dict[str, str]): Extra parameter configurations pulled
            from the line payload.
            line_nbr (int): The current tracking line number
            for contextual trace reports.

        Returns:
            Zone: A fully validated spatial node entity model.

        Raises:
            ParsingError: If component dimensions are mismatched,
            parameter data typing checks fail, colors/types are unrecognized,
            or schema structural validation fails.
        """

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

        # if color and color not in self.valid_colors:
        #     raise ParsingError(
        #         line_nbr,
        #         f"invalid color '{color}'. "
        #         f"Expected one of: {', '.join(sorted(self.valid_colors))}"
        #     )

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
        """Parse, validate, and construct a bidirectional link connection edge.

        Extracts connection layouts, extracts optional link capacities,
        and maps them through the ConnectionData structural schema models.

        Args:
            content (str): The primary line body indicating link parameters.
            metadata (Dict[str, str]): Extra parameter configurations pulled
            from the line payload. line_nbr (int): The current tracking line
            number for contextual trace reports.

        Returns:
            Connection: A validated bidirectional graph link connection model.

        Raises:
            ParsingError: If token components are empty, spacing models
            are corrupted, delimiter notation is broken, or baseline validator
            structures fail.
        """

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
        """Flatten complex nested Pydantic ValidationErrors into clear,
        single-line error messages.

        Args:
            error (ValidationError): The caught structural model validation
            exception object.

        Returns:
            str: A formatted debugging string summarizing the target field
            path and the error message.
        """

        first_error: ErrorDetails = error.errors()[0]
        location = ".".join(str(part) for part in first_error["loc"])
        message = str(first_error["msg"])

        return f"{location}: {message}"

    def _parse_line(self, graph: Graph, line: str, line_nbr: int) -> None:
        """Route a stripped content line string to its specialized parser
        subsystem handler.

        Evaluates routing prefix parameters to decode role classifications
        (e.g., start_hub, end_hub, basic hubs, connections) and updates
        the target compilation graph.

        Args:
            graph (Graph): The central tracking network model topology
            instance.
            line (str): The configuration line text.
            line_nbr (int): The current line sequence index value within
            the file stream tracking bounds.

        Raises:
            ParsingError: If line formatting parameters are unrecognized or
            structural constraints fail validation rules.
        """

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
        """Ensure an extracted metadata mapping block contains only approved
        property parameter keys.

        Args:
            metadata (Dict[str, str]): The dictionary collection of parameters
            to evaluate.
            allowed_keys (set[str]): A whitelist set containing allowed
            parameter keys for that category.
            line_nbr (int): The active line number track for reporting
            processing discrepancies.

        Raises:
            ParsingError: If any unwhitelisted parameter keys are discovered
            inside the metadata dictionary.
        """

        for key in metadata:
            if key not in allowed_keys:
                raise ParsingError(
                    line_nbr,
                    f"Unknow metadata key: {key}"
                )
