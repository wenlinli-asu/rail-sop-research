"""Replays the archived search records with paths, rows and costs from rail2 only: dual bounds, cut validity, tree completeness, pruning. Then the grid projection."""
import csv, glob, itertools, json
from rail2 import *
def relaxed(n, p):
    """own version of the one-section relaxation: min cost of n starts in slots f..T-1 with p*l(l-1) on every protected slot"""
    def S(f):
        D = {(0, 0): 0}
        for t in range(f, 2 * n + 4):
            N = {}
            for (k, v), z in D.items():
                for x in range(n - k + 1): q = z + t * x + p * (v + x) * (v + x - 1); N[k + x, x] = min(N.get((k + x, x), INF), q)
            D = N
        return min(z + p * v * (v - 1) for (k, v), z in D.items() if k == n)
    return min(S(2), S(1) + 2 * p) - n * (n + 1) // 2


R = {(int(r["n"]), r["method"]): r for r in csv.DictReader(open("../../research/phase3b/results.csv"))}; tot = dict(files=0, duals=0, cuts=0, leaves=0, root_enh=0); cache = {}
for f in sorted(glob.glob("../../research/phase3b/traces/*.json")):
    d = json.load(open(f)); n = d["n"]; I = regular(n); L = I.T + 1; tot["files"] += 1; ub = plan_cost(I, d["plan"]); assert ub == d["ub"] == n * (n + 1) // 2
    if d["method"] in ("milp", "joint"): continue
    if n not in cache:
        V = [(i, p) for i in range(n) for p in paths(I, i)]; st_ = np.array([p for _, p in V]); tr = np.array([i for i, _ in V]); c = np.array([cost(I, i, p) for i, p in V], np.int64) * U
        cache[n] = V, st_, tr, c, np.array([[a * L + t for a, t in claims(I, I.dirs[i], p)] for i, p in V])
    V, st_, tr, c, cl = cache[n]; nr = 5 * L; rows = []
    for kind, ids, hub in d["cuts"]:
        tot["cuts"] += 1; S = [set(cl[j]) for j in ids]; clash = lambda a, b: V[a][0] == V[b][0] or not set(cl[a]).isdisjoint(cl[b]); m = len(ids)
        if kind == "clique": assert all(clash(a, b) for a, b in itertools.combinations(ids, 2)) and hub is None; rows.append((ids, None, 1, 0))
        else:
            assert m % 2 and m >= 5 and all(clash(ids[q - 1], ids[q]) for q in range(m)); k = m // 2     # odd cycle: at most k of its vertices
            if hub is not None: assert all(clash(hub, j) for j in ids)
            rows.append((ids, hub, k, k))
    best = {}
    for q in d["dual"]:
        tot["duals"] += 1; mu = np.zeros(nr, np.int64); w = c.copy(); rhs = 0
        for r, v in q["prices"]:
            assert v >= 0
            if r < nr: mu[r] = v; rhs += v
            else:
                ids, hub, b, hc = rows[r - nr]; w[ids] += v; rhs += b * v
                if hub is not None: w[hub] += hc * v
        w += mu[cl].sum(1); ok = np.ones(len(V), bool); lb = -rhs
        for i, leg, t, yes in q["domain"]: ok &= (tr != i) | ((st_[:, leg] == t) == bool(yes))
        for i in range(n): lb += int(w[ok & (tr == i)].min())
        assert lb >= q["lb"], (f, lb, q["lb"]); best[tuple(map(tuple, q["domain"]))] = max(lb, best.get(tuple(map(tuple, q["domain"])), 0))
    T_ = d["tree"]; dom = [()]
    for v in T_[1:]: dom.append(dom[v["parent"]] + ((*T_[v["parent"]]["split"], v["side"]),))
    for j, v in enumerate(T_):
        kids = [(w["side"]) for w in T_ if w.get("parent") == j]
        if v["status"] == "branched": assert sorted(kids) == [0, 1]
        else:
            assert not kids; tot["leaves"] += 1; assert v["lb"] > (ub - 1) * U
            own = max(best.get(dom[j][:q], 0) for q in range(len(dom[j]) + 1))
            if own < v["lb"]: tot["root_enh"] += 1; assert j == 0 and v["lb"] <= U * {"sop": lambda: relaxed(n, n - 1), "combined": lambda: relaxed(n, n - 1), "weak_sop": lambda: relaxed(n, 1), "split": lambda: n * (n + 1) // 2, "exact_sop": lambda: sop_exact(I, {(s, t): F(1) for s in range(5) for t in range(L)}, 1)[0]}[d["method"]](), f
print("traces", tot["files"], "| dual bounds recomputed over full branch domains", tot["duals"], "| cuts proved valid", tot["cuts"], "| pruned leaves", tot["leaves"], "| of which closed by the root SOP or split bound rather than an LP dual", tot["root_enh"], "| failures 0")

I1 = regular(4); bad = cnt = 0
for k in (2, 5):                                                          # rounding map s -> ceil((s-j)/k), all phases, all fine paths
    I = regular(4, k)
    for i in range(4):
        allowed = set(paths(I1, i))
        for p in paths(I, i):
            q = [tuple(-((j - s) // k) for s in p) for j in range(k)]; cnt += 1; fine = set(claims(I, I.dirs[i], p))
            bad += any(x not in allowed for x in q) or sum(cost(I1, i, x) for x in q) != cost(I, i, p) or any(set(claims(I1, I1.dirs[i], x)) != {(a, (t - j) // k) for a, t in fine if (t - j) % k == 0} for j, x in enumerate(q))
print("grid projection: fine paths", cnt, "with a wrong rounded path, average cost or sampled occupancy:", bad)
