"""Audit A1 (new): is the augmented minimum on the restricted pool X_UB the augmented minimum on the full pool?

Keeping only columns of cost <= UB keeps z_IP, but at finite rho the augmented minimum is over ALL of X: a column of
cost > UB could have a lower augmented value. This script compares, at the same multipliers mu and the same rho grid,
    q_UB   = min over X_UB      (own delay <= 8, the pool of the earlier E1 table)            upstream cumulative_dp
    q_ref  = min over X_ref     (own delay <= 30, 5,456 schedules per train)                  vectorized exact enumeration
                                                                                                + upstream joint_min (B&B)
and closes the tail (own delay > 30, unbounded horizon) with a screening bound (VRPTW-repo style):
    each '<=' row term  min_{s>=0} mu r + rho/2 r^2  is >= -min(mu b, mu^2 / (2 rho))   (>= 0 on a row with mu = 0),
    so any plan that uses a column of own delay >= 31 has augmented value >= (sum of free runs + 31) - S(mu, rho),
    S = sum_i min(mu_i b_i, mu_i^2 / (2 rho)). If that is >= q_ref, then q_full = q_ref exactly.

Two multiplier choices: mu_UB = LP duals of X_UB (the earlier table; extended by 0 to the rows only X_ref has) and
mu_ref = LP duals of X_ref. rho*_paper = (z_IP - L(mu)) / delta^2 with L(mu) on the same pool as the minimization.

    python experiments/E1_timetabling/run_a1_fullpool.py
"""
import json, math, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.dirname(HERE); ROOT = os.path.dirname(EXP)
sys.path[:0] = [EXP, ROOT]; sys.dont_write_bytecode = True
import numpy as np
from sop_lib import core, to_code
from adapters.timetabling import make_instance, build_problem, free_run

FRACS = (0.0, 0.1, 0.25, 0.5, 1.0, 1.01)
Z_IP = 31.0
JM_TL = 120          # upstream joint_min (B&B) on X_ref: a cross-check only; a timed-out run is reported as such


def case04g():
    return make_instance("case04g_two_trains_three_cells_gap",
                         [("A", 0, [(1, 3), (2, 5), (3, 5)]), ("B", 0, [(1, 5), (2, 2), (3, 3)])], headway=3)


def extend_mu(P_from, mu, P_to):
    out = np.zeros(len(P_to.R))
    for i, rr in enumerate(P_to.R):
        if rr in P_from.ridx: out[i] = mu[P_from.ridx[rr]]
    return out


def enum_two(P, mu, rho_code, keep_ties=True):
    """exact min over all pairs of a two-subunit pool (independent of upstream's search). Uses that every load is 0/1
    and every row has rhs 1: q(a, b) = c_a + c_b + sum_i f_i(u_ai + u_bi) with f_i(n) = upstream row_term."""
    ka, kb = P.subunits
    A, B = P.by_k[ka], P.by_k[kb]; m = len(P.R)
    UA = np.zeros((len(A), m)); UB = np.zeros((len(B), m))
    for t, j in enumerate(A):
        for i, v in P.load[j].items(): UA[t, i] = v
    for t, j in enumerate(B):
        for i, v in P.load[j].items(): UB[t, i] = v
    assert set(np.unique(UA)) <= {0, 1} and set(np.unique(UB)) <= {0, 1} and np.all(P.rhs == 1)
    f = np.array([[core.row_term(n, P.rhs[i], P.sense[i], mu[i], rho_code)[0] for n in (0, 1, 2)] for i in range(m)])
    r2 = np.array([[core.row_term(n, P.rhs[i], P.sense[i], mu[i], rho_code)[1] ** 2 for n in (0, 1, 2)] for i in range(m)])
    d1 = f[:, 1] - f[:, 0]; d2 = f[:, 2] - 2 * f[:, 1] + f[:, 0]
    e1 = r2[:, 1] - r2[:, 0]; e2 = r2[:, 2] - 2 * r2[:, 1] + r2[:, 0]
    ca = np.array([P.cols[j].cost for j in A]); cb = np.array([P.cols[j].cost for j in B])
    ga = ca + UA @ d1; gb = cb + UB @ d1; const = f[:, 0].sum()
    best = math.inf; arg = None; ties = []; chunk = 512
    for s in range(0, len(A), chunk):
        Q = const + ga[s:s + chunk, None] + gb[None, :] + (UA[s:s + chunk] * d2) @ UB.T
        v = Q.min()
        if v < best - 1e-9: best = v; ties = []
        if v <= best + 1e-9:
            ia, ib = np.nonzero(Q <= best + 1e-9)
            R = r2[:, 0].sum() + UA[s + ia] @ e1 + UB[ib] @ e1 + np.einsum("ti,ti->t", UA[s + ia] * e2, UB[ib])
            ties += [(A[s + a], B[b], float(rr)) for a, b, rr in zip(ia, ib, R)]
    ties = [t for t in ties if core.al_value(P, (t[0], t[1]), mu, rho_code) <= best + 1e-9]
    arg = min(ties, key=lambda t: t[2])
    check = core.al_value(P, (arg[0], arg[1]), mu, rho_code)        # upstream evaluation of the argmin
    assert abs(check - best) < 1e-7, (check, best)
    return dict(q=float(best), x=[P.cols[arg[0]].name, P.cols[arg[1]].name], minimizers=len(ties),
                minimizers_zero_residual=sum(1 for t in ties if t[2] < 1e-9), ties=[(a, b) for a, b, _ in ties])


