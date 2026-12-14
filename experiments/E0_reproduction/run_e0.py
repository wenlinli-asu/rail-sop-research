"""E0: reproduce upstream examples through the upstream core (new runner; upstream code unchanged).

    python experiments/E0_reproduction/run_e0.py

Instances: sop/apps/single_track.build(), periodic.node_based(), periodic.path_based(), blocking4.build(mult=1.0)
and blocking4.build(mult=2.0) (Example 5 normal / double demand).
Writes logs/e0_results.json and prints a table. ρ is given in the paper's convention and converted (ρ_code = 2ρ_paper).
"""
import json, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from sop_lib import core, lp_and_ip, sop_point, fmt  # noqa: E402
from sop.apps import single_track, periodic, blocking4  # noqa: E402  (upstream)

FRACS = (0.0, 0.1, 0.25, 0.5, 1.0, 1.01)
DP_STATE_GUARD = 300_000        # skip the explicit cumulative DP when the product of column counts is above this


def run(name, P):
    t0 = time.time(); base = lp_and_ip(P)
    z, v, mu = base["z_lp"], base["v"], base["mu"]
    if mu is None: mu = np.zeros(len(P.R))
    L_mu, _ = core.lagrangian(P, mu)
    gap = v - z
    rho_star = gap / 1.0                     # δ = 1 (integer data)
    out = dict(instance=name, subunits=len(P.subunits), columns=len(P.cols), coupled_rows=len(P.R),
               E_rows=sum(1 for t, _ in P.R if t == "E"), H_caps=sum(1 for t, _ in P.R if t == "H"),
               z_LP=z, z_IP=v, exact_nodes=base["v_stats"].get("nodes"), exact_timed_out=base["v_stats"].get("timed_out"),
               L_at_LP_duals=L_mu, gap_pct_of_zIP=100 * gap / v if v else None,
               rho_star_paper=rho_star, rho_star_code=2 * rho_star, t_lp=base["t_lp"], t_ip=base["t_ip"], sweep=[])
    prod = 1
    for k in P.subunits: prod *= len(P.by_k[k])
    fr = FRACS if gap > 1e-9 else (0.0,)
    for f in fr:
        rp = f * rho_star
        out["sweep"].append(dict(frac=f, **sop_point(P, mu, rp, z, v, "joint_min")))
        if prod <= DP_STATE_GUARD and not P.Q0 and len(P.R):
            out["sweep"].append(dict(frac=f, **sop_point(P, mu, rp, z, v, "cumulative_dp")))
    out["dp_skipped"] = prod > DP_STATE_GUARD
    out["column_product"] = prod
    out["secs"] = time.time() - t0
    return out


def main():
    insts = [("single_track (3 stations, 4 trains)", single_track.build()),
             ("periodic node-based", periodic.node_based()),
             ("periodic path-based", periodic.path_based()),
             ("blocking4 / Example 5, normal demand", blocking4.build(mult=1.0)),
             ("blocking4 / Example 5, double demand", blocking4.build(mult=2.0))]
    res = []
    for name, P in insts:
        r = run(name, P); res.append(r)
        print(f"\n== {name}: |U|={r['subunits']} cols={r['columns']} rows={r['coupled_rows']} (E {r['E_rows']}, H {r['H_caps']})")
        print(f"   z_LP={fmt(r['z_LP'],10)} z_IP={fmt(r['z_IP'],10)} L(mu_LP)={fmt(r['L_at_LP_duals'],10)} "
              f"rho*_paper={fmt(r['rho_star_paper'],8)} rho*_code={fmt(r['rho_star_code'],8)} "
              f"t_LP={r['t_lp']:.2f}s t_IP={r['t_ip']:.2f}s exact nodes={r['exact_nodes']}")
        if r["dp_skipped"]: print(f"   explicit cumulative_dp skipped: product of column counts {r['column_product']:,}")
        for s in r["sweep"]:
            print(f"   {s['frac']:>5}·rho*  {s['method']:<14} via {s['via']:<33} q={fmt(s['q'],10):>14} "
                  f"closed={fmt(s['closed_pct'],5):>6}% cert={s['certificate']!s:<5} states/nodes={s['states_or_nodes']} {s['secs']:.2f}s")
    with open(os.path.join(HERE, "logs", "e0_results.json"), "w") as fh:
        json.dump(res, fh, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))


if __name__ == "__main__":
    main()
