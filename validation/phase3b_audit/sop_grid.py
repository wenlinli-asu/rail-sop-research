"""SOP part of protocol item 7: exact integer minimum of cost + mu'r + p|r|^2 on finer grids, by MILP with soft rows.
With mu = p + lam, lam >= 0, the row term is lam*(l-1) + p*l*(l-1), so each unit of load above 1 costs 2p, 4p, 6p.
p is one cost slot per row slot, so a given physical overlap costs the same number of minutes on every grid."""
import sys; sys.dont_write_bytecode = True
from rail2 import *

def sop_milp(I, lam, p, limit=300):
    highspy.Highs.resetGlobalScheduler(True); h = highspy.Highs(); h.setOptionValue("output_flag", False); h.setOptionValue("threads", 1); inf = highspy.kHighsInf; k = I.k; nv = 0
    start = {}; cum = {}
    for i in range(I.n):
        for leg in range(3):
            for t in range(I.rel[i] + leg * k, I.T - (3 - leg) * k + 1): start[i, leg, t] = nv; nv += 1
    c = np.zeros(nv); rows = {}
    for (i, leg, t), j in start.items():
        if leg == 2: c[j] += t + k - I.rel[i] - 3 * k
        cl = [(leg_section(I.dirs[i], leg), u) for u in range(t, t + 2 * k)]; a = leg_arrival(I.dirs[i], leg)
        if a is not None: cl += [(a, u) for u in range(t + k, t + 2 * k)]
        for r in cl: rows.setdefault(r, []).append(j); c[j] += lam.get(r, 0)
    for j in range(nv): h.addVar(0, 1); h.changeColCost(j, c[j]); h.changeColIntegrality(j, highspy.HighsVarType.kInteger)
    for i in range(I.n):
        for leg in range(3): q = [j for (a, b, t), j in start.items() if (a, b) == (i, leg)]; h.addRow(1, 1, len(q), q, [1.0] * len(q))
        for leg in (1, 2):
            for t in range(I.rel[i] + leg * k, I.T + 1):          # started leg by t implies started the previous leg by t - k
                d = [(j, 1.0) for (a, b, u), j in start.items() if a == i and b == leg and u <= t] + [(j, -1.0) for (a, b, u), j in start.items() if a == i and b == leg - 1 and u <= t - k]
                if d: h.addRow(-inf, 0, len(d), [j for j, _ in d], [v for _, v in d])
    for r, q in rows.items():
        e = []
        for g in range(1, I.n): h.addVar(0, 1); h.changeColCost(nv, 2.0 * p * g); e.append(nv); nv += 1
        h.addRow(-inf, 1, len(q) + len(e), q + e, [1.0] * len(q) + [-1.0] * len(e))
    h.setOptionValue("mip_rel_gap", 0.0); h.setOptionValue("time_limit", float(limit)); h.run(); f = h.getInfo(); off = sum(lam.values())
    return h.modelStatusToString(h.getModelStatus()), f.mip_dual_bound - off, f.objective_function_value - off

print("exact SOP minimum on B2, minutes; uniform mu = p = 1, then LP-optimal prices plus one with p = 1")
for k in (1, 2, 5):
    I = regular(4, k); u = 10 / k; lam = {r: v for r, v in full_lp(I)[2].items() if v > 1e-9}
    for name, l in (("uniform", {}), ("LP prices", lam)):
        t = time.perf_counter(); st, lo, up = sop_milp(I, l, 1.0)
        print(f"  grid {u:g} min, {name}: bound {lo*u:.4f}, value {up*u:.4f}, {st} [{time.perf_counter()-t:.1f}s]", flush=True)
    if k == 1:
        q = sop_exact(I, {(s, t): F(1) for s in range(5) for t in range(13)}, 1)[0]; q2 = sop_exact(I, {(s, t): 1 + F(round(lam.get((s, t), 0) * 720), 720) for s in range(5) for t in range(13)}, 1)[0]
        print(f"    cross-check by dynamic program: uniform {float(q)*10:g}, LP prices {float(q2)*10:.4f}")
