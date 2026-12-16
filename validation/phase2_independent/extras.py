"""Remaining checks: (a) west release d with a horizon that does not bind, (b) time-step dependence of the exact penalty threshold,
(c) the T5 reference rebuilt from its documented data, (d) one station track at a longer horizon."""
from fractions import Fraction as F
from itertools import product
import numpy as np
from model import *
import milp, enumerate_all, master_lp

print("(a) d sweep at T=60 and T=90: LP / IP, Phase 1 model")
for d in range(0, 31, 1):
    r = [(milp.solve(I, relax=True)["z"], milp.solve(I)["z"]) for I in (vary(ready=(("E", 0), ("W", d)), T=T) for T in (60, 90))]
    f = lambda v: "infeas" if v is None else f"{v:g}"
    print(f"  d={d:2d}  T=60: {f(r[0][0])} / {f(r[0][1])}   T=90: {f(r[1][0])} / {f(r[1][1])}", flush=True)

print("(b) same instance on a coarser grid of D minutes, prices 10 on the slots that contain minute 29 (one row per slot)")
for D in (1, 2, 5, 10):
    I = vary(step=D); P = {t: paths(I, t) for t in ("E", "W")}; rows, u, H = incidence(I, P); C = cost(I, "E", P["E"])[:, None] + cost(I, "W", P["W"])[None, :]
    V = np.rint(H["E"] @ H["W"].T).astype(int); k = [rows.index((("sec", s), 30 - D)) for s in ("XY", "YB")]
    n = [np.rint(H["E"][:, a][:, None] + H["W"][:, a][None, :]).astype(int) for a in k]
    base = C + 10 * sum((x == 2).astype(int) for x in n); un = sum((x == 0).astype(int) for x in n); L = set()
    for t in (0, 1, 2):
        ok = un >= t; L |= set(map(tuple, np.unique(np.stack([base[ok] - 10 * t, V[ok] + t], 1), axis=0).tolist()))
    L0 = min(a for a, b in L); thr = max(F(30 - a, b) for a, b in L if a < 30)
    print(f"  D={D:2d}: L(mu)={L0}  IP={enumerate_all.solve(I)['z']}  exact threshold rho={thr}  q(0.5)={min(F(a)+F(b,2) for a,b in L)}")

print("(c) T5 rebuilt: A-X-B, run 5, protection 1, ready u1=0 u2=3 d1=1 d2=6, delay 0..12 by 2, dwell 0..8 by 2, two places at X")
tr = [("u1", 0), ("u2", 3), ("d1", 1), ("d2", 6)]; menu = []
for nme, r in tr:
    L = []
    for dl, dw in product(range(0, 13, 2), range(0, 9, 2)):
        s1 = r + dl; s2 = s1 + 5 + dw; a, b = ("AX", "XB") if nme[0] == "u" else ("XB", "AX")
        L.append((dl + dw, frozenset([(a, m) for m in range(s1, s1 + 6)] + [(b, m) for m in range(s2, s2 + 6)]), frozenset(("X", m) for m in range(s1 + 5, s2)), (s1, s2)))
    menu.append(L)
best = None; nf = 0; cnt = 0
for a in menu[0]:
    for b in menu[1]:
        if a[1] & b[1]: continue
        for c in menu[2]:
            if (a[1] | b[1]) & c[1] or a[2] & b[2] & c[2]: continue
            for d in menu[3]:
                if (a[1] | b[1] | c[1]) & d[1] or (a[2] & b[2] & d[2]) or (a[2] & c[2] & d[2]) or (b[2] & c[2] & d[2]): continue
                nf += 1; v = a[0] + b[0] + c[0] + d[0]
                if best is None or v < best: best, cnt = v, 0
                cnt += v == best
from scipy.optimize import linprog
cols = [(i, p) for i, L in enumerate(menu) for p in L]; R = sorted({r for _, p in cols for r in p[1] | p[2]})
A = np.array([[float(r in p[1] or r in p[2]) for _, p in cols] for r in R]); ub = [2.0 if r[0] == "X" else 1.0 for r in R]
lp = linprog([p[0] for _, p in cols], A_ub=A, b_ub=ub, A_eq=[[float(i == k) for i, _ in cols] for k in range(4)], b_eq=np.ones(4), method="highs")
print(f"  paths {len(cols)} rows {len(R)} LP {lp.fun:g} IP {best} feasible {nf} optimal {cnt}")
mu = dict(zip([("XB", m) for m in (6, 9, 10, 12, 16, 18)], (6, 2, 6, 4, 4, 2)))
print("  documented prices give L =", sum(min(p[0] + sum(mu.get(r, 0) for r in p[1]) for p in L) for L in menu) - sum(mu.values()))

print("(d) one track at each station (no meet possible at X or Y)")
for T in (60, 65, 70): r = enumerate_all.solve(vary(T=T, tracks=1)); print(f"  T={T}: IP {r['z']} optima {r['n_optimal']}", r["opt"][:1])
r = enumerate_all.solve(vary(T=70)); print("  one waiting place, T=70: IP", r["z"], "optima", r["n_optimal"], "; E first with no meet at X or Y is among them:", ([0, 10, 20], [40, 50, 60]) in r["opt"])
