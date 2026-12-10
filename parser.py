"""In-memory parser for standard TSPLIB CVRP files."""
from __future__ import annotations

from dataclasses import dataclass
from typing import BinaryIO


@dataclass(frozen=True)
class CVRPInstance:
    name: str
    dimension: int
    capacity: int
    edge_weight_type: str
    coordinates: dict[int, tuple[float, float]]
    demands: dict[int, int]
    depot: int

    @property
    def customers(self) -> tuple[int, ...]:
        return tuple(node for node in self.coordinates if node != self.depot)


def parse_vrp(source: str | bytes | BinaryIO) -> CVRPInstance:
    """Parse a CVRP file or upload bytes without writing it to disk."""
    if hasattr(source, "read"):
        raw = source.read()
    else:
        raw = source
    if isinstance(raw, bytes):
        text = raw.decode("utf-8-sig")
    else:
        text = raw.lstrip("\ufeff")

    headers: dict[str, str] = {}
    coords: dict[int, tuple[float, float]] = {}
    demands: dict[int, int] = {}
    depots: list[int] = []
    section = "header"
    for line_no, line in enumerate(text.splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        upper = line.upper()
        if upper in {"NODE_COORD_SECTION", "DEMAND_SECTION", "DEPOT_SECTION"}:
            section = upper
            continue
        if upper in {"EOF", "DISPLAY_DATA_SECTION", "EDGE_WEIGHT_SECTION"}:
            if upper == "EOF":
                break
            section = upper
            continue
        if section == "header":
            if ":" in line:
                key, value = line.split(":", 1)
            else:
                parts = line.split(None, 1)
                if len(parts) != 2:
                    continue
                key, value = parts
            headers[key.strip().upper()] = value.strip()
        elif section == "NODE_COORD_SECTION":
            parts = line.split()
            if len(parts) < 3:
                raise ValueError(f"Line {line_no}: expected node id and two coordinates")
            node = int(parts[0])
            if node in coords:
                raise ValueError(f"Line {line_no}: duplicate coordinate for node {node}")
            coords[node] = (float(parts[1]), float(parts[2]))
        elif section == "DEMAND_SECTION":
            parts = line.split()
            if len(parts) < 2:
                raise ValueError(f"Line {line_no}: expected node id and demand")
            node, demand = int(parts[0]), int(parts[1])
            if node in demands:
                raise ValueError(f"Line {line_no}: duplicate demand for node {node}")
            demands[node] = demand
        elif section == "DEPOT_SECTION":
            node = int(line.split()[0])
            if node == -1:
                section = "after_depot"
            else:
                depots.append(node)

    required = ("DIMENSION", "CAPACITY", "EDGE_WEIGHT_TYPE")
    missing = [key for key in required if key not in headers]
    if missing:
        raise ValueError("Missing required header(s): " + ", ".join(missing))
    dimension, capacity = int(headers["DIMENSION"]), int(headers["CAPACITY"])
    edge_type = headers["EDGE_WEIGHT_TYPE"].upper()
    if edge_type != "EUC_2D":
        raise ValueError(f"Unsupported EDGE_WEIGHT_TYPE {edge_type!r}; expected EUC_2D")
    if len(coords) != dimension:
        raise ValueError(f"DIMENSION is {dimension}, but found {len(coords)} coordinates")
    if set(coords) != set(demands):
        raise ValueError("Coordinate and demand sections must contain the same node IDs")
    if len(depots) != 1 or depots[0] not in coords:
        raise ValueError("Expected exactly one valid depot in DEPOT_SECTION")
    if any(d < 0 for d in demands.values()) or capacity <= 0:
        raise ValueError("Demands must be nonnegative and capacity must be positive")
    depot = depots[0]
    if demands[depot] != 0:
        raise ValueError("Depot demand must be zero")
    oversized = [n for n in coords if n != depot and demands[n] > capacity]
    if oversized:
        raise ValueError(f"Customer demand exceeds capacity: {oversized[:5]}")
    return CVRPInstance(headers.get("NAME", "Uploaded CVRP"), dimension, capacity,
                        edge_type, coords, demands, depot)
