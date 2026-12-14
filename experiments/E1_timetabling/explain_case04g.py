"""E1 add-on (new): why the LP of case04g is fractional, and how the SOP penalty rules that out.

    python experiments/E1_timetabling/explain_case04g.py      # from the repository root, a few seconds

Prints (and writes logs/case04g_explain.json and logs/case04g_lp_solution.log):
  * the LP solution on X_UB (columns with lambda > 0) and the priced cell-minute rows (mu > 0);
  * the overlaps of the two half-plans on those rows;
  * the plans the classical Lagrangian picks at mu = LP duals (rho = 0) and their violated rows;
  * the augmented value of the best infeasible plan and of the best feasible plan as rho grows: the infeasible one
    pays c'x + mu'r + rho_paper * ||r||^2 and is overtaken at rho*_paper = 1.
"""
import itertools, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.dirname(HERE); ROOT = os.path.dirname(EXP)
sys.path[:0] = [EXP, ROOT]; sys.dont_write_bytecode = True
import numpy as np
from sop_lib import core, to_code
from adapters.timetabling import make_instance, build_problem


def main():
    inst = make_instance("case04g_two_trains_three_cells_gap",
                         [("A", 0, [(1, 3), (2, 5), (3, 5)]), ("B", 0, [(1, 5), (2, 2), (3, 3)])], headway=3)
    P = build_problem(inst, max_delay=8)                     # X_UB: every plan of cost <= UB = 31
    z, lam, mu = core.dw_lp(P)
    out = dict(z_LP=z, lp_columns=[(P.cols[j].name, P.cols[j].cost, round(x, 6)) for j, x in lam.items()],
               priced_rows=[(f"cell {P.R[i][1][1]} minute {P.R[i][1][2]}", float(mu[i])) for i in range(len(P.R)) if mu[i] > 1e-9])
    # overlaps of the LP's columns on the priced rows
    load = {j: {i for i, v in P.load[j].items() if v} for j in lam}
    out["lp_load_on_priced_rows"] = {f"cell {P.R[i][1][1]} minute {P.R[i][1][2]}": [P.cols[j].name for j in lam if i in load[j]]
                                     for i in range(len(P.R)) if mu[i] > 1e-9}
    # every pair: classical Lagrangian value, feasibility, violated rows
    pairs = []
    for sel in itertools.product(*[P.by_k[k] for k in P.subunits]):
        n = P.usage(sel); viol = [i for i in range(len(P.R)) if n[i] > P.rhs[i] + 1e-9]
        pairs.append((sel, P.objective(sel), viol))
    L = lambda sel: core.al_value(P, sel, mu, 0.0)
    Lbest = min(L(s) for s, _, _ in pairs)
    out["L_mu"] = Lbest
    out["lagrangian_minimizers"] = [dict(plan=[P.cols[j].name for j in s], cost=c, feasible=not v,
                                         violated=[f"cell {P.R[i][1][1]} minute {P.R[i][1][2]}" for i in v])
                                    for s, c, v in pairs if abs(L(s) - Lbest) < 1e-9][:6]
    best_feas = min((s for s, c, v in pairs if not v), key=lambda s: P.objective(s))
    best_inf = min((s for s, c, v in pairs if v), key=lambda s: L(s))
    curve = []
    for rp in (0, 0.1, 0.25, 0.5, 1.0, 1.01):
        rc = to_code(rp)
        curve.append(dict(rho_paper=rp, best_infeasible=min(core.al_value(P, s, mu, rc) for s, c, v in pairs if v),
                          best_feasible=core.al_value(P, best_feas, mu, rc)))
    out["best_feasible"] = [P.cols[j].name for j in best_feas]; out["best_infeasible_at_rho0"] = [P.cols[j].name for j in best_inf]
    out["augmented_value_vs_rho"] = curve
    with open(os.path.join(HERE, "logs", "case04g_explain.json"), "w") as fh: json.dump(out, fh, indent=1, default=float)
    lines = [f"{z:g}"] + [f"{nm} {c:g} {x:g}" for nm, c, x in out["lp_columns"]] + \
            ["nonzero mu " + ", ".join(f"{r}: {v:g}" for r, v in out["priced_rows"])]
    with open(os.path.join(HERE, "logs", "case04g_lp_solution.log"), "w") as fh: fh.write("\n".join(lines) + "\n")
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
