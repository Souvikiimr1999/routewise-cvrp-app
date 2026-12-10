"""Clarke-Wright plus deadline-bounded local search for CVRP."""
from __future__ import annotations

from dataclasses import dataclass
import random
import time
from distance import distance_matrix
from local_search import perturb, relocate, swap, two_opt
from parser import CVRPInstance
from validation import validate_solution


@dataclass
class SolveResult:
    routes: list[list[int]]
    total_distance: int | None
    elapsed_seconds: float
    best_found_seconds: float | None
    feasible: bool
    validation_errors: tuple[str, ...]
    capacity: int
    max_vehicles: int | None


def _clarke_wright(instance, mat, idx, capacity, deadline):
    depot=instance.depot
    customers=list(instance.customers)
    routes={i:[i] for i in customers}
    owner={i:i for i in customers}
    savings=[]
    for pos,i in enumerate(customers):
        if time.perf_counter()>=deadline: break
        for j in customers[pos+1:]:
            saving=mat[idx[depot]][idx[i]]+mat[idx[depot]][idx[j]]-mat[idx[i]][idx[j]]
            savings.append((saving,i,j))
    savings.sort(reverse=True)
    for _,i,j in savings:
        if time.perf_counter()>=deadline: break
        ri,rj=owner[i],owner[j]
        if ri==rj:continue
        a,b=routes[ri],routes[rj]
        if sum(instance.demands[n] for n in a)+sum(instance.demands[n] for n in b)>capacity:continue
        if a[-1]==i and b[0]==j: merged=a+b
        elif a[0]==i and b[-1]==j: merged=b+a
        elif a[-1]==j and b[0]==i: merged=b+a
        elif a[0]==j and b[-1]==i: merged=a+b
        else:continue
        routes[ri]=merged
        del routes[rj]
        for n in merged:owner[n]=ri
    return [r[:] for r in routes.values()]


def _reduce_fleet(routes, instance, mat, idx, capacity, max_vehicles, deadline):
    depot=instance.depot
    while len(routes)>max_vehicles and time.perf_counter()<deadline:
        best=None
        loads=[sum(instance.demands[n] for n in r) for r in routes]
        for i in range(len(routes)):
            for j in range(i+1,len(routes)):
                if time.perf_counter()>=deadline:return None
                if loads[i]+loads[j]>capacity:continue
                a,b=routes[i],routes[j]
                variants=((a,b),(list(reversed(a)),b),(a,list(reversed(b))),(list(reversed(a)),list(reversed(b))))
                for left,right in variants:
                    delta=mat[idx[left[-1]]][idx[right[0]]]-mat[idx[left[-1]]][idx[depot]]-mat[idx[depot]][idx[right[0]]]
                    if best is None or delta<best[0]:best=(delta,i,j,left+right)
        if best is None:return None
        _,i,j,merged=best
        routes[i]=merged
        routes.pop(j)
    return routes if len(routes)<=max_vehicles else None


def solve_cvrp(instance: CVRPInstance, *, capacity: int | None = None,
               max_vehicles: int | None = None, time_limit: float = 30.0,
               seed: int = 42) -> SolveResult:
    """Solve from scratch using the same defaults in CLI and Streamlit."""
    start=time.perf_counter()
    cap=instance.capacity if capacity is None else int(capacity)
    if cap<=0:raise ValueError("Vehicle capacity must be positive")
    if max_vehicles is not None and max_vehicles<1:raise ValueError("Fleet size must be positive")
    if any(instance.demands[n]>cap for n in instance.customers):
        elapsed=time.perf_counter()-start
        return SolveResult([],None,elapsed,None,False,("At least one customer demand exceeds the selected capacity",),cap,max_vehicles)
    seconds=float(time_limit)
    budget=max(0.01,min(seconds,30.0)-max(0.1,min(0.5,seconds*0.02)))
    deadline=start+budget
    matrix,index=distance_matrix(instance)
    customer_routes=_clarke_wright(instance,matrix,index,cap,deadline)
    if max_vehicles is not None and len(customer_routes)>max_vehicles:
        customer_routes=_reduce_fleet(customer_routes,instance,matrix,index,cap,max_vehicles,deadline)
    if customer_routes is None:
        elapsed=time.perf_counter()-start
        return SolveResult([],None,elapsed,None,False,("No feasible solution found within the selected fleet limit and time budget",),cap,max_vehicles)
    routes=[[instance.depot,*r,instance.depot] for r in customer_routes]
    initial=validate_solution(instance,routes,cap,max_vehicles)
    if not initial.feasible:
        elapsed=time.perf_counter()-start
        return SolveResult(routes,initial.total_distance,elapsed,None,False,initial.errors,cap,max_vehicles)
    best=[r[:] for r in routes]
    best_distance=initial.total_distance
    best_at=time.perf_counter()-start
    rng=random.Random(seed)
    current=[r[:] for r in routes]
    iteration=0
    while time.perf_counter()<deadline:
        changed=two_opt(current,matrix,index,deadline)
        while time.perf_counter()<deadline:
            moved=relocate(current,instance.demands,cap,matrix,index,deadline)
            if not moved:break
            changed=True
        while time.perf_counter()<deadline:
            moved=swap(current,instance.demands,cap,matrix,index,deadline)
            if not moved:break
            changed=True
        check=validate_solution(instance,current,cap,max_vehicles)
        if check.feasible and check.total_distance<best_distance:
            best=[r[:] for r in current]
            best_distance=check.total_distance
            best_at=time.perf_counter()-start
        iteration+=1
        if time.perf_counter()>=deadline:break
        if not changed or iteration%2==0:
            current=[r[:] for r in best]
            if perturb(current,instance.demands,cap,matrix,index,rng,deadline,
                       count=min(4,max(1,len(instance.customers)//80))):
                continue
            break
    elapsed=time.perf_counter()-start
    final=validate_solution(instance,best,cap,max_vehicles)
    return SolveResult(best if final.feasible else [],final.total_distance if final.feasible else None,
                       elapsed,best_at,final.feasible,final.errors,cap,max_vehicles)
