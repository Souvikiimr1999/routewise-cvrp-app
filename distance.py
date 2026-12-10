"""Integer EUC_2D distance calculations, rounding each edge independently."""
from __future__ import annotations

import math
from parser import CVRPInstance


def edge_distance(a: tuple[float, float], b: tuple[float, float]) -> int:
    return math.floor(math.hypot(a[0] - b[0], a[1] - b[1]) + 0.5)


def distance_matrix(instance: CVRPInstance) -> tuple[tuple[int, ...], dict[int, int]]:
    nodes = tuple(instance.coordinates)
    matrix = tuple(tuple(edge_distance(instance.coordinates[a], instance.coordinates[b])
                         for b in nodes) for a in nodes)
    return matrix, {node: i for i, node in enumerate(nodes)}


def route_distance(route: list[int] | tuple[int, ...], matrix, index: dict[int, int]) -> int:
    return sum(matrix[index[a]][index[b]] for a, b in zip(route, route[1:]))
