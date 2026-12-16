"""Full joint-state dynamic programme over the minutes. Independent of any path list.
State at minute t, after arrivals: per train (k, left): k sections started, `left` minutes to run on the current one
(0 = standing at node k), plus per section the minutes until it is free again. Each stage stores min delay and the number of
distinct schedules, so the count can be compared with the enumeration."""
from itertools import product
from model import *


def solve(I, trace=False):
    tr = list(I.trains()); r = I.trains(); R = I.run; B = I.run + I.clear; n = len(tr); assert I.step == 1
    sec = {s: k for k, s in enumerate(SECTIONS)}; cap = I.cap()
    start = (tuple((0, 0) for _ in tr), (0, 0, 0))
    V = {start: (0, 1)}; back = []; maxstates = 1; total = 0
    for t in range(I.T + 1):
        new = {}; bk = {}
        for (pos, free), (v, cnt) in V.items():
            choice = []
            for i, (k, left) in enumerate(pos):
                o = [0]
                if left == 0 and k < 3 and t >= r[tr[i]] and t + R <= I.T and free[sec[route(tr[i])[k]]] == 0: o.append(1)
                choice.append(o)
            for go in product(*choice):
                f = list(free); p = list(pos); ok = True; add = 0; stand = {"X": 0, "Y": 0}
                for i in range(n):
                    k, left = p[i]
                    if go[i]:
                        s = sec[route(tr[i])[k]]
                        if f[s]: ok = False; break
                        f[s] = B; p[i] = (k + 1, R)
                    elif left == 0 and k < 3:
                        if t >= r[tr[i]]: add += 1
                        if k: stand[stops(tr[i])[k - 1]] += 1
                if not ok or any(stand[q] > cap[q] for q in stand): continue
                p = tuple((k, max(0, l - 1)) for k, l in p); f = tuple(max(0, x - 1) for x in f)
                if any(k < 3 and (3 - k) * R + l > I.T - (t + 1) for k, l in p): continue     # cannot finish
                key = (p, f); w = v + add
                if key not in new or w < new[key][0]:
                    bk[key] = ((pos, free), go)
                    new[key] = (w, cnt + (new[key][1] if key in new else 0))
                else: new[key] = (new[key][0], new[key][1] + cnt)
        V = new; back.append(bk); maxstates = max(maxstates, len(V)); total += len(V)
        if not V: return dict(z=None, n_feasible=0, states=total, peak=maxstates)
    end = [(v, c, s) for s, (v, c) in V.items() if all(p == (3, 0) for p in s[0])]
    if not end: return dict(z=None, n_feasible=0, states=total, peak=maxstates)
    z = min(e[0] for e in end); out = dict(z=z, n_feasible=sum(e[1] for e in end), states=total, peak=maxstates)
    s = min(end)[2]; sched = {q: [] for q in tr}
    for t in range(I.T, -1, -1):
        s, go = back[t][s]
        for i in range(n):
            if go[i]: sched[tr[i]].insert(0, t)
    out["schedule"] = sched
    return out


if __name__ == "__main__":
    import time
    for k, I in CASES.items():
        if I.max_dep is not None or I.max_dwell is not None: continue          # menu cases: enumeration and path LP only
        t0 = time.time(); r = solve(I); print(f"{k:13s} {r}  {time.time()-t0:.1f}s", flush=True)
