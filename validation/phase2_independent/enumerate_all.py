"""Exhaustive enumeration. Every joint selection is tested directly from the operating rules (pairwise interval overlaps),
not from the minute rows, so it is also a check on the row model. Returns the optimum, the feasible count and all optima."""
import numpy as np
from model import *


def ov(a1, b1, a2, b2): return np.maximum(0, np.minimum(b1, b2) - np.maximum(a1, a2))


def conflict(I, t1, P, t2, Q):
    """boolean matrix: path p of t1 and path q of t2 cannot both run (only capacity-1 resources; valid for a pair)."""
    h = I.run + I.clear; R = I.run
    p = {s: P[:, k][:, None] for k, s in enumerate(route(t1))}; q = {s: Q[:, k][None, :] for k, s in enumerate(route(t2))}
    bad = np.zeros((len(P), len(Q)), bool)
    for s in SECTIONS: bad |= np.abs(p[s] - q[s]) < h
    def at(tr, d, st):
        k = stops(tr).index(st); r = route(tr); return d[r[k]] + R, d[r[k + 1]]
    for st in STATIONS:
        a1, d1 = at(t1, p, st); a2, d2 = at(t2, q, st)
        if I.tracks is None:
            if I.cap()[st] == 1: bad |= (ov(a1, d1, a2, d2) > 0)
        elif I.tracks == 1: bad |= ov(a1, np.maximum(d1, a1 + I.thru), a2, np.maximum(d2, a2 + I.thru)) > 0
        if I.g_arr: bad |= np.abs(a1 - a2) < I.g_arr
        if I.g_dep: bad |= np.abs(d1 - d2) < I.g_dep
    return bad


def solve(I):
    tr = list(I.trains()); P = {t: paths(I, t) for t in tr}; c = {t: cost(I, t, P[t]) for t in tr}
    if any(len(P[t]) == 0 for t in tr): return dict(z=None, n_feasible=0, n_optimal=0, opt=[], sizes={t: len(P[t]) for t in tr})
    sizes = {t: len(P[t]) for t in tr}
    if len(tr) == 1:
        z = int(c[tr[0]].min()); k = np.where(c[tr[0]] == z)[0]
        return dict(z=z, n_feasible=len(P[tr[0]]), n_optimal=len(k), opt=[(P[tr[0]][j].tolist(),) for j in k], sizes=sizes)
    ok = ~conflict(I, tr[0], P[tr[0]], tr[1], P[tr[1]])
    tot = c[tr[0]][:, None] + c[tr[1]][None, :]
    if len(tr) == 2:
        n = int(ok.sum())
        if n == 0: return dict(z=None, n_feasible=0, n_optimal=0, opt=[], sizes=sizes)
        z = int(tot[ok].min()); i, j = np.where(ok & (tot == z))
        return dict(z=z, n_feasible=n, n_optimal=len(i), opt=[(P[tr[0]][a].tolist(), P[tr[1]][b].tolist()) for a, b in zip(i, j)], sizes=sizes)
    # three trains: pairwise conflicts are exact here because every capacity equals 1
    assert len(tr) == 3 and all(v == 1 for v in I.cap().values())
    i, j = np.where(ok); o13 = ~conflict(I, tr[0], P[tr[0]], tr[2], P[tr[2]]); o23 = ~conflict(I, tr[1], P[tr[1]], tr[2], P[tr[2]])
    n = 0; best = None
    for a, b in zip(i, j):
        k = o13[a] & o23[b]
        if k.any():
            n += int(k.sum()); v = int(tot[a, b] + c[tr[2]][k].min()); best = v if best is None else min(best, v)
    return dict(z=best, n_feasible=n, n_optimal=None, opt=[], sizes=sizes, pairs_ok=len(i))


if __name__ == "__main__":
    for k, I in CASES.items():
        r = solve(I); print(f"{k:13s} z_IP={r['z']}  feasible={r['n_feasible']}  optimal={r['n_optimal']}  paths={r['sizes']}")
    r = solve(M); print("meet10 optima:"); [print("  E", a, "W", b) for a, b in r["opt"]]
