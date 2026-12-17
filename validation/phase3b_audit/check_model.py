"""Parts 2 and 4: one mathematical problem across methods, the family theorem, clique and wheel bounds, the SOP price envelope."""
import itertools, json, random, sys, time
from fractions import Fraction as F
import networkx as nx, numpy as np
sys.dont_write_bytecode = True; sys.path[:0] = ["../../research/phase3b", "../phase2_independent"]
from rail2 import *
import dynamic, rail, milp, model                                      # audited code: dynamic, rail; Phase 2 builder: milp, model

print("1. same problem")
class Dummy: pass
for n in (2, 4, 6):
    I = regular(n); r = Dummy(); r.plan = rail.seed(n); r.data = {}; S = rail.Search(n, I.T, "bp", r); L = I.T + 1
    mine = [(i, p) for i in range(n) for p in paths(I, i)]; same = len(mine) == len(S.cost)
    for j, (i, p) in enumerate(mine):
        same &= tuple(S.start[j]) == p and S.train[j] == i and S.cost[j] == cost(I, i, p) and sorted(S.resource[j]) == sorted(a * L + t for a, t in claims(I, I.dirs[i], p))
    print(f"  n={n}: {len(mine)} Phase 3B paths, costs and rows identical to the independent generator: {same}")
I2, I4 = regular(2), regular(4)
c2 = sum(set(claims(I2, 1, p)).isdisjoint(claims(I2, 0, q)) for p in paths(I2, 0) for q in paths(I2, 1))
print(f"  feasible plans by path rows / by labelled DP transitions: n=2 {c2} / {hard_dp(I2, count=True)['count']};  n=4 390898 (enum4) / {hard_dp(I4, count=True)['count']}")
rng = random.Random(7); names = ["E1", "W1", "E2", "W2"]
inst = model.Inst(ready=tuple(zip(names, range(4))), T=12, run=1, clear=1, g_arr=1, places=(("X", 4), ("Y", 4))); P = [paths(I4, i) for i in range(4)]; C = [[frozenset(claims(I4, I4.dirs[i], p)) for p in P[i]] for i in range(4)]
def feas(sel): return all(C[i][sel[i]].isdisjoint(C[j][sel[j]]) for i in range(4) for j in range(i))
pos, neg = [], []
while len(pos) < 150 or len(neg) < 150:
    s = [rng.randrange(len(P[i])) for i in range(4)]; (pos if feas(s) else neg).append(s)
near = []                                                               # infeasible by exactly one shared row
while len(near) < 150:
    s = [rng.randrange(len(P[i])) for i in range(4)]
    if sum(len(C[i][s[i]] & C[j][s[j]]) for i in range(4) for j in range(i)) == 1: near.append(s)
bad = 0; h, v = milp.build(inst)
for want, S_ in ((True, pos[:150]), (False, neg[:150]), (False, near)):
    for s in S_:
        for (i, k, t), j in v.items(): x = float(P[names.index(i)][s[names.index(i)]][k] == t); h.changeColBounds(j, x, x)
        h.run(); bad += (h.getModelStatus() == highspy.HighsModelStatus.kOptimal) != want
print(f"  compact MILP against path rows on 450 fixed plans (150 feasible, 150 infeasible, 150 broken in one row only): disagreements {bad}")

print("2. family theorem, even n")
for n in (2, 4, 6, 8, 12, 16):
    I = regular(n); K = n * (n + 1) // 2; lp = compact(I, relax=True)["z"]; z = compact(I, limit=120, start=rail.seed(n)) if n <= 8 else None; h_ = hard_dp(I)["z"] if n <= 6 else None
    b = BP(I, "plain", limit=120).solve()
    print(f"  n={n:2d}: LP {lp:g} (formula {n*n/2:g}); IP formula {K}; compact MILP {z and round(z['z'],6)}, labelled DP {h_}, own B&P without incumbent {b.ub} ({b.status}); initial convoy cost {plan_cost(I, rail.seed(n))}", flush=True)
