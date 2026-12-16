"""Can ordinary linear strengthening close the gap? Starts from the full-column master LP and adds valid inequalities.
 F1  asymmetric section cliques: on one section, E starts in [p,q] and W starts in [q-19, p+19] all conflict pairwise
     (|a-b| < 20), so their total weight is <= 1. The minute rows are only the members with q-p = 19.
 F2  general cliques S (E paths) x T (W paths), every pair in conflict. Two trains: the conflict graph is the complement of
     a bipartite graph, hence perfect, so ALL cliques together describe the integer hull. Separation is a min cut."""
import json
from fractions import Fraction as F
import numpy as np, networkx as nx
from model import *
import master_lp, enumerate_all


def setup(I):
    P = {t: paths(I, t) for t in ("E", "W")}; return P, enumerate_all.conflict(I, "E", P["E"], "W", P["W"])


def f1(I, P, x, eps=1e-7):
    """most violated window pairs per section"""
    h = I.run + I.clear; out = []
    for s in SECTIONS:
        kE, kW = route("E").index(s), route("W").index(s); a, b = P["E"][:, kE], P["W"][:, kW]; n = I.T + 1
        A = np.bincount(a, x["E"], n); B = np.concatenate([[0], np.cumsum(np.bincount(b, x["W"], n))]); CA = np.concatenate([[0], np.cumsum(A)])
        sup = np.where(A > eps)[0]
        for p in sup:
            for q in sup:
                if p <= q < p + 2 * h - 1:
                    lo, hi = max(0, q - h + 1), min(n - 1, p + h - 1)
                    if hi < lo: continue
                    v = CA[q + 1] - CA[p] + B[hi + 1] - B[lo]
                    if v > 1 + 1e-6: out.append((v, s, int(p), int(q), int(q - h + 1), int(p + h - 1)))
    return sorted(out, reverse=True)[:40]


def f1_vec(P, c):
    _, s, p, q, lo, hi = c; a, b = P["E"][:, route("E").index(s)], P["W"][:, route("W").index(s)]
    return {"E": ((a >= p) & (a <= q)).astype(float), "W": ((b >= lo) & (b <= hi)).astype(float)}, 1.0


def f2(P, bad, x, eps=1e-9):
    """max-weight clique on the support by min cut (Konig), then lifted to a maximal clique over ALL paths."""
    i = np.where(x["E"] > eps)[0]; j = np.where(x["W"] > eps)[0]; g = nx.DiGraph(); g.add_node("s"); g.add_node("t")
    for a in i: g.add_edge("s", ("E", a), capacity=float(x["E"][a]))
    for b in j: g.add_edge(("W", b), "t", capacity=float(x["W"][b]))
    for a in i:
        for b in j:
            if not bad[a, b]: g.add_edge(("E", a), ("W", b))
    cut, (S, _) = nx.minimum_cut(g, "s", "t"); w = x["E"][i].sum() + x["W"][j].sum() - cut
    if w <= 1 + 1e-6: return None
    out = []
    SE = [a for a in i if ("E", a) in S]; TW = [b for b in j if ("W", b) not in S]
    T = bad[SE].all(0); Sx = bad[:, T].all(1); out.append((Sx, T))               # extend T first
    Sx = bad[:, TW].all(1); T = bad[Sx].all(0); out.append((Sx, T))                # extend S first
    for a, b in out: assert bad[np.ix_(a, b)].all()
    return w, [({"E": a.astype(float), "W": b.astype(float)}, 1.0) for a, b in out]


def certificate(I, P, bad, r, cuts):
    """rational re-check of the final bound: rounded multipliers, minimum over every path, validity of every used clique."""
    nu = [F(v).limit_denominator(720) if v > 1e-8 else F(0) for v in r["nu"]]; mu = [F(v).limit_denominator(720) if v > 1e-8 else F(0) for v in r["mu"]]
    tot = -sum(nu) - sum(a * int(b) for a, b in zip(mu, r["u"])); D = 720
    import math
    for v in nu + mu: D = D * v.denominator // math.gcd(D, v.denominator)
    for t in ("E", "W"):
        c = cost(I, t, P[t]).astype(object) * D
        for v, k in zip(nu, cuts):
            if v: c = c + int(v * D) * k[0][t].astype(int).astype(object)
        for j, v in enumerate(mu):
            if v: c = c + int(v * D) * r["H"][t][:, j].astype(int).astype(object)
        tot += F(min(c), D)
    for v, k in zip(nu, cuts):
        if v: assert bad[np.ix_(k[0]["E"] > 0, k[0]["W"] > 0)].all()
    return tot, sum(1 for v in nu if v), sum(1 for v in mu if v)


def loop(I, fam, maxit=200, verbose=False):
    P, bad = setup(I); cuts = []; hist = []
    for it in range(maxit):
        r = master_lp.lp(I, cuts)
        if r["z"] is None: return dict(z=None, status=r["status"], cuts=len(cuts), hist=hist)
        hist.append(round(r["z"], 6)); new = []
        if "F1" in fam: new += [f1_vec(P, c) for c in f1(I, P, r["x"])]
        if "F2" in fam and not new:
            k = f2(P, bad, r["x"]); new += k[1] if k else []
        if not new: break
        cuts += new
    ex = certificate(I, P, bad, r, cuts); return dict(z=r["z"], cuts=len(cuts), rounds=it + 1, hist=hist, exact=ex, r=r, P=P, bad=bad, cutlist=cuts)


if __name__ == "__main__":
    P, bad = setup(M); id_ = lambda t, p: int(np.where((P[t] == p).all(1))[0][0])
    SE = [id_("E", (0, 10, 20)), id_("E", (20, 30, 40))]; TW = [id_("W", (10, 20, 30)), id_("W", (30, 40, 50))]
    print("documented four columns are a clique:", bool(bad[np.ix_(SE, TW)].all()))
    four = ({"E": np.isin(np.arange(len(P["E"])), SE).astype(float), "W": np.isin(np.arange(len(P["W"])), TW).astype(float)}, 1.0)
    r = master_lp.lp(M, [four]); print("LP after the unlifted 4-column clique cut:", r["z"])
    T = bad[SE].all(0); S = bad[:, T].all(1); print(f"lifted clique A: {int(S.sum())} E paths x {int(T.sum())} W paths; LP:", master_lp.lp(M, [({'E': S.astype(float), 'W': T.astype(float)}, 1.0)])["z"])
    S = bad[:, TW].all(1); T = bad[S].all(0); print(f"lifted clique B: {int(S.sum())} E paths x {int(T.sum())} W paths; LP:", master_lp.lp(M, [({'E': S.astype(float), 'W': T.astype(float)}, 1.0)])["z"])
    out = {}
    for k in ("meet10", "offset5", "fixed_starts", "extra_X"):
        for fam in (("F1",), ("F1", "F2"), ("F2",)):
            r = loop(CASES[k], fam); out[f"{k} {'+'.join(fam)}"] = dict(z=r["z"], cuts=r["cuts"], rounds=r["rounds"], exact=str(r["exact"][0]), hist=r["hist"])
            print(f"{k:12s} {'+'.join(fam):6s} LP={r['z']:.6f} cuts={r['cuts']} rounds={r['rounds']} exact bound={r['exact'][0]} active cuts={r['exact'][1]} minute rows={r['exact'][2]} hist={r['hist'][:4]}..{r['hist'][-2:]}", flush=True)
    json.dump(out, open("certificates/clique_bounds.json", "w"), indent=1)
