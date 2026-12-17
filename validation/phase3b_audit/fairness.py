"""Part 3: what the Phase 3B timings contain. Medians of 21 in-process repetitions unless stated."""
import statistics as st, sys, time
import numpy as np
sys.dont_write_bytecode = True; sys.path[:0] = ["../../research/phase3b", "../phase2_independent"]
from rail2 import *
import dynamic, rail, milp, model

def med(f, r=21):
    v = []
    for _ in range(r): t = time.perf_counter(); f(); v.append((time.perf_counter() - t) * 1e3)
    return st.median(v)
class Dummy: pass
def search(n, m="bp"): r = Dummy(); r.plan = rail.seed(n); r.data = {}; return rail.Search(n, 2 * n + 4, m, r)
print("pricing: full scan of the stored pool (Phase 3B) against a path DP, same random integer prices, 50 vectors"); rng = np.random.default_rng(4)
for n in (2, 4, 6, 8, 12, 16):
    S = search(n); I = regular(n); b = BP(I); A = b.allowed(()); L = I.T + 1; eq = True; ts = td = 0
    for _ in range(50):
        mu = rng.integers(0, 3 * U, S.R) * (rng.random(S.R) < .3); m2 = np.zeros((5, b.L), np.int64); m2[:, :L] = mu.reshape(5, L); m2 = m2.ravel()
        t = time.perf_counter(); v = S.price(mu); x = [int(v[s].min()) for s in S.slices]; ts += time.perf_counter() - t
        t = time.perf_counter(); y = [a for a, _ in b.price(m2, A)]; td += time.perf_counter() - t; eq &= x == y
    print(f"  n={n:2d}: paths {len(S.cost):6d}; building the pool {med(lambda: search(n)):8.3f} ms (with clique adjacency {med(lambda: search(n, 'clique'), 5):8.3f}); one round of n scans {ts*20:.3f} ms, by DP {td*20:.3f} ms; identical minima {eq}", flush=True)
print("bound evaluation alone (no column generation needed)")
for n in (2, 4, 6, 8, 12, 16):
    K = n * (n + 1) // 2; T = 2 * n + 4; pr = {(s, t): F(1) for s in ("AX", "XY", "YB", "X", "Y") for t in range(T + 1)}
    q = dynamic.exact_aug(n, T, pr, F(1), K)[0] if n <= 12 else None
    print(f"  n={n:2d}: relaxed DP p=n-1 {med(lambda: dynamic.aggregate(n, T, n-1)):7.3f} ms -> {dynamic.aggregate(n, T, n-1)[0]};  exact DP p=1 " + (f"{med(lambda: dynamic.exact_aug(n, T, pr, F(1), K), 5 if n > 6 else 21):9.2f} ms -> {float(q):g}" if q is not None else "not run") + f";  LP {n*n/2:g}, IP {K}", flush=True)
print("compact MILP: Phase 2 rows as used in Phase 3B against a sparse 'started by' model; same warm start, one thread, 60 s limit, MIP tolerance 1e-8 as in Phase 3B")
for n in (4, 6, 8, 12, 16):
    names = [("E" if i % 2 == 0 else "W") + str(i // 2 + 1) for i in range(n)]; inst = model.Inst(ready=tuple(zip(names, range(n))), T=2 * n + 4, run=1, clear=1, g_arr=1, places=(("X", n), ("Y", n)))
    b = med(lambda: milp.build(inst), 3); h, v = milp.build(inst); nz = h.getNumNz(); size = (h.getNumRow(), h.getNumCol())
    h.setOptionValue("threads", 1); h.setOptionValue("time_limit", 60.0); h.setOptionValue("mip_rel_gap", 0.0); h.setOptionValue("mip_abs_gap", 0.0); h.setOptionValue("mip_feasibility_tolerance", 1e-8); x = np.zeros(len(v)); pl = dict(zip(names, rail.seed(n)))
    for (i, k, t), j in v.items(): x[j] = pl[i][k] == t
    h.setSolution(len(v), np.arange(len(v), dtype=np.int32), x); t = time.perf_counter(); h.run(); s = time.perf_counter() - t; f = h.getInfo()
    r = compact(regular(n), start=rail.seed(n), limit=60, tol=1e-8)
    print(f"  n={n:2d}: Phase 3B model {size} nnz {nz}, build {b:.0f} ms (done twice per run), MIP {s*1e3:.0f} ms, bound {f.mip_dual_bound:g}, nodes {f.mip_node_count}, {h.modelStatusToString(h.getModelStatus())} | sparse model {r['size']}, total {r['s']*1e3:.0f} ms, bound {r['bound']:g}, nodes {r['nodes']}, {r['status']}", flush=True)
print("cut passes: first pass after which rounding up already proves the optimum (from the archived traces)")
import json
for n in (2, 4, 6, 8, 12, 16):
    for m in ("clique", "wheel"):
        d = json.load(open(f"../../research/phase3b/traces/{n:02}_{m}.json")); K = d["ub"]; s = [b for a, b in d["root_stages"]]; k = next((j for j, b in enumerate(s) if b > K - 1), None)
        print(f"  n={n:2d} {m:6s} root stages {[round(b, 3) for b in s]}: " + ("not at the root" if k is None else f"pass {k} of {len(s)-1}"))
