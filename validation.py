"""Independent feasibility and objective verification."""
from __future__ import annotations

from dataclasses import dataclass
from distance import edge_distance
from parser import CVRPInstance


@dataclass(frozen=True)
class ValidationResult:
    feasible: bool
    errors: tuple[str, ...]
    total_distance: int
    route_distances: tuple[int, ...]
    route_loads: tuple[int, ...]


def validate_solution(instance: CVRPInstance, routes: list[list[int]],
                      capacity: int | None = None, max_vehicles: int | None = None) -> ValidationResult:
    cap = instance.capacity if capacity is None else capacity
    errors: list[str] = []
    seen: list[int] = []
    distances: list[int] = []
    loads: list[int] = []
    if cap <= 0:
        errors.append("Capacity must be positive")
    if max_vehicles is not None and len(routes) > max_vehicles:
        errors.append(f"Fleet limit exceeded: {len(routes)} routes > {max_vehicles}")
    for ridx, route in enumerate(routes, 1):
        if len(route) < 3:
            errors.append(f"Route {ridx} is empty or missing a depot leg")
            distances.append(0); loads.append(0)
            continue
        if route[0] != instance.depot or route[-1] != instance.depot:
            errors.append(f"Route {ridx} does not start and end at depot {instance.depot}")
        customers = route[1:-1]
        seen.extend(customers)
        bad = [n for n in route if n not in instance.coordinates]
        if bad:
            errors.append(f"Route {ridx} contains unknown node IDs: {bad}")
            distances.append(0); loads.append(0)
            continue
        load = sum(instance.demands[n] for n in customers)
        loads.append(load)
        if load > cap:
            errors.append(f"Route {ridx} load {load} exceeds capacity {cap}")
        d = sum(edge_distance(instance.coordinates[a], instance.coordinates[b])
                for a, b in zip(route, route[1:]))
        distances.append(d)
    if len(seen) != len(set(seen)):
        errors.append("Duplicate customer visits detected")
    expected = set(instance.customers)
    actual = set(seen)
    if expected - actual:
        errors.append(f"Missing customers: {sorted(expected - actual)[:10]}")
    if actual - expected:
        errors.append(f"Non-customer or depot included as a customer: {sorted(actual - expected)[:10]}")
    return ValidationResult(not errors, tuple(errors), sum(distances), tuple(distances), tuple(loads))