ok = True
for n in range(2, 42, 2):                                               # both child certificates and the LP dual on every path, integers only
    T = 2 * n + 4; K = n * (n + 1) // 2; lo = [0, 0]; lpd = 0
    for i in range(n):
        a, b, c = np.array(list(itertools.combinations(range(i, T), 3))).T; d = c - i - 2; y = c if i % 2 == 0 else a
        u = lambda t: np.maximum(0, n - (t + 1) // 2) * ((t + 1) // 2 >= 1); lpd += int((d + u(b) + u(y)).min())
        w = lambda t: np.maximum(0, 2 * n - 2 * (t // 2)) * (t >= 2) + (t < 2) * 10**6 * 0
        for q, (t, keep) in enumerate(((b, (i != 0) | (b != 1)), (y, ((i != 0) | (b == 1)) & ~((i == 1) & (a == 1))))):
            assert t[keep].min() >= 2; lo[q] += int((d + w(t))[keep].min())
    ok &= lpd - n * (n - 1) == n * n // 2 and min(lo) - n * (n - 1) == K and plan_cost(regular(n), rail.seed(n)) == K
print("  LP bound n^2/2, integer bound n(n+1)/2 through the first-entry split, and convoy cost re-checked path by path for n = 2, 4, ..., 40:", ok)

print("3. strengthened B2 bound")
rel3a, east = (0, 2, 1, 3), (1, 1, 0, 0); V = [(i, p) for i in range(4) for p in itertools.combinations(range(rel3a[i], 12), 3)]; CL = [frozenset(claims(I4, east[i], p)) for i, p in V]
clash = lambda a, b: a != b and (V[a][0] == V[b][0] or not CL[a].isdisjoint(CL[b])); D = json.load(open("../../research/phase3b/certificates/strength.json"))
for mode in ("clique", "wheels"):
    R = D[mode]; w = {j: F(x) for j, x in R["support"]}; pi = list(map(F, R["pi"])); row = {("AX", "XY", "YB", "X", "Y")[q]: q for q in range(5)}
    assert all(sum(x for j, x in w.items() if V[j][0] == i) == 1 for i in range(4)); use = {}
    for j, x in w.items():
        for r in CL[j]: use[r] = use.get(r, 0) + x
    assert max(use.values()) <= 1
    g = nx.Graph(); g.add_nodes_from(w); g.add_edges_from((a, b) for a, b in itertools.combinations(w, 2) if clash(a, b)); mc = max(sum(w[j] for j in q) for q in nx.find_cliques(g)); worst = F(-9); nh = 0
    for rim in nx.chordless_cycles(g):
        if len(rim) >= 5 and len(rim) % 2:
            k = len(rim) // 2; m = sum(w[j] for j in rim); nh += 1; hub = max([w[h] for h in w if h not in rim and all(clash(h, j) for j in rim)], default=F(0)); worst = max(worst, m + k * hub - k)
    phys = {(row[s], t): F(x) for s, t, x in R["physical"]}; price = [F(0)] * len(V); rhs = sum(phys.values())
    for b, q, hub, x in R["cuts"]:
        assert b == 1 and hub is None and all(clash(a, c) for a, c in itertools.combinations(q, 2)); rhs += F(x)
        for j in q: price[j] += F(x)
    assert min(list(phys.values()) + [F(x[3]) for x in R["cuts"]]) >= 0
    slack = min(V[j][1][2] - rel3a[V[j][0]] - 2 + sum(phys.get(r, 0) for r in CL[j]) + price[j] - pi[V[j][0]] for j in range(len(V)))
    pv = sum(x * (V[j][1][2] - rel3a[V[j][0]] - 2) for j, x in w.items())
    print(f"  {mode}: primal {pv}, dual {sum(pi)-rhs}, smallest reduced cost {slack}, heaviest support clique {mc}, odd cycles {nh}, largest odd-cycle or wheel violation {worst if nh else 'n/a'}")

print("4. ceiling on optimised SOP prices, B2")
A, B, Cc = (0, 220, 470, 579), (34, 320, 340, 505), (40, 330, 340, 505)
def load(s):
    u = {}
    for j in s:
        for r in CL[j]: u[r] = u.get(r, 0) + 1
    return u
for nme, s in (("A", A), ("B", B), ("C", Cc)): print(f"  {nme}: cost {sum(V[j][1][2]-rel3a[V[j][0]]-2 for j in s)}, sum l(l-1) = {sum(l*(l-1) for l in load(s).values())}")
for x, y_ in ((A, B), (A, Cc)): a, b = load(x), load(y_); print("  largest average row load of the pair:", max(F(a.get(r, 0) + b.get(r, 0), 2) for r in {*a, *b}))
