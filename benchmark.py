"""Reproducible local benchmark CLI, using the same solver defaults as the app."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from parser import parse_vrp
from solver import solve_cvrp
from validation import validate_solution

REFERENCES={"Instance_1.vrp":66154,"Instance_2.vrp":19712,"Instance_3.vrp":65449}


def run_file(path: str | Path, time_limit: float=30.0, seed: int=42) -> dict:
    path=Path(path)
    instance=parse_vrp(path.read_bytes())
    result=solve_cvrp(instance,time_limit=time_limit,seed=seed)
    validation=validate_solution(instance,result.routes,result.capacity,result.max_vehicles) if result.routes else None
    reference=REFERENCES.get(path.name)
    return {"instance":path.name,"customers":len(instance.customers),"capacity":instance.capacity,
            "distance":result.total_distance,"vehicles":len(result.routes),"elapsed_seconds":result.elapsed_seconds,
            "best_found_seconds":result.best_found_seconds,"feasible":bool(validation and validation.feasible),
            "validation_errors":list(result.validation_errors),
            "reference_distance":reference,
            "gap_percent":((result.total_distance-reference)/reference*100 if reference and result.total_distance is not None else None),
            "routes":result.routes}


def main():
    parser=argparse.ArgumentParser(description="Run ROUTEWISE CVRP solver locally")
    parser.add_argument("files",nargs="+",help="One or more standard .vrp files")
    parser.add_argument("--time-limit",type=float,default=30.0)
    parser.add_argument("--seed",type=int,default=42)
    args=parser.parse_args()
    results=[]
    for file in args.files:
        result=run_file(file,args.time_limit,args.seed)
        results.append(result)
        print(json.dumps({k:v for k,v in result.items() if k!="routes"},indent=2))
        if result["routes"]:
            print("Routes:",json.dumps(result["routes"]))
    print("\nBenchmark comparison")
    print("Instance | Our distance | Reference | Gap % | Vehicles | Runtime (s) | Feasibility")
    print("--- | ---: | ---: | ---: | ---: | ---: | :---:")
    for result in results:
        print(f"{result['instance']} | {result['distance'] if result['distance'] is not None else '—'} | "
              f"{result['reference_distance'] if result['reference_distance'] is not None else '—'} | "
              f"{result['gap_percent']:.2f}%" if result["gap_percent"] is not None else
              f"{result['instance']} | {result['distance'] if result['distance'] is not None else '—'} | — | —",end="")
        print(f" | {result['vehicles']} | {result['elapsed_seconds']:.2f} | "
              f"{'FEASIBLE' if result['feasible'] else 'NOT FEASIBLE'}")


if __name__=="__main__":main()
