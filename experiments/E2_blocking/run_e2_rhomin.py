"""E2 add-on (new runner): rho_min = the least rho at which z_AU(rho, mu_LP) reaches z_IP, by bisection
(the manuscript reports rho_min = 26,157 < rho* = 42,492 for Example 5). z_AU: upstream cumulative_dp.
rho in the paper convention; the code gets 2 rho.

    python experiments/E2_blocking/run_e2_rhomin.py
"""
import json, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; EXP = HERE.parent; ROOT = EXP.parent
sys.path[:0] = [str(HERE), str(EXP), str(ROOT)]; sys.dont_write_bytecode = True
from e2_lib import core, miqp_cplex, load_internal
from sop_lib import to_code
from milp import solve_highs
from sop.apps import blocking4


def rho_min(P, use_dp, iters=30):
    z, _, mu = core.dw_lp(P); L, _ = core.lagrangian(P, mu); v = solve_highs(P, True, 600)["obj"]
    if v - z < 1e-6: return dict(z_LP=z, z_IP=v, note="no gap")
    rs = v - L
    q = (lambda rp: core.cumulative_dp(P, mu, to_code(rp))[0]) if use_dp else (lambda rp: miqp_cplex(P, mu, to_code(rp), 600)["bound"])
    lo, hi = 0.0, rs; t0 = time.time()
    for _ in range(iters):
        mid = (lo + hi) / 2
        if q(mid) >= v - 1e-6 * max(1.0, v): hi = mid
        else: lo = mid
    return dict(z_LP=z, L_mu=L, z_IP=v, rho_star_paper=rs, rho_min_paper=hi, rho_min_over_rho_star=hi / rs,
                bracket=[lo, hi], secs=time.time() - t0, how="upstream cumulative_dp" if use_dp else "CPLEX MIQP best bound")


def main():
    out = {}
    out["ex5x1"] = rho_min(blocking4.build(1.0), True)
    out["ex5x2"] = rho_min(blocking4.build(2.0), True)
    INT = load_internal(); name = "e2_rhomin.json"
    if INT:
        out.update(INT.rhomin_entries(rho_min)); name = f"e2_rhomin{INT.SUFFIX}.json"
    for k, v in out.items(): print(k, v, flush=True)
    (HERE / "logs" / name).write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
