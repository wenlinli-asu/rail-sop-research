"""E2 / B6: relaxation-structure study. For each variant: what it changes (formulation strength, relaxation
structure, or the original problem), z_LP, L(mu), z_IP, and z_AU at 0.1 / 0.5 / 1.01 rho* (rho* of that variant).

    python experiments/E2_blocking/run_e2_relax.py

z_AU: upstream cumulative_dp (Example 5). Internal benchmarks, if the local module is present, use the CPLEX MIQP value
where the DP does not fit (its best bound is the reported LB; a value check, not the SOP kernel). Bounds are compared only inside group "same integer set" (same original integer problem);
group "relaxation" variants are different integer problems: their numbers are listed with their own z_IP.
"""
import json, math, sys, time
from pathlib import Path
import numpy as np
HERE = Path(__file__).resolve().parent; EXP = HERE.parent; ROOT = EXP.parent
sys.path[:0] = [str(HERE), str(EXP), str(ROOT)]; sys.dont_write_bytecode = True
from e2_lib import core, grouped_dp, miqp_cplex, stage_counts, Column, Problem, with_rows, load_internal
from sop_lib import to_code
from milp import solve_highs
from sop.apps import blocking4

FR = (0.1, 0.5, 1.01)
SAME = "same integer set"; RELAX = "relaxation (different integer problem)"


def ex5_variants():
    base = blocking4.build(1.0)
    def tracks_row():
        """yard columns: any subset of outbound blocks (blocking4.TRACKS raised for this call only), C2 as a row."""
        old = dict(blocking4.TRACKS)
        try:
            blocking4.TRACKS.update({y: 99 for y in old}); P = blocking4.build(1.0)
        finally:
            blocking4.TRACKS.clear(); blocking4.TRACKS.update(old)
        cols = []
        for c in P.cols:
            e = c.e
            if str(c.k).startswith("yard "):
                nb = 0 if c.name.endswith(":none") else len(c.name.split(":")[1].split("+"))
                if nb: e = e + ((f"tracks:{c.k[5:]}", nb),)
            cols.append(Column(c.k, c.cost, e=e, name=c.name))
        rows = dict(P.rows); rows.update({f"tracks:{y}": ("<=", old[y]) for y in old})
        return Problem(P.name + " [C2 as rows]", cols, rows=rows)
    def tracks_off():
        old = dict(blocking4.TRACKS)
        try:
            blocking4.TRACKS.update({y: 99 for y in old}); return blocking4.build(1.0)
        finally:
            blocking4.TRACKS.clear(); blocking4.TRACKS.update(old)
    return [
        ("base (paper: C2 in yard columns, disaggregated forcing, C3 at b, C5 on b-c)", SAME, base),
        ("forcing aggregated per block", SAME, with_rows(base, rename_row=lambda r: "f:*:" + r.split(":")[2] if r.startswith("f:") else r)),
        ("C2 as coupling rows (yard columns = any subset)", SAME, tracks_row()),
        ("C3 handling relaxed", RELAX, with_rows(base, keep_row=lambda r: not r.startswith("handle:"))),
        ("C2 tracks relaxed", RELAX, tracks_off()),
        ("C3 and C2 relaxed", RELAX, with_rows(tracks_off(), keep_row=lambda r: not r.startswith("handle:"))),
        ("C5 segment relaxed", RELAX, with_rows(base, keep_row=lambda r: not r.startswith("link:"))),
    ]


def zau(P, mu, rc, use_dp):
    if use_dp:
        t0 = time.time(); q, sel, st = core.cumulative_dp(P, mu, rc)
        return dict(q=q, how="upstream cumulative_dp", states=st["states"], secs=time.time() - t0, valid_lb=True)
    r = miqp_cplex(P, mu, rc, 600)
    return dict(q=r["bound"], incumbent=r["value"], how="CPLEX MIQP best bound", status=r["status"], secs=r["secs"],
                valid_lb=bool(r["bound"] == r["bound"]))


def study(tag, variants, use_dp, groups=None):
    out = []
    for name, grp, P in variants:
        t0 = time.time(); z, lam, mu = core.dw_lp(P); L, _ = core.lagrangian(P, mu)
        ip = solve_highs(P, True, 600); v = ip["obj"]
        rs = (v - L) / 1.0
        row = dict(bench=tag, variant=name, group=grp, subunits=len(P.subunits), columns=len(P.cols), rows=len(P.R),
                   z_LP=z, L_mu=L, z_IP=v, ip_status=ip["status"], ip_bound=ip["bound"], rho_star_paper=rs, points=[])
        if use_dp:
            sc = stage_counts(P, mu, 0.0, budget_s=60, max_states=3_000_000)
            row["dp_states_total"] = sc[-1].get("cumulative") if sc[-1].get("states") is not None else None
        for f in FR:
            if rs <= 1e-9: row["points"].append(dict(frac=f, note="no gap")); continue
            rc = to_code(f * rs); r = zau(P, mu, rc, use_dp)
            r.update(frac=f, rho_paper=f * rs, rho_code=rc, closed_pct=100 * (r["q"] - z) / (v - z) if v - z > 1e-9 else None)
            if groups is not None and grp == SAME and use_dp:
                g = grouped_dp(P, mu, rc, groups); r["grouped_q"] = g["q"]; r["grouped_states"] = (g["inner"], g["outer"])
            row["points"].append(r)
        row["secs"] = time.time() - t0
        print(f"[{tag}] {name}: cols {len(P.cols)} rows {len(P.R)} | z_LP {z:,.2f} L {L:,.2f} z_IP {v:,.2f} ({ip['status']}) | " +
              " | ".join(f"{p['frac']}: {p.get('q', float('nan')):,.2f} ({p.get('closed_pct') or 0:.1f}%)" for p in row["points"] if "q" in p),
              flush=True)
        out.append(row)
    return out


def main():
    res = []
    res += study("ex5x1", ex5_variants(), True, groups=[["yard a", "kab", "kac", "kad"], ["yard b", "kbc", "kbd"], ["yard c", "kcd"]])
    INT = load_internal()
    name = "e2_relax.json"
    if INT:
        res += INT.relax_studies(study, SAME, RELAX); name = f"e2_relax{INT.SUFFIX}.json"
    (HERE / "logs" / name).write_text(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
