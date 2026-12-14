"""Audit A4 (new runner): two trains in OPPOSITE directions on the same three cells.

    python experiments/E1_timetabling/run_e1_opposing.py

Line and rules (exactly the E1 rules; nothing direction-specific is added or dropped)
    Cells 1, 2, 3 in a row, each one single-track block section (unary resource, capacity 1). Between two cells and at
    both ends there is a station whose siding holds any number of waiting trains (the old per-train DP's WAIT state
    holds no cell). A runs 1 -> 2 -> 3, B runs 3 -> 2 -> 1.
    Direction exclusion: a cell holds one train at a time whatever its direction, so an opposing train can enter a cell
    only after the other has left it; trains meet and pass only at the stations between cells.
    Headway: one value H = 3 min for every pair of occupations of one cell (same or opposite direction, as in the old
    code's ResourceCalendar): e1 + H <= s2 or e2 + H <= s1, i.e. the protected intervals [s, e + H) are disjoint.
    Objective: sum over trains of (completion - release) = total travel time (see A3 in docs/说明.md).
Instances
    case04o   case04's durations (5-5-5 both) and releases, B reversed.     Expected: LP gap 0 (reported as such).
    case04og  SENSITIVITY (labelled): A 3-2-2, B 2-2-2 (B reversed), both released at 0, H = 3: found by a search over
              small durations for a nonzero LP gap with both releases at 0.
Every method of run_e1.run (LP, HiGHS / CPLEX / compact MILP, upstream exact, enumeration, classical LR, old LR, old
order DP, SOP on X_UB with cumulative_dp and joint_min), plus the A1 full-pool check (exact enumeration of the
own-delay <= 30 pool and the tail screening bound) at mu = LP duals of X_ref.
"""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.dirname(HERE); ROOT = os.path.dirname(EXP)
sys.path[:0] = [HERE, EXP, ROOT]; sys.dont_write_bytecode = True
import numpy as np
import run_e1 as E1
from run_a1_fullpool import enum_two, screen, extend_mu
from sop_lib import core, to_code
from adapters.timetabling import make_instance, build_problem, free_run

INSTANCES = [
    ("case04o", make_instance("case04o_two_trains_three_cells_opposing",
                              [("A", 0, [(1, 5), (2, 5), (3, 5)]), ("B", 0, [(3, 5), (2, 5), (1, 5)])], headway=3,
                              meta=dict(note="case04 with B reversed"))),
    ("case04og", make_instance("case04og_opposing_sensitivity",
                               [("A", 0, [(1, 3), (2, 2), (3, 2)]), ("B", 0, [(3, 2), (2, 2), (1, 2)])], headway=3,
                               meta=dict(note="SENSITIVITY: opposing, durations chosen for a nonzero LP gap"))),
]


def full_pool(inst, v):
    fr = sum(free_run(inst, j) for j in inst.jobs)
    P_ref = build_problem(inst, max_delay=30); zR, _, muR = core.dw_lp(P_ref)
    L, _ = core.lagrangian(P_ref, muR); rs = (v - L) / 1.0
    out = dict(pool="own delay <= 30", columns=len(P_ref.cols), rows=len(P_ref.R), z_LP=zR, L_mu=L, rho_star_paper=rs, points=[])
    for f in E1.FRACS:
        rp = f * rs; rc = to_code(rp)
        e = enum_two(P_ref, muR, rc); tail, S = screen(muR, rc, fr, 30)
        out["points"].append(dict(frac=f, rho_paper=rp, rho_code=rc, q_X_ref=e["q"], tail_lower_bound=tail,
                                  q_full=e["q"] if tail >= e["q"] - 1e-9 else None, minimizers=e["minimizers"],
                                  minimizers_zero_residual=e["minimizers_zero_residual"], x=e["x"]))
    return out


def main():
    res, md = [], []
    for tag, inst in INSTANCES:
        r = E1.run(tag, inst)
        r["full_pool_check"] = full_pool(inst, r["MILP_highs_ref"]["obj"])
        res.append(r); md.append(E1.table(r))
        fp = r["full_pool_check"]
        md.append(f"\nFull-pool check (mu = LP duals of the delay <= 30 pool, {fp['columns']} columns; z_LP = {fp['z_LP']:g}, "
                  f"L(mu) = {fp['L_mu']:g}, rho*_paper = {fp['rho_star_paper']:g}):\n\n| rho/rho* | rho_paper | rho_code | z_AU on X_ref | "
                  "tail bound | z_AU full | minimizers (r = 0) |\n|---|---|---|---|---|---|---|\n" +
                  "\n".join(f"| {p['frac']} | {p['rho_paper']:.4g} | {p['rho_code']:.4g} | {p['q_X_ref']:.6g} | {p['tail_lower_bound']:.4g} | "
                            f"{'%.6g' % p['q_full'] if p['q_full'] is not None else 'NOT PROVEN'} | {p['minimizers']} ({p['minimizers_zero_residual']}) |"
                            for p in fp["points"]))
        print(md[-2] + md[-1], flush=True)
    with open(os.path.join(HERE, "logs", "e1_opposing.json"), "w") as fh:
        json.dump(res, fh, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
    with open(os.path.join(HERE, "logs", "e1_opposing.md"), "w") as fh:
        fh.write("\n\n".join(md) + "\n")


if __name__ == "__main__":
    main()
