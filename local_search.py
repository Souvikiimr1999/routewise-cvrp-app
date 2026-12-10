"""Deadline-aware 2-opt, relocate, swap and perturbation moves."""
from __future__ import annotations

import random
import time


def _dist(a, b, mat, idx):
    return mat[idx[a]][idx[b]]


def two_opt(routes, mat, idx, deadline):
    changed = False
    for r in routes:
        improved = True
        while improved and time.perf_counter() < deadline:
            improved = False
            n = len(r)
            for i in range(1, n - 2):
                if time.perf_counter() >= deadline: break
                for k in range(i + 1, n - 1):
                    delta = (_dist(r[i-1], r[k], mat, idx) + _dist(r[i], r[k+1], mat, idx)
                             - _dist(r[i-1], r[i], mat, idx) - _dist(r[k], r[k+1], mat, idx))
                    if delta < 0:
                        r[i:k+1] = reversed(r[i:k+1]); improved = changed = True
                        break
                if improved: break
    return changed


def relocate(routes, demands, capacity, mat, idx, deadline):
    # Best-improvement inter-route relocation; intra-route positions also considered.
    loads = [sum(demands[n] for n in r[1:-1]) for r in routes]
    best = None
    for si, src in enumerate(routes):
        for sp in range(1, len(src)-1):
            if time.perf_counter() >= deadline: return False
            node = src[sp]
            a, b = src[sp-1], src[sp+1]
            removal = _dist(a,b,mat,idx)-_dist(a,node,mat,idx)-_dist(node,b,mat,idx)
            for di, dst in enumerate(routes):
                if time.perf_counter() >= deadline: return False
                if di == si: continue
                if loads[di] + demands[node] > capacity: continue
                for dp in range(1, len(dst)):
                    if time.perf_counter() >= deadline: return False
                    c,d = dst[dp-1], dst[dp]
                    delta = removal + _dist(c,node,mat,idx)+_dist(node,d,mat,idx)-_dist(c,d,mat,idx)
                    if delta < -1e-9 and (best is None or delta < best[0]):
                        best=(delta,si,sp,di,dp)
    if best is None: return False
    _,si,sp,di,dp=best
    node=routes[si].pop(sp)
    if len(routes[si]) == 2:
        routes.pop(si)
        if si < di: di -= 1
    routes[di].insert(dp,node)
    return True


def swap(routes, demands, capacity, mat, idx, deadline):
    loads=[sum(demands[n] for n in r[1:-1]) for r in routes]
    best=None
    for i in range(len(routes)):
        for p in range(1,len(routes[i])-1):
            a=routes[i][p]
            for j in range(i+1,len(routes)):
                for q in range(1,len(routes[j])-1):
                    if time.perf_counter() >= deadline: return False
                    b=routes[j][q]
                    if loads[i]-demands[a]+demands[b]>capacity or loads[j]-demands[b]+demands[a]>capacity: continue
                    d1=(_dist(routes[i][p-1],b,mat,idx)+_dist(b,routes[i][p+1],mat,idx)
                        -_dist(routes[i][p-1],a,mat,idx)-_dist(a,routes[i][p+1],mat,idx))
                    d2=(_dist(routes[j][q-1],a,mat,idx)+_dist(a,routes[j][q+1],mat,idx)
                        -_dist(routes[j][q-1],b,mat,idx)-_dist(b,routes[j][q+1],mat,idx))
                    if d1+d2 < -1e-9 and (best is None or d1+d2<best[0]): best=(d1+d2,i,p,j,q)
    if best is None:return False
    _,i,p,j,q=best; routes[i][p],routes[j][q]=routes[j][q],routes[i][p]
    return True


def perturb(routes, demands, capacity, mat, idx, rng: random.Random, deadline, count=4):
    """Remove a few random customers and reinsert at their cheapest feasible position."""
    if not routes or time.perf_counter() >= deadline: return False
    depot=routes[0][0]
    candidates=[(ri, p) for ri,r in enumerate(routes) for p in range(1,len(r)-1)]
    if not candidates:return False
    removed=[]
    for ri,p in sorted(rng.sample(candidates,min(count,len(candidates))),reverse=True):
        if ri < len(routes) and p < len(routes[ri])-1:
            removed.append(routes[ri].pop(p))
    routes[:]=[r for r in routes if len(r)>2]
    for node in removed:
        if time.perf_counter()>=deadline: return False
        best=None
        for ri,r in enumerate(routes):
            load=sum(demands[n] for n in r[1:-1])
            if load+demands[node]>capacity:continue
            for p in range(1,len(r)):
                c,d=r[p-1],r[p]
                delta=_dist(c,node,mat,idx)+_dist(node,d,mat,idx)-_dist(c,d,mat,idx)
                if best is None or delta<best[0]:best=(delta,ri,p)
        if best is None: routes.append([depot,node,depot])
        else: routes[best[1]].insert(best[2],node)
    return bool(removed)
