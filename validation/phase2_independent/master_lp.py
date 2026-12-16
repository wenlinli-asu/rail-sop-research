"""Full-column master LP over every path, and an exact rational check of primal and dual certificates (no solver trust)."""
import json, sys
from fractions import Fraction as F
import highspy, numpy as np, scipy.sparse as sp
from model import *


def lp(I, extra=None, quiet=True, solver="simplex"):
    """min cost over train convexity rows, H x <= u, and extra cuts (list of ({train: 0/1 vector}, rhs)). Returns z, x, mu, pi."""
    P = {t: paths(I, t) for t in I.trains()}; rows, u, H = incidence(I, P); tr = list(P)
    c = np.concatenate([cost(I, t, P[t]) for t in tr]).astype(float); n = len(c)
    if extra:
        E = np.array([np.concatenate([e[0][t] for t in tr]) for e in extra], float); ur = np.array([e[1] for e in extra], float)
    else: E = np.zeros((0, n)); ur = np.zeros(0)
    A = sp.csr_matrix(np.vstack([np.concatenate([np.full(len(P[t]), float(t == q)) for t in tr]) for q in tr] + [np.hstack([H[t].T for t in tr]), E]))
    h = highspy.Highs(); h.setOptionValue("output_flag", not quiet); h.setOptionValue("solver", solver); inf = highspy.kHighsInf
    m = highspy.HighsLp(); m.num_col_ = n; m.num_row_ = A.shape[0]; m.col_cost_ = c; m.col_lower_ = np.zeros(n); m.col_upper_ = np.full(n, inf)
    m.row_lower_ = np.concatenate([np.ones(len(tr)), np.full(len(u) + len(ur), -inf)]); m.row_upper_ = np.concatenate([np.ones(len(tr)), u, ur])
    m.a_matrix_.format_ = highspy.MatrixFormat.kRowwise; m.a_matrix_.start_ = A.indptr; m.a_matrix_.index_ = A.indices; m.a_matrix_.value_ = A.data
    h.passModel(m); h.run(); st = h.modelStatusToString(h.getModelStatus())
    if st != "Optimal": return dict(status=st, z=None, P=P, rows=rows, u=u, H=H, tr=tr)
    s = h.getSolution(); d = np.array(s.row_dual); x = np.array(s.col_value); k = len(tr)
    X = {}; o = 0
    for t in tr: X[t] = x[o:o + len(P[t])]; o += len(P[t])
    return dict(status=st, z=h.getInfo().objective_function_value, x=X, pi=d[:k], mu=-d[k:k + len(u)], nu=-d[k + len(u):], P=P, rows=rows, u=u, H=H, tr=tr)


def dual_value(I, mu):
    """exact L(mu), mu = {(resource, minute): Fraction >= 0}: sum of minima over ALL paths of each train, minus mu'u."""
    assert all(v >= 0 for v in mu.values()); tot = -sum(v * capacity(I, r[0]) for r, v in mu.items()); parts = {}
    for t in I.trains():
        P = paths(I, t); c = cost(I, t, P); best = None
        for p, ci in zip(P, c):
            v = F(int(ci)) + sum((mu.get((res, m), 0) for res, a, b in intervals(I, t, [int(z) for z in p]) for m in range(a, b, I.step)), F(0))
            best = v if best is None else min(best, v)
        parts[t] = best; tot += best
    return tot, parts


def primal_value(I, w):
    """exact cost of weights w = {(train, path): Fraction}; asserts every train sum, every sign and every capacity."""
    use = {}; s = {}; z = F(0)
    for (t, p), v in w.items():
        assert v > 0 and tuple(p) in {tuple(q) for q in paths(I, t).tolist()}
        s[t] = s.get(t, 0) + v; z += v * int(cost(I, t, np.array([p]))[0])
        for res, a, b in intervals(I, t, p):
            for m in range(a, b, I.step): use[res, m] = use.get((res, m), 0) + v
    assert all(s[t] == 1 for t in I.trains()); assert all(v <= capacity(I, r[0]) for r, v in use.items()); return z


XY, YB = ("sec", "XY"), ("sec", "YB"); H2 = F(1, 2)
if __name__ == "__main__":
    for k, I in CASES.items():
        r = lp(I); print(f"{k:13s} LP={r['z']} {r['status']} rows={len(r['rows'])} cols={sum(len(p) for p in r['P'].values())}", flush=True)
    w = {("E", (0, 10, 20)): H2, ("E", (20, 30, 40)): H2, ("W", (10, 20, 30)): H2, ("W", (30, 40, 50)): H2}
    pv = primal_value(M, w); dv, parts = dual_value(M, {(XY, 29): F(10), (YB, 29): F(10)})
    print("meet10 exact: primal", pv, " dual", dv, parts); assert pv == dv == 20
    json.dump(dict(primal=[[t, list(p), str(v)] for (t, p), v in w.items()], dual={"XY@29": "10", "YB@29": "10"}, value=20), open("certificates/meet10_lp.json", "w"), indent=1)
    for k, w, mu in [("fixed_starts", None, None), ("offset5", None, None)]:
        I = CASES[k]; r = lp(I); fr = lambda v: F(v).limit_denominator(1000)
        wt = {(t, tuple(int(q) for q in r["P"][t][j])): fr(r["x"][t][j]) for t in r["tr"] for j in np.where(r["x"][t] > 1e-9)[0]}
        m = {r["rows"][j]: fr(r["mu"][j]) for j in np.where(r["mu"] > 1e-9)[0]}
        print(k, "exact: primal", primal_value(I, wt), " dual", dual_value(I, m)[0])