def screen(mu, rho_code, fr_total, cap):
    """lower bound on the augmented value of any plan using a column of own delay > cap (see the docstring)."""
    if rho_code > 0: S = float(sum(min(m_, m_ * m_ / (2 * rho_code)) for m_ in mu if m_ > 0))   # b_i = 1
    else: S = float(mu.sum())
    return fr_total + cap + 1 - S, S


def main():
    inst = case04g(); fr = sum(free_run(inst, j) for j in inst.jobs)
    t0 = time.time()
    P_UB = build_problem(inst, max_delay=int(Z_IP - fr)); P_ref = build_problem(inst, max_delay=30)
    zU, _, muU = core.dw_lp(P_UB); zR, _, muR = core.dw_lp(P_ref)
    print(f"pools built + LPs {time.time() - t0:.1f}s; X_UB {len(P_UB.cols)} cols {len(P_UB.R)} rows z_LP={zU:g}; "
          f"X_ref {len(P_ref.cols)} cols {len(P_ref.R)} rows z_LP={zR:g}", flush=True)
    out = dict(instance="case04g", z_IP=Z_IP, free_run_total=fr,
               X_UB=dict(columns=len(P_UB.cols), rows=len(P_UB.R), z_LP=zU),
               X_ref=dict(columns=len(P_ref.cols), rows=len(P_ref.R), z_LP=zR), runs=[])
    for tag, mu_on_UB, mu_on_ref in (("mu = LP duals of X_UB", muU, extend_mu(P_UB, muU, P_ref)),
                                     ("mu = LP duals of X_ref", extend_mu(P_ref, muR, P_UB), muR)):
        L_UB, _ = core.lagrangian(P_UB, mu_on_UB); L_ref, _ = core.lagrangian(P_ref, mu_on_ref)
        # rho* from the full pool: the bound z_LR(mu) that SOP starts from must be the full-pool one
        rs = (Z_IP - L_ref) / 1.0
        blk = dict(mu=tag, nonzero_mu=int((mu_on_ref > 1e-12).sum()), sum_mu=float(mu_on_ref.sum()),
                   L_on_X_UB=L_UB, L_on_X_ref=L_ref, rho_star_paper=rs, rho_star_code=to_code(rs),
                   rho_star_paper_from_X_UB=(Z_IP - L_UB), points=[])
        print(f"\n[{tag}] L(X_UB)={L_UB:.6g} L(X_ref)={L_ref:.6g} rho*_paper(full)={rs:.6g} nonzero mu={blk['nonzero_mu']} "
              f"sum mu={blk['sum_mu']:.4g}", flush=True)
        for f in FRACS:
            rp = f * rs; rc = to_code(rp)
            t1 = time.time(); qU, selU, stU = core.cumulative_dp(P_UB, mu_on_UB, rc); tU = time.time() - t1
            eU = enum_two(P_UB, mu_on_UB, rc)
            t1 = time.time(); eR = enum_two(P_ref, mu_on_ref, rc); tR = time.time() - t1
            t1 = time.time(); qJ, selJ, stJ = core.joint_min(P_ref, mu_on_ref, rc, time_limit=JM_TL); tJ = time.time() - t1
            tail, S = screen(mu_on_ref, rc, fr, 30)
            exact_full = tail >= eR["q"] - 1e-9
            pt = dict(frac=f, rho_paper=rp, rho_code=rc,
                      q_X_UB_cumulative_dp=qU, q_X_UB_enum=eU["q"], secs_X_UB_dp=tU, states_X_UB=stU["states"],
                      x_X_UB=[P_UB.cols[j].name for j in selU],
                      q_X_ref_enum=eR["q"], x_X_ref=eR["x"], secs_X_ref_enum=tR,
                      minimizers_X_ref=eR["minimizers"], minimizers_zero_residual_X_ref=eR["minimizers_zero_residual"],
                      minimizers_X_UB=eU["minimizers"], minimizers_zero_residual_X_UB=eU["minimizers_zero_residual"],
                      q_X_ref_joint_min=qJ, joint_min_timed_out=stJ.get("timed_out", False), joint_min_nodes=stJ.get("nodes"),
                      secs_X_ref_joint_min=tJ, tail_lower_bound=tail, tail_S=S, q_full_equals_q_X_ref=exact_full,
                      q_full=eR["q"] if exact_full else None)
            blk["points"].append(pt)
            print(f"  {f:>4}rho*: rho_p={rp:.4g} rho_c={rc:.4g} | X_UB dp={qU:.6g} enum={eU['q']:.6g} | X_ref enum={eR['q']:.6g} "
                  f"joint_min={qJ:.6g}{' TIMED OUT' if stJ.get('timed_out') else ''} ({stJ.get('nodes')} nodes, {tJ:.1f}s) | "
                  f"tail>={tail:.4g} -> full={'%.6g' % eR['q'] if exact_full else 'NOT PROVEN'} | minimizers X_ref "
                  f"{eR['minimizers']} (r=0: {eR['minimizers_zero_residual']}), X_UB {eU['minimizers']} "
                  f"(r=0: {eU['minimizers_zero_residual']}) | x={eR['x']}", flush=True)
        out["runs"].append(blk)
    with open(os.path.join(HERE, "logs", "a1_fullpool.json"), "w") as fh:
        json.dump(out, fh, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))


if __name__ == "__main__":
    main()
