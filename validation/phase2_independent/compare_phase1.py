"""Only file that touches Phase 1 records or upstream code, and only to compare. It runs after the independent solvers."""
import csv, json, sys
from pathlib import Path
import numpy as np
from model import *
import enumerate_all, master_lp, milp, augmented as A

P1 = Path(__file__).resolve().parents[2] / "research" / "phase1_single_track"; UP = P1.parents[1] / "upstream" / "second-order-pricing"
data = json.loads((P1 / "cases.json").read_text()); rec = {r["case"]: r for r in csv.DictReader(open(P1 / "comparison.csv"))}; bad = 0
for k, I in CASES.items():                                             # inputs, then values
    d = data["defaults"] | data["cases"][k]
    same = dict(I.ready) == d["ready"] and I.cap() == d["waiting_places"] and (I.T, I.step, I.max_dep, I.max_dwell, I.run, I.clear) == (d["horizon"], d["step"], d["max_departure_delay"], d["max_dwell"], data["run"], data["clearance"])
    e = enumerate_all.solve(I); lp = master_lp.lp(I)["z"]; f = lambda s: None if s == "" else float(s); r = rec[k]
    ok = same and f(r["LP"]) == (None if lp is None else round(lp, 7)) and f(r["IP"]) == e["z"] and int(r["columns"]) == sum(e["sizes"].values()); bad += not ok
    print(f"{k:13s} inputs {'same' if same else 'DIFFER'}  LP {r['LP'] or 'inf'} / {lp}  IP {r['IP'] or 'inf'} / {e['z']}  {'OK' if ok else 'MISMATCH'}")
print("mismatches:", bad)

s = [json.loads(l) for l in open(P1 / "logs" / "solutions.jsonl")]; s = next(r for r in s if r["case"] == "meet10"); mu = np.zeros(A.m)
for res, t, v in s["prices"]: mu[A.ix[(("wait" if len(res) == 1 else "sec"), res), t]] = v
print("\nPhase 1's own solver-returned prices for meet10:", s["prices"])
tab = {r: round(A.q(mu, r), 4) for r in (0, .5, 1, 2, 3, 4, 5, 6, 8, 10)}; print("  q(rho) at these prices:", tab)
lo, hi = 0.0, 10.0
for _ in range(30):
    c = (lo + hi) / 2; lo, hi = (lo, c) if A.q(mu, c) > 30 - 1e-7 else (c, hi)
print("  reaches 30 at rho =", round(hi, 4), "(documented hand prices: 1)")

sys.path.insert(0, str(UP)); sys.dont_write_bytecode = True
from sop import core                                                    # unmodified upstream kernel
I = M; P = A.P; cols = [core.Column(t, float(c), h=tuple((r, 1) for r, v in zip(A.rows, H) if v), name=f"{t}{tuple(int(x) for x in p)}")
                        for t, Hm in (("E", A.HE), ("W", A.HW)) for p, c, H in zip(P[t], cost(I, t, P[t]), Hm)]
U = core.Problem("meet10", cols, caps={r: 1 for r in A.rows}); order = [U.ridx["H", r] for r in A.rows]; rng = np.random.default_rng(1); worst = 0; n = 0
for prices in (A.MU0, mu):
    v = np.zeros(len(U.R)); v[order] = prices
    for rho in (0.3, 1.0, 7.0):
        Q = A.q_all(prices, rho)
        for _ in range(150):
            i, j = int(rng.integers(len(P["E"]))), int(rng.integers(len(P["W"]))); worst = max(worst, abs(core.al_value(U, [i, len(P["E"]) + j], v, 2 * rho) - Q[i, j])); n += 1
print(f"\nupstream al_value(rho_code = 2 rho_paper) against the enumeration: {n} random selections, largest difference {worst:.2e}")
v = np.zeros(len(U.R)); v[order] = A.MU0; i = int(np.where((P["E"] == (0, 10, 30)).all(1))[0][0]); j = int(np.where((P["W"] == (10, 30, 40)).all(1))[0][0])
print("shared-wait witness, upstream value at rho_code = 1:", core.al_value(U, [i, len(P["E"]) + j], v, 1.0), " at rho_code = 2:", core.al_value(U, [i, len(P["E"]) + j], v, 2.0))

certs = []
for a, b in enumerate_all.solve(M)["opt"]:                             # feasibility certificates of every optimum
    cl = sorted((f"{r[0]}:{r[1]}", s, e, t) for t, p in (("E", a), ("W", b)) for r, s, e in intervals(M, t, p))
    assert all(not (x[0] == y[0] and x[3] != y[3] and x[1] < y[2] and y[1] < x[2]) for x in cl for y in cl)
    arr = {t: {st: p[k] + 10 for k, st in enumerate(stops(t))} for t, p in (("E", a), ("W", b))}; sep = min(abs(arr["E"][q] - arr["W"][q]) for q in STATIONS)
    certs.append(dict(E=a, W=b, delay=[a[2] - 20, b[2] - 30], claims=cl, min_opposing_arrival_separation=sep))
json.dump(certs, open("certificates/meet10_all_optima.json", "w"), indent=0)
print("certificates written:", len(certs), "; optima that also satisfy a 10-minute opposing arrival headway:", sum(c["min_opposing_arrival_separation"] >= 10 for c in certs))
assert bad == 0 and worst < 1e-9
