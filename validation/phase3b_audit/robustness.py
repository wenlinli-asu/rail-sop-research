"""Parts 5 to 7 of the protocol. Section (A) drives the unmodified Phase 3B search with other incumbents. (B) and (C) use rail2."""
import random, sys, time
sys.dont_write_bytecode = True; sys.path[:0] = ["../../research/phase3b", "../phase2_independent"]
from rail2 import *
import itertools, networkx as nx, rail, dynamic

LIM = 60
class Harness:
    """the parts of Phase 3B's Run that Search needs, with a chosen incumbent"""
    def __init__(s, n, plan, ub):
        s.n, s.T = n, 2 * n + 4; s.plan, s.ub = plan, ub; s.active = s.lb = 0; s.t0 = time.perf_counter(); s.status = "running"; s.current = None; s.other = ub * rail.UNIT; s.hit = None
        s.data = dict(root=None, root_stages=[], nodes=0, pricing=0, probes=0, rounds=0, separation=0, odd_calls=0, cut_s=0, sop_s=0, cuts=[], rmp=[], tree=[dict(parent=None, status="queued", lb=0)])
    def timer(s, k):
        import contextlib; return contextlib.nullcontext()
    def check(s):
        if time.perf_counter() - s.t0 > LIM: raise TimeoutError
    def update(s, k): s.active = max(s.active, k); s.lb = max(s.lb, min(s.active, s.other, s.ub * rail.UNIT))
    def priced(s, b, c): pass
    def finish(s): s.status = "optimal"

def phase3b(n, method, plan, ub):
    h = Harness(n, plan, ub)
    try: rail.Search(n, h.T, method, h).solve()
    except TimeoutError: h.status = "timeout"
    except Exception as e: h.status = f"{type(e).__name__}: {e}"
    h.s = time.perf_counter() - h.t0; return h

def incumbents(n):
    I = regular(n); K = n * (n + 1) // 2; a = rail.seed(n); b = [list(p) for p in a]; b[-1][2] += 1; w = n + 2
    c = [[w + i + 1 + q for q in range(3)] if i % 2 == 0 else [i, i + 1, i + 2] for i in range(n)]; g = greedy(I); free = [[i, i + 1, i + 2] for i in range(n)]
    out = [("a convoy", a), ("b one slot late", b), ("c west first", c), ("d greedy", g and [list(p) for p in g])]
    return [(k, p, plan_cost(I, p)) if p else (k, None, None) for k, p in out] + [("e none", free, n * (2 * n + 4))]

def uniform(I, p): return {(s, t): F(p) for s in range(5) for t in range(I.T + 1)}
def shifted(I, mu, p): return {(s, t): F(p) + F(round(mu.get((s, t), 0) * 720), 720) for s in range(5) for t in range(I.T + 1)}

def clique_lp(I, budget=90):
    """LP with cliques separated exactly on the support and lifted to maximal cliques; stops when none is violated or at the budget"""
    t0 = time.perf_counter(); V = [(i, p) for i in range(I.n) for p in paths(I, i)]; C = {q: frozenset(claims(I, I.dirs[q[0]], q[1])) for q in V}; byrow = {}
    for q in V:
        for r in C[q]: byrow.setdefault(r, set()).add(q)
    tr = [frozenset(q for q in V if q[0] == i) for i in range(I.n)]
    def nb(q): s = set(tr[q[0]]); [s.update(byrow[r]) for r in C[q]]; s.discard(q); return s
    memo = {}; N = lambda q: memo.setdefault(q, nb(q)); cuts = []; seen = set(); z = None
    while True:
        r = full_lp(I, cuts)
        if r is None: return None, len(cuts), True
        z, w, _ = r; g = nx.Graph(); g.add_nodes_from(w); g.add_edges_from((a, b) for a, b in itertools.combinations(w, 2) if b in N(a)); new = 0
        for q in sorted(nx.find_cliques(g), key=lambda q: -sum(w[j] for j in q))[:60]:
            if sum(w[j] for j in q) <= 1 + 1e-6: break
            for order in itertools.islice(itertools.permutations(range(I.n)), 24):
                cand = set.intersection(*(N(j) for j in q)); sel = list(q)
                for i in order:
                    add = cand & tr[i]
                    while add: j = min(add); sel.append(j); cand &= N(j); add = cand & tr[i]
                key = frozenset(sel)
                if key not in seen: seen.add(key); cuts.append((dict.fromkeys(sel, 1), 1)); new += 1
        if not new: return z, len(cuts), True
        if time.perf_counter() - t0 > budget: return z, len(cuts), False

def ceil_(v): return None if v is None else int(np.ceil(v - 1e-6))

if __name__ == "__main__" and sys.argv[1] == "A":
    print("(A) Phase 3B search, other incumbents. nodes+probes / pricing calls / status [seconds]; UB in slots")
    for n in (4, 6, 8, 12):
        K = n * (n + 1) // 2
        for name, plan, ub in incumbents(n):
            if plan is None: print(f"n={n} {name}: no plan within the horizon"); continue
            cells = []
            for m in ("bp", "strong", "clique", "sop", "split", "combined"):
                h = phase3b(n, m, [list(p) for p in plan], ub); d = h.data; okv = h.status != "optimal" or h.ub == K
                cells.append(f"{m} {d['nodes']}+{d['probes']}/{d['pricing']}/{'opt' if h.status == 'optimal' else h.status}{'' if okv else ' WRONG'} ub {h.ub} lb {h.lb/rail.UNIT:g} [{h.s:.2f}]")
            r = compact(regular(n), limit=LIM, start=None if name[0] == "e" else plan); t = time.perf_counter()
            try: j = dynamic.joint(n, 2 * n + 4, ub + (name[0] == "e"), lambda: None, lambda *a: None) if n <= 8 else None
            except MemoryError: j = "guard"
            print(f"n={n} {name} UB {ub} (IP {K}): " + "; ".join(cells) + f"; sparse MILP {r['nodes']} nodes {r['status']} {r['z']:g} [{r['s']:.2f}]; labelled DP {j} [{time.perf_counter()-t:.2f}]", flush=True)

