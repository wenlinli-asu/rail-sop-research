"""Exhaustive audit of the augmented bound  q(rho; mu) = min over ALL binary path pairs and integer slacks s >= 0 of
c + mu'r + rho ||r||^2,  r = Hx + s - u  (PAPER rho; the upstream code uses rho_code = 2 rho).
Row usage is n = e + w (two trains, 0/1 incidences), so for any mu the sum of row terms is bilinear and one matrix product
evaluates all 5456 x 1771 pairs."""
import json
import numpy as np, highspy
from fractions import Fraction as F
from model import *
import master_lp, enumerate_all

P = {t: paths(M, t) for t in ("E", "W")}; rows, u, H = incidence(M, P); HE, HW = H["E"], H["W"]
C = cost(M, "E", P["E"])[:, None] + cost(M, "W", P["W"])[None, :]
FEAS = ~enumerate_all.conflict(M, "E", P["E"], "W", P["W"]); Vsum = HE @ HW.T          # every capacity is 1: doubly used rows
assert ((Vsum == 0) == FEAS).all(), "interval rules and minute rows disagree"
ix = {r: k for k, r in enumerate(rows)}; m = len(rows); MU0 = np.zeros(m); MU0[ix[("sec", "XY"), 29]] = MU0[ix[("sec", "YB"), 29]] = 10


def q_all(mu, rho):
    """value of every pair after the best integer slack. Capacity 1: unused row r in {-1, 0}; used once r = 0; twice r = 1.
    (r >= 1 on a row that can reach 0 is never better because mu, rho >= 0.)"""
    f0 = np.minimum(0, rho - mu); f2 = mu + rho
    return C + f0.sum() - (HE @ f0)[:, None] - (HW @ f0)[None, :] + (HE * (f2 + f0)) @ HW.T


def q(mu, rho): return float(q_all(mu, rho).min())


def residual(i, j, mu, rho):
    n = HE[i] + HW[j]; return np.where(n == 2, 1.0, np.where((n == 0) & (mu > rho), -1.0, 0.0))


def envelope():
    """documented prices: exact integer lines A + B rho of every pair and every slack choice; lower envelope for all rho >= 0."""
    k = [ix[("sec", "XY"), 29], ix[("sec", "YB"), 29]]; lines = set()
    V = np.rint(Vsum).astype(int); n = [np.rint(HE[:, a][:, None] + HW[:, a][None, :]).astype(int) for a in k]
    base = C + 10 * sum((x == 2).astype(int) for x in n); un = sum((x == 0).astype(int) for x in n)
    for take in (0, 1, 2):                                   # how many unused priced rows keep r = -1
        ok = un >= take; lines |= set(map(tuple, np.unique(np.stack([base[ok] - 10 * take, V[ok] + take], 1), axis=0).tolist()))
    return sorted(lines)


BOX = 40.0                                                   # price cap: the optimal face is unbounded (see rays())


def face_lp(box=BOX):
    """dual-optimal face {0 <= mu <= box, pi_E + pi_W - sum mu = 20} as a HiGHS model over (mu, pi_E, pi_W, theta)."""
    h = highspy.Highs(); h.setOptionValue("output_flag", False); inf = highspy.kHighsInf
    for _ in range(m): h.addVar(0, box)
    h.addVar(-inf, inf); h.addVar(-inf, inf); h.addVar(-inf, 100)                       # pi_E, pi_W, theta
    for j, (t, Hm) in enumerate((("E", HE), ("W", HW))):
        c = cost(M, t, P[t])
        for p in range(len(c)):
            nz = np.where(Hm[p])[0]; h.addRow(-inf, float(c[p]), len(nz) + 1, [*nz.tolist(), m + j], [-1.0] * len(nz) + [1.0])
    h.addRow(20.0, 20.0, m + 2, list(range(m + 2)), [-1.0] * m + [1.0, 1.0]); return h


def setobj(h, v, sense):
    for j in range(m + 3): h.changeColCost(j, float(v[j]))
    h.changeObjectiveSense(sense)


def opt(h):
    h.run(); assert h.modelStatusToString(h.getModelStatus()) == "Optimal", h.modelStatusToString(h.getModelStatus())
    return np.array(h.getSolution().col_value)


def box_lp(box=BOX):
    h = highspy.Highs(); h.setOptionValue("output_flag", False)
    for _ in range(m): h.addVar(0, box)
    h.addVar(0, 0); h.addVar(0, 0); h.addVar(-highspy.kHighsInf, 100); return h


def rays():
    """pairs of rows whose usages sum to 2 in EVERY selection of one path per train: equal prices on both never change L."""
    out = []
    for a in range(m):
        for b in range(a + 1, m):
            if (HE[:, a] + HE[:, b] == 1).all() and (HW[:, a] + HW[:, b] == 1).all(): out.append((slot(rows[a]), slot(rows[b])))
    return out


