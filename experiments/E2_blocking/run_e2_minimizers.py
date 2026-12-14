"""E2 add-on (new runner): every augmented minimizer of Example 5 at 1.0 and 1.01 rho*, by enumerating all joint plans
(23,040 per instance) and evaluating each with upstream core.al_value. Separates the two certificates:
LB = UB (z_AU = z_IP) and "every augmented minimizer has r = 0" (Prop. 2: guaranteed for rho > rho*).

    python experiments/E2_blocking/run_e2_minimizers.py
Writes logs/e2_minimizers.json.
"""
import itertools, json, math, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; EXP = HERE.parent; ROOT = EXP.parent
sys.path[:0] = [str(HERE), str(EXP), str(ROOT)]; sys.dont_write_bytecode = True
from e2_lib import core
from sop_lib import to_code
from milp import solve_highs
from sop.apps import blocking4


def census(P, mu, rc, tol=1e-6):
    best = math.inf; out = []; vals = []
    for sel in itertools.product(*[P.by_k[k] for k in P.subunits]):
        v = core.al_value(P, sel, mu, rc); vals.append(v)
        if v < best - tol: best, out = v, [sel]
        elif abs(v - best) <= tol: out.append(sel)
    nxt = min((v for v in vals if v > best + tol), default=None)
    return best, nxt, [dict(names=[P.cols[j].name for j in s], cost=P.objective(s), feasible=bool(P.feasible(s))) for s in out], len(vals)


def main():
    out = {}
    for b, mult in (("ex5x1", 1.0), ("ex5x2", 2.0)):
        P = blocking4.build(mult); z, _, mu = core.dw_lp(P); L, _ = core.lagrangian(P, mu)
        v = solve_highs(P, True, 600)["obj"]; rs = v - L
        out[b] = dict(z_LP=z, z_IP=v, rho_star_paper=rs)
        for f in (1.0, 1.01):
            t0 = time.time(); best, nxt, plans, n = census(P, mu, to_code(f * rs))
            out[b][str(f)] = dict(z_AU=best, next_best=nxt, plans_evaluated=n, minimizers=plans,
                                  lb_equals_ub=bool(abs(best - v) < 1e-6 * v), all_zero_residual=bool(all(p["feasible"] for p in plans)),
                                  secs=time.time() - t0, how="enumeration of every joint plan, upstream core.al_value")
            print(b, f, f"z_AU {best:,.2f}  minimizers {len(plans)}  feasible {[p['feasible'] for p in plans]}  next {nxt}", flush=True)
    (HERE / "logs" / "e2_minimizers.json").write_text(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
