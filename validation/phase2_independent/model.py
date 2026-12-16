"""Phase 2: instance definition, written from the Phase 1 README text only. Imports nothing from Phase 1 or upstream.

Line A-X-Y-B. A movement on a section starting at s occupies it on [s, s+run+clear) (run plus post-exit clearance),
whichever the direction. A train standing at X or Y holds a waiting place on [arrival, departure); a through train holds none.
A path is the tuple of its section starts in route order. Cost = arrival - ready - free running time (delay).
"""
from dataclasses import dataclass, field
from itertools import combinations
import numpy as np

SECTIONS = ("AX", "XY", "YB")
STATIONS = ("X", "Y")


@dataclass(frozen=True)
class Inst:
    ready: tuple = (("E", 0), ("W", 10))         # names starting with E run A->B, names starting with W run B->A
    places: tuple = (("X", 1), ("Y", 1))
    T: int = 60
    run: int = 10
    clear: int = 10
    step: int = 1
    max_dep: int | None = None                   # cap on the origin delay
    max_dwell: int | None = None
    g_arr: int = 0                               # Type I: |arrival - arrival| >= g at each station (Zhou-Zhong (6))
    g_dep: int = 0                               # Type II: |departure - departure| >= g at each station, opposing trains
    tracks: int | None = None                    # total station tracks; a through train then uses one for `thru` minutes
    thru: int = 1

    def trains(self): return dict(self.ready)
    def cap(self): return dict(self.places)


def route(tr): return SECTIONS if tr[0] == "E" else SECTIONS[::-1]
def stops(tr): return STATIONS if tr[0] == "E" else STATIONS[::-1]


def paths(I, tr):
    """every path of train tr, as an (n,3) integer array, by direct triple loop over the starts."""
    r = I.trains()[tr]; R = I.run; last = I.T - R; out = []
    md = I.max_dep if I.max_dep is not None else 10**9
    mw = I.max_dwell if I.max_dwell is not None else 10**9
    for s1 in range(r, last + 1, I.step):
        if s1 - r > md: break
        for s2 in range(s1 + R, min(last, s1 + R + mw) + 1, I.step):
            for s3 in range(s2 + R, min(last, s2 + R + mw) + 1, I.step):
                out.append((s1, s2, s3))
    return np.array(out, dtype=np.int32).reshape(-1, 3)


def cost(I, tr, P): return P[:, 2] + I.run - I.trains()[tr] - 3 * I.run


def intervals(I, tr, p):
    """(resource, start, end) claims of one path. A path's claims on one resource are united, so it uses it at most once."""
    h = I.run + I.clear; c = []
    for sec, s in zip(route(tr), p): c.append((("sec", sec), s, s + h))
    for st, s, nxt in zip(stops(tr), p[:2], p[1:]):
        arr = s + I.run; dep = nxt
        if I.tracks is None:
            if dep > arr: c.append((("wait", st), arr, dep))
        else: c.append((("track", st), arr, max(dep, arr + I.thru)))
        if I.g_arr: c.append((("arr", st), arr, arr + I.g_arr))
        if I.g_dep: c.append((("dep", st), dep, dep + I.g_dep))
    return c


def capacity(I, res):
    if res[0] == "wait": return I.cap()[res[1]]
    if res[0] == "track": return I.tracks
    return 1


def incidence(I, per_train):
    """rows = (resource, minute) in use; returns row list, capacities, and one 0/1 float matrix (paths x rows) per train."""
    idx = {}; ent = {}
    for tr, P in per_train.items():
        e = []
        for j, p in enumerate(P):
            for res, a, b in intervals(I, tr, [int(v) for v in p]):
                for m in range(a, b, I.step): e.append((j, idx.setdefault((res, m), len(idx))))
        ent[tr] = e
    rows = sorted(idx, key=lambda r: (r[0], r[1])); pos = {idx[r]: k for k, r in enumerate(rows)}
    H = {}
    for tr, P in per_train.items():
        M = np.zeros((len(P), len(rows)))
        if ent[tr]:
            jj, rr = zip(*ent[tr]); M[list(jj), [pos[r] for r in rr]] = 1
        H[tr] = M
    return rows, np.array([capacity(I, r[0]) for r in rows], float), H


def slot(v): return f"{v[0][1]}@{v[1]}" if v[0][0] == "sec" else f"{v[0][0]}{v[0][1]}@{v[1]}"


# the configurations of Phase 1's table that live on this corridor
M = Inst()
def vary(**k):
    from dataclasses import replace
    return replace(M, **k)
CASES = {
    "one_train": vary(ready=(("E", 0),)),
    "simultaneous": vary(ready=(("E", 0), ("W", 0))),
    "offset5": vary(ready=(("E", 0), ("W", 5))),
    "meet10": M,
    "offset20": vary(ready=(("E", 0), ("W", 20))),
    "extra_X": vary(places=(("X", 2), ("Y", 1))),
    "extra_Y": vary(places=(("X", 1), ("Y", 2))),
    "fixed_starts": vary(max_dep=0),
    "T5_menu": vary(step=2, max_dep=12, max_dwell=8),
    "by50": vary(T=50),
    "by49": vary(T=49),
    "third_train": vary(ready=(("E", 0), ("W", 10), ("E2", 20))),
}
