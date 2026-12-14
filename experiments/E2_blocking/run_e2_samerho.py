"""E2 / B6 add-on (new runner): formulations of the SAME integer problem compared at the SAME absolute rho_paper
(the base formulation's 0.1, 0.25, 0.5, 1.0 rho*), each at its own LP duals. Disaggregated vs aggregated forcing, and
C2 inside the yard columns vs C2 as coupling rows.

    python experiments/E2_blocking/run_e2_samerho.py
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; EXP = HERE.parent; ROOT = EXP.parent
sys.path[:0] = [str(HERE), str(EXP), str(ROOT)]; sys.dont_write_bytecode = True
from e2_lib import core, miqp_cplex, load_internal
from sop_lib import to_code
from run_e2_relax import ex5_variants, SAME, RELAX


def run(tag, variants, use_dp, v):
    base = variants[0][2]; z0, _, mu0 = core.dw_lp(base); L0, _ = core.lagrangian(base, mu0); rs = v - L0
    out = []
    for name, grp, P in variants:
        if grp != SAME: continue
        z, _, mu = core.dw_lp(P)
        row = dict(bench=tag, variant=name, z_LP=z, points=[])
        for f in (0.1, 0.25, 0.5, 1.0):
            rc = to_code(f * rs)
            q = core.cumulative_dp(P, mu, rc)[0] if use_dp else miqp_cplex(P, mu, rc, 600)["bound"]
            row["points"].append(dict(rho_paper=f * rs, frac_of_base_rho_star=f, z_AU=q, closed_pct_of_base_gap=100 * (q - z0) / (v - z0)))
        print(tag, name, f"z_LP={z:,.2f}", " | ".join(f"{p['frac_of_base_rho_star']}: {p['z_AU']:,.2f}" for p in row["points"]), flush=True)
        out.append(row)
    return out


def main():
    res = run("ex5x1", ex5_variants(), True, 556000.0)
    INT = load_internal(); name = "e2_samerho.json"
    if INT:
        res += INT.samerho_entries(run, SAME, RELAX); name = f"e2_samerho{INT.SUFFIX}.json"
    (HERE / "logs" / name).write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