if __name__ == "__main__" and sys.argv[1] == "B":
    rng = random.Random(3); cases = []
    alt = lambda n: tuple((i + 1) % 2 for i in range(n))
    for n, L in ((4, [((0, 0, 0, 0), alt(4)), ((0, 0, 2, 2), alt(4)), ((0, 1, 4, 5), alt(4)), ((0, 1, 2, 3), (1, 1, 0, 0))]), (6, [((0,) * 6, alt(6)), ((0, 0, 2, 2, 4, 4), alt(6)), ((0, 1, 4, 5, 8, 9), alt(6)), ((0, 1, 2, 3, 4, 5), (1, 1, 1, 0, 0, 0))])):
        cases += [("regular", regular(n))] + [("named", Case(d, r, max(r) + n + 5)) for r, d in L]
        for _ in range(4): r = tuple(sorted(rng.randint(0, n) for _ in range(n))); cases.append(("random", Case(alt(n), r, max(r) + n + 5)))
    print("(B) irregular releases. Bounds in slots, raw; 'eff' = rounded up. B&P without initial incumbent unless greedy exists.")
    queue = list(cases)
    while queue:
        kind, I = queue.pop(0)
        if full_lp(I) is None:
            assert hard_dp(I)["z"] is None and compact(I, limit=LIM)["status"] == "Infeasible"; print(f"{kind:8s} n={I.n} rel {I.rel} T={I.T}: infeasible under the declared horizon (LP, MILP and DP agree); repeated with T+4, a deviation from the protocol", flush=True)
            queue.insert(0, (kind + "+4", Case(I.dirs, I.rel, I.T + 4))); continue
        lp, w, mu = full_lp(I); m = compact(I, limit=LIM); ip = round(m["z"]); hd = hard_dp(I)["z"]; assert hd == ip, (I, hd, ip)
        g = greedy(I); gu = plan_cost(I, g) if g else None
        cq, nc, done = clique_lp(I, 60 if I.n > 4 else 120)
        q1, d1 = sop_exact(I, uniform(I, 1), 1, ip); q2, d2 = sop_exact(I, shifted(I, mu, 1), 1, ip); cells = []
        for mode, rb in (("plain", None), ("strong", None), ("plain", max([x for x in (q1, q2) if x is not None], default=None))):
            b = BP(I, mode, ub=gu, plan=g, root_bound=rb, limit=LIM).solve(); assert b.status != "optimal" or b.ub == ip, (I, b.ub, ip)
            cells.append(f"{mode}{'+SOP' if rb is not None else ''} {b.domains} LPs {b.calls} calls {b.status} [{b.s:.2f}]")
        f = lambda v: "n/a" if v is None else f"{float(v):.3f}"
        print(f"{kind:8s} n={I.n} dirs {''.join('WE'[d] for d in I.dirs)} rel {I.rel} T={I.T}: LP {lp:.3f} eff {ceil_(lp)} | clique {f(cq)}{'' if done else ' (budget)'} eff {ceil_(cq)} | SOP uniform {f(q1)} [{d1['s']:.2f}s] SOP LP-prices {f(q2)} [{d2['s']:.2f}s] | IP {ip} greedy {gu} | MILP {m['nodes']} nodes [{m['s']:.2f}] | " + "; ".join(cells), flush=True)

if __name__ == "__main__" and sys.argv[1] == "C":
    print("(C) B2 on finer grids, values in minutes. B&P starts from the convoy (optimal) or from the west-first plan")
    for k in (1, 2, 5):
        I = regular(4, k); u = 10 / k; t = time.perf_counter(); lp = compact(I, relax=True)["z"] * u; m = compact(I, limit=LIM); row = [f"paths {sum(len(paths(I, i)) for i in range(4))}, LP {lp:.3f}, MILP {m['z']*u:g} {m['status']} {m['nodes']} nodes [{m['s']:.1f}s]"]
        if k <= 2: cq, nc, done = clique_lp(I, 400); row.append(f"clique LP {cq*u:.4f}{'' if done else ' (budget reached: value still rising)'} with {nc} cuts, rounded up to {ceil_(cq)*u:g}")
        for nm, pl in (("convoy", rail.seed(4)), ("west first", incumbents(4)[2][1])):
            pl = [[q * k for q in p] for p in pl]; ub = plan_cost(I, pl)
            for mode, rule in (("plain", "eq"), ("strong", "eq"), ("plain", "le"), ("strong", "le")):
                b = BP(I, mode, ub=ub, plan=pl, rule=rule, limit=LIM).solve(); row.append(f"{nm} {mode}/{rule}: {b.domains} LPs {b.calls} calls {b.status} lb {b.lb/U*u:g} ub {b.ub*u:g} [{b.s:.1f}s]")
        print(f"grid {u:g} min: " + "\n    ".join(row), flush=True)
