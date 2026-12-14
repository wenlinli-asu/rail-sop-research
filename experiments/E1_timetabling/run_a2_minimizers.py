"""Audit A2 (new): split "certificate" into two separate facts at each rho on the FULL pool.

  (i)  LB = UB proof:  the exact augmented minimum z_AU (a valid lower bound, A1) equals the independently validated
       feasible UB (z_IP from HiGHS / CPLEX / compact MILP). This proves optimality whatever the minimizers look like.
  (ii) every augmented minimizer has zero residual. Upstream `residual()` picks the integer slack by (mu, rho) and,
       when two slacks tie (mu = rho_code/2 * k), may report r = -1 for a FEASIBLE plan; so here a minimizer is
       classified directly:  feasible and z_AU = c'x  -> r = 0 is attained (zero residual);
                             infeasible               -> some row has n > b, so r > 0 for every slack.
       (The residual test of sop_lib.certified is therefore conservative: r = 0 reported => optimal; r != 0 reported
        does not exclude a feasible minimizer.)

    python experiments/E1_timetabling/run_a2_minimizers.py
"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.dirname(HERE); ROOT = os.path.dirname(EXP)
sys.path[:0] = [HERE, EXP, ROOT]; sys.dont_write_bytecode = True
import numpy as np
from run_a1_fullpool import enum_two, screen, extend_mu, case04g
from run_e1_opposing import INSTANCES
from sop_lib import core, to_code
from adapters.timetabling import build_problem, free_run

FRACS = (0.0, 0.1, 0.25, 0.5, 1.0, 1.01)


def study(tag, inst, z_ip, mu_source):
    fr = sum(free_run(inst, j) for j in inst.jobs)
    P_ref = build_problem(inst, max_delay=30)
    if mu_source == "X_UB":
        P_UB = build_problem(inst, max_delay=int(z_ip - fr)); _, _, muU = core.dw_lp(P_UB); mu = extend_mu(P_UB, muU, P_ref)
    else:
        _, _, mu = core.dw_lp(P_ref)
    z, _, _ = core.dw_lp(P_ref); L, _ = core.lagrangian(P_ref, mu); rs = z_ip - L
    out = []
    for f in FRACS:
        rc = to_code(f * rs); e = enum_two(P_ref, mu, rc); tail, _ = screen(mu, rc, fr, 30)
        assert tail >= e["q"] - 1e-9
        feas = [(a, b) for a, b in e["ties"] if P_ref.feasible((a, b))]
        feas_zero = [(a, b) for a, b in feas if abs(P_ref.objective((a, b)) - e["q"]) < 1e-9]
        infeas = [(a, b) for a, b in e["ties"] if not P_ref.feasible((a, b))]
        names = lambda S: [[P_ref.cols[a].name, P_ref.cols[b].name] for a, b in S]
        row = dict(instance=tag, mu=mu_source, frac=f, rho_paper=f * rs, rho_code=rc, z_AU_full=e["q"],
                   lb_equals_ub_proof=bool(e["q"] >= z_ip - 1e-9), minimizers=len(e["ties"]),
                   feasible_zero_residual=len(feas_zero), infeasible=len(infeas),
                   feasible_with_negative_slack_term=len(feas) - len(feas_zero),
                   all_minimizers_zero_residual=bool(len(feas_zero) == len(e["ties"])) if f > 0 else None,
                   feasible_minimizers=names(feas_zero), infeasible_minimizers=names(infeas)[:4],
                   upstream_residual_says_zero=e["minimizers_zero_residual"])
        out.append(row)
        print(f"{tag} mu={mu_source} {f}rho*: z_AU={e['q']:.6g} LB=UB proof={row['lb_equals_ub_proof']} | minimizers {len(e['ties'])}: "
              f"feasible r=0 {len(feas_zero)}, feasible r!=0 {len(feas) - len(feas_zero)}, infeasible {len(infeas)} (upstream residual reports r=0 for {e['minimizers_zero_residual']}) | "
              f"all r=0: {row['all_minimizers_zero_residual']} | {names(feas_zero)[:1]} {names(infeas)[:2]}", flush=True)
    return out


def main():
    res = []
    res += study("case04g", case04g(), 31.0, "X_UB")
    res += study("case04g", case04g(), 31.0, "X_ref")
    og = dict(INSTANCES)["case04og"]
    res += study("case04og (SENSITIVITY, opposing)", og, 19.0, "X_ref")
    with open(os.path.join(HERE, "logs", "a2_minimizers.json"), "w") as fh:
        json.dump(res, fh, indent=1)


if __name__ == "__main__":
    main()