def maximise(h, rho, iters=400, tol=1e-6):
    """max over mu in h's region of the concave function q(rho; mu): cutting planes, separation by full enumeration."""
    o = np.zeros(m + 3); o[m + 2] = 1; setobj(h, o, highspy.ObjSense.kMaximize); best = -1e9; inf = highspy.kHighsInf; arg = None
    for it in range(iters):
        x = opt(h); mu = np.maximum(x[:m], 0); up = x[m + 2]
        Q = q_all(mu, rho); lo = float(Q.min())
        if lo > best: best, arg = lo, mu.copy()
        if up - best < tol: break
        flat = np.argpartition(Q, 60, axis=None)[:60]
        for f in flat[np.argsort(Q.ravel()[flat])][:60]:
            i, j = np.unravel_index(f, Q.shape); r = residual(i, j, mu, rho); nz = np.where(r)[0]
            h.addRow(-inf, float(C[i, j] + rho * (r * r).sum()), len(nz) + 1, [*nz.tolist(), m + 2], [*(-r[nz]).tolist(), 1.0])
    return best, up, arg, it + 1


if __name__ == "__main__":
    print("pairs", C.size, " rows", m, " feasible", int(FEAS.sum()))
    L = envelope(); env = lambda r: min(F(a) + F(b) * r for a, b in L)
    # exact envelope: q is concave piecewise linear; equality with 20+10min(rho,1) at 0 and 1 plus line (30,0) and (20,10) settles every rho
    print("distinct lines (A,B):", len(L), " contains (20,10):", (20, 10) in L, " (30,0):", (30, 0) in L)
    print("min A =", min(a for a, b in L), "; min over lines of A+B =", min(a + b for a, b in L), "-> q = 20+10min(rho,1) exactly")
    assert env(F(0)) == 20 and env(F(1)) == 30 and min(a for a, _ in L) == 20
    for r in (F(0), F(1, 10), F(1, 2), F(9, 10), F(1), F(11, 10), F(2), F(10)): print("  rho", r, " q", env(r), " float check", q(MU0, float(r)))
    for r in (0.5, 0.999, 1.0, 1.001):
        Q = q_all(MU0, r); z = Q.min(); A = np.abs(Q - z) < 1e-9; print(f"  minimisers at rho={r}: value {z:.4f} feasible {int((A & FEAS).sum())} infeasible {int((A & ~FEAS).sum())}")
        if r == 0.999: print("    violated-minute counts among them:", sorted(set(np.rint(Vsum[A]).astype(int).tolist())))
    print("rays of the optimal dual face (row pairs):", rays())
    h = face_lp(); rng = np.random.default_rng(0); hi = np.zeros(m); o = np.zeros(m + 3)
    for j in range(m): o[:] = 0; o[j] = 1; setobj(h, o, highspy.ObjSense.kMaximize); hi[j] = opt(h)[j]
    by = {}
    for j in range(m):
        if hi[j] > 1e-7: by.setdefault(rows[j][0], []).append((rows[j][1], round(float(hi[j]), 3)))
    print(f"rows that can carry a positive price in an LP-optimal dual (max price, box {BOX}):", sum(map(len, by.values())))
    for k, v in sorted(by.items()): print("  ", k, v)
    uniq = {}; nz = np.where(hi > 1e-7)[0]
    for it in range(300):
        o[:] = 0; o[nz] = rng.normal(size=len(nz)) - (it % 3) * .7; setobj(h, o, highspy.ObjSense.kMaximize); mu = np.maximum(opt(h)[:m], 0)
        assert abs(q(mu, 0.0) - 20) < 1e-6; uniq[tuple(np.round(mu, 6))] = mu
    U = list(uniq.values()); print("distinct optimal duals sampled (each re-verified L = 20 on all pairs):", len(U)); tab = {}
    for rho in (0.1, 0.25, 0.5, 1.0, 2.0, 3.0, 5.0, 9.0, 10.0):
        vals = [q(v, rho) for v in U]; w = U[int(np.argmin(vals))]
        for _ in range(8):                                   # descend: minimise the active supergradient over the face
            Q = q_all(w, rho); i, j = np.unravel_index(Q.argmin(), Q.shape); o[:] = 0; o[:m] = residual(i, j, w, rho)
            setobj(h, o, highspy.ObjSense.kMinimize); n = np.maximum(opt(h)[:m], 0)
            if q(n, rho) < q(w, rho) - 1e-9: w = n
            else: break
        assert abs(q(w, 0.0) - 20) < 1e-6
        tab[rho] = (q(MU0, rho), q(w, rho), float(np.median(vals)), max(vals), w)
        print(f"  rho={rho:5}: documented {tab[rho][0]:.4f} | other optimal duals: worst found {tab[rho][1]:.4f} median {tab[rho][2]:.4f} best {tab[rho][3]:.4f}", flush=True)
    w = tab[1.0][4]; print("worst dual found at rho=1:", {slot(rows[j]): round(float(w[j]), 4) for j in np.where(w > 1e-7)[0]})
    print("  its q:", {r: round(q(w, r), 4) for r in (0, 1, 2, 5, 9, 9.9, 10)})
    print("all prices mu >= 0, not only LP-optimal ones (cutting planes; [best value found, upper bound]):"); allmu = {}
    for rho in (0.1, 0.25, 0.5, 0.75):
        b, up, arg, it = maximise(box_lp(), rho); allmu[rho] = (b, up)
        print(f"  rho={rho}: [{b:.4f}, {up:.4f}] iterations {it}  L at that price {q(arg, 0.0):.4f}  documented {q(MU0, rho):.4f}", flush=True)
    json.dump(dict(worst_dual_rho1={slot(rows[j]): float(w[j]) for j in np.where(w > 1e-7)[0]}, table={str(k): v[:4] for k, v in tab.items()}, all_prices={str(k): v for k, v in allmu.items()}), open("certificates/alternative_duals.json", "w"), indent=1)
