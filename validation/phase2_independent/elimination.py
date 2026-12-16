"""Is a cut even needed? Delete every path that conflicts with ALL paths of the other train (repeat to a fixed point), then
solve the plain minute-row LP on what is left. Also: the same, and the clique loop, for longer horizons."""
import numpy as np, scipy.sparse as sp, highspy, time
from model import *
import cliques, milp, enumerate_all


def lp_on(I, P):
    rows, u, H = incidence(I, P); tr = list(P); n = sum(len(P[t]) for t in tr); c = np.concatenate([cost(I, t, P[t]) for t in tr])
    from scipy.optimize import linprog
    Ae = np.vstack([np.concatenate([np.full(len(P[t]), float(t == q)) for t in tr]) for q in tr])
    r = linprog(c, A_ub=sp.csr_matrix(np.hstack([H[t].T for t in tr])), b_ub=u, A_eq=Ae, b_eq=np.ones(len(tr)), method="highs")
    return r.fun if r.status == 0 else None


def eliminate(I):
    P, bad = cliques.setup(I); ok = ~bad; e = np.ones(ok.shape[0], bool); w = np.ones(ok.shape[1], bool); rounds = 0
    while True:
        e2 = e & ok[:, w].any(1); w2 = w & ok[e2].any(0)
        if (e2 == e).all() and (w2 == w).all(): break
        e, w = e2, w2; rounds += 1
    return P, {"E": P["E"][e], "W": P["W"][w]}, rounds


if __name__ == "__main__":
    for k in ("offset5", "meet10", "extra_X", "fixed_starts"):
        P, Q, n = eliminate(CASES[k]); print(f"{k:12s} E {len(P['E'])}->{len(Q['E'])}  W {len(P['W'])}->{len(Q['W'])}  plain LP after deletion = {lp_on(CASES[k], Q)}   (IP {enumerate_all.solve(CASES[k])['z']})", flush=True)
    print("longer horizons, meet10 data otherwise unchanged:")
    for T in (60, 65, 70, 80):
        I = vary(T=T); t0 = time.time(); P, Q, n = eliminate(I); a = milp.solve(I, relax=True)["z"]; b = milp.solve(I)["z"]; e = lp_on(I, Q)
        c = cliques.loop(I, ("F2",)) if T <= 70 else None; c1 = cliques.loop(I, ("F1",)) if T <= 70 else None
        print(f"  T={T}: LP {a:.4f} IP {b:.4f} | paths E {len(P['E'])}->{len(Q['E'])} W {len(P['W'])}->{len(Q['W'])}, LP after deletion {e:.4f}"
              + (f" | F1 {c1['z']:.4f} | general cliques {c['z']:.4f} exact {c['exact'][0]} ({c['cuts']} cuts, {c['rounds']} rounds)" if c else "") + f"  [{time.time()-t0:.0f}s]", flush=True)
