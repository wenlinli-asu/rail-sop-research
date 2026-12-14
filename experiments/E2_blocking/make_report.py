"""E2 report builder (new): reads logs/e2_<bench>.json and logs/e2_relax.json, writes
    logs/e2_results.csv      one row per (bench, method, rho point) with its label
    logs/e2_tables.md        per bench: statistics, LP explanation, method table, sweep table, transitions
    logs/e2_relax.md         B6 table
    logs/e2_curves.csv       gap-closing data for plot_e2.py
Labels: "valid LB", "feasible UB", "optimality proof (LB = UB)", "heuristic estimate", "NOT a bound (timed out)",
"quoted (not rerun)". Column `source` separates the upstream SOP kernel (cumulative_dp, joint_min, and the grouped and
merged-state DPs adapted from upstream scripts) from the CPLEX MIQP z_AU value, an independent numerical check.

    python experiments/E2_blocking/make_report.py
Public outputs cover the public benchmarks only. If the optional local module for internal benchmarks is present, a
second, internal set is written under different file names (never part of the repository).
"""
import csv, json, math
from pathlib import Path

LOGS = Path(__file__).resolve().parent / "logs"
PUBLIC = ["ex5x1", "ex5x2"]
import sys
sys.path.insert(0, str(LOGS.parent)); sys.dont_write_bytecode = True
from e2_lib import load_internal
INT = load_internal()
EPS = 1e-6


def f(x, nd=2):
    if x is None: return "—"
    if isinstance(x, bool): return "yes" if x else "no"
    if isinstance(x, (int, float)):
        if isinstance(x, float) and math.isnan(x): return "nan"
        return f"{x:,.{nd}f}" if abs(x) >= 100 else f"{x:.4g}"
    return str(x)


def closed(lb, z, v):
    return None if lb is None or v - z < EPS else 100 * (lb - z) / (v - z)


def source(method):
    if method.startswith("SOP"): return "upstream SOP kernel" if "upstream cumulative_dp" in method or "joint_min" in method else "SOP DP adapted from upstream scripts"
    if method.startswith("z_AU value check"): return "independent numerical check of z_AU (CPLEX MIQP), not the SOP kernel"
    if "LR" in method: return "classical Lagrangian relaxation"
    if method.startswith("LP"): return "LP relaxation"
    return "exact MILP / B&B" if "MILP" in method or "exact" in method else "other"


def bench_rows(R):
    z = R["LP_dw"]["z"]; v = R["MILP_highs"]["obj"]; th = R["threshold"]; rows = []
    def add(method, rho=None, value=None, kind="", secs=None, states=None, note="", zr=None, lbub=None):
        rows.append(dict(bench=R["bench"], method=method, rho_frac=None if rho is None else rho["frac"],
                         rho_paper=None if rho is None else rho["rho_paper"], rho_code=None if rho is None else rho["rho_code"],
                         value=value, label=kind, closed_pct=closed(value, z, v) if kind.startswith(("valid LB", "optimality")) else None,
                         secs=secs, states_or_nodes=states, lb_equals_ub_proof=lbub, minimizer_zero_residual=zr, source=source(method), note=note))
    add("LP (upstream dw_lp)", value=z, kind="valid LB", secs=R["LP_dw"]["secs"])
    add("LP (HiGHS)", value=R["LP_highs"]["obj"], kind="valid LB", secs=R["LP_highs"]["secs"])
    m = R["MILP_highs"]; add("MILP DEGH form, HiGHS", value=m["obj"], kind="feasible UB + optimality proof" if m["status"] == "Optimal" else "feasible UB",
                             secs=m["secs"], states=m["nodes"], note=f"dual bound {m['bound']}")
    c = R["MILP_cplex"]; add("MILP DEGH form, CPLEX 22.2 CLI", value=c["obj"], kind="feasible UB + optimality proof" if c["status"] and "optimal" in c["status"] else "feasible UB",
                             secs=c["secs"], note=f"{c['status']}; bound {c['bound']}")
    e = R["upstream_exact"]; add("upstream exact (B&B, hard rows)", value=e["v"], kind="NOT a bound (timed out; feasible UB only)" if e["timed_out"] else "feasible UB + optimality proof",
                                 secs=e["secs"], states=e["nodes"])
    if INT: INT.report_rows(R, add, f)
    add("classical LR at LP duals (upstream lagrangian)", value=R["LR_at_LP_duals"]["LB"], kind="valid LB")
    s = R["LR_subgradient"]; add(f"classical LR, subgradient {s['iters']} it (Polyak, upstream lagrangian oracle)", value=s["LB"], kind="valid LB", secs=s["secs"])
    for sw in R["sop_sweep"]:
        rho = dict(frac=sw["frac"], rho_paper=sw["rho_paper"], rho_code=sw["rho_code"])
        proof = lambda q: q is not None and q >= v - EPS * max(1, abs(v))
        cd = sw["cumulative_dp"]
        if cd.get("complete"):
            add("SOP upstream cumulative_dp", rho, cd["q"], "valid LB", cd["secs"], cd["states"], zr=cd["zero_residual"], lbub=proof(cd["q"]))
        else:
            add("SOP upstream cumulative_dp", rho, None, "not run to completion", note=cd.get("note", ""))
        jm = sw["joint_min"]
        add(f"SOP upstream joint_min ({jm['via']})", rho, jm["q"] if not jm["timed_out"] else None,
            "valid LB" if not jm["timed_out"] else "NOT a bound (timed out)", jm["secs"], jm["nodes"],
            zr=jm["zero_residual"] if not jm["timed_out"] else None, lbub=proof(jm["q"]) if not jm["timed_out"] else None,
            note="" if not jm["timed_out"] else f"timed-out incumbent {jm['q']}")
        g = sw["grouped_dp"]
        add("SOP grouped two-level DP (upstream grouped_dp_ex5 logic)", rho, g["q"], "valid LB" if g["complete"] else "not run to completion",
            g["secs"], f"inner {g['inner']}, outer {g['outer']}", note=g.get("note", ""), lbub=proof(g["q"]) if g["complete"] else None)
        mq = sw["miqp_cplex"]
        add("z_AU value check: CPLEX MIQP (best bound)", rho, mq["bound"], "valid LB" if mq["bound"] == mq["bound"] else "no bound",
            mq["secs"], note=f"{mq['status']}; incumbent {mq['value']}; upstream al_value of CPLEX plan {mq['upstream_al_value']}",
            zr=mq.get("zero_residual"), lbub=proof(mq["bound"]))
        for nm, r in sw["merged"].items():
            add(f"SOP merged-state DP: {nm} (upstream agg_ex5 logic)", rho, r.get("q"), "valid LB" if r.get("complete") else "not run to completion",
                r.get("secs"), r.get("cells"), note=r.get("note", "") + (f"; back-tracked plan cost {r.get('plan_cost')}, r=0: {r.get('plan_zero_residual')}" if r.get("complete") else ""),
                lbub=proof(r.get("q")) if r.get("complete") else None, zr=r.get("certificate"))
    return rows


def md_bench(R, rows):
    z = R["LP_dw"]["z"]; v = R["MILP_highs"]["obj"]; th = R["threshold"]
    L = [f"## {R['bench']}: {R['label']}", ""]
    L.append(f"- Problem: {R['problem']}; {R['subunits']} subunits, {R['columns']} columns, {R['rows']} coupled rows "
             f"{R['row_families']}; volume unit = {R['unit_cars']} cars (delta = 1 unit); joint choices (product of column counts) = {R['joint_choices']:.3g}.")
    L.append(f"- Columns per subunit: {R['columns_per_subunit']}")
    if R.get("rows_written"):
        rw = R["rows_written"]; L.append(f"- Capacity rows written (only those that can bind): handling at yards {rw['handling_rows_yards']}, segment rows on links {rw['segment_rows_links']}.")
    L.append(f"- z_LP = {f(z)}, z_IP = {f(v)}, LP gap = {f(v - z)} ({100 * (v - z) / v:.2f}% of z_IP); L(mu_LP) = {f(th['L_mu'])}; "
             f"rho*_paper = {f(th['rho_star_paper'])}, rho*_code = {f(th['rho_star_code'])}.")
    if R.get("sweep_note"): L.append(f"- {R['sweep_note']}.")
    ex = R["LP_explained"]
    L.append(f"- LP fractional columns: " + "; ".join(f"{k} {nm} = {x:g}" for k, nm, x in ex["fractional_columns"]) if ex["fractional_columns"] else "- LP solution is integral.")
    L.append(f"- Rows priced by the LP (mu > 0; name, mu, LP usage, rhs), top {len(ex['priced_rows'])} of {ex['priced_rows_total']}: " +
             "; ".join(f"{a} ({f(b)}, {f(c)}, {f(d)})" for a, b, c, d in ex["priced_rows"]))
    L += ["", "| Method | rho/rho* | value | label | % gap closed | LB = UB proof | returned minimizer r = 0 | s | states / nodes | note |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        L.append("| " + " | ".join([r["method"], f(r["rho_frac"]), f(r["value"]), r["label"], f(r["closed_pct"], 1),
                                    f(r["lb_equals_ub_proof"]), f(r["minimizer_zero_residual"]), f(r["secs"], 3),
                                    f(r["states_or_nodes"]), r["note"]]) + " |")
    L += ["", "Upstream cumulative_dp, states per stage (empty start = 1):", "",
          "| stage | subunit | new states | cumulative |", "|---|---|---|---|"]
    for s in R["stage_counts"]:
        L.append(f"| {s['stage']} | {s['subunit']} | {f(s.get('states'))} | {f(s.get('cumulative'))}{'' if s.get('states') is not None else ' (not run: estimated <= ' + f(s.get('upper_estimate')) + ')'} |")
    if R.get("cumulative_dp_guarded_attempt"):
        g = R["cumulative_dp_guarded_attempt"]; L.append(f"\nFull upstream cumulative_dp attempt: {g}")
    L += ["", "Joint state along the optimal plan (upstream cumulative_dp order; units of cars/UNIT; forcing rows: +1 per flow that "
          "uses the block, -1 per user when the yard builds it; min rows: -cars of each user, +tier when built; handle / link: +cars):", "",
          "| step | subunit | column | cost | contribution (delta) | state after (nonzero rows) |", "|---|---|---|---|---|---|"]
    for i, t in enumerate(R["trace_optimum"]):
        L.append(f"| {i + 1} | {t['subunit']} | {t['column']} | {f(float(t['cost']))} | " +
                 ", ".join(f"{k} {v:+g}" for k, v in t["delta"].items()) + " | " +
                 ", ".join(f"{k}={v:g}" for k, v in t["state_nonzero"].items()) + " |")
    return "\n".join(L)


def relax_md(rows):
    L = ["## B6: relaxation-structure study", "",
         "| bench | variant | group | columns | rows | z_LP | z_IP | rho*_paper | z_AU 0.1 rho* (% closed) | z_AU 0.5 rho* | z_AU 1.01 rho* | how | DP states |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        pts = {p["frac"]: p for p in r["points"]}
        cell = lambda fr: "no gap" if "q" not in pts.get(fr, {}) else f"{f(pts[fr]['q'])} ({f(pts[fr]['closed_pct'], 1)}%)"
        how = next((p.get("how") for p in r["points"] if "how" in p), "—")
        L.append(f"| {r['bench']} | {r['variant']} | {r['group']} | {r['columns']} | {r['rows']} | {f(r['z_LP'])} | {f(r['z_IP'])} | "
                 f"{f(r['rho_star_paper'])} | {cell(0.1)} | {cell(0.5)} | {cell(1.01)} | {how} | {f(r.get('dp_states_total'))} |")
    return "\n".join(L)


def main(benches=PUBLIC, sfx="", src=None):
    allrows, md, curves = [], [], []
    for b in benches:
        p = (src or LOGS) / f"e2_{b}.json"
        if not p.exists(): continue
        R = json.loads(p.read_text()); rows = bench_rows(R); allrows += rows; md.append(md_bench(R, rows))
        for r in rows:
            if r["rho_frac"] is not None and r["closed_pct"] is not None:
                curves.append(dict(bench=b, method=r["method"], rho_frac=r["rho_frac"], closed_pct=r["closed_pct"]))
    keys = list(allrows[0].keys())
    with open(LOGS / f"e2_results{sfx}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=keys); w.writeheader(); w.writerows(allrows)
    with open(LOGS / f"e2_curves{sfx}.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["bench", "method", "rho_frac", "closed_pct"]); w.writeheader(); w.writerows(curves)
    (LOGS / f"e2_tables{sfx}.md").write_text("\n\n".join(md) + "\n")
    p = LOGS / f"e2_relax{sfx}.json"
    if p.exists():
        (LOGS / f"e2_relax{sfx}.md").write_text(relax_md(json.loads(p.read_text())) + "\n")
    print(f"{len(allrows)} rows -> e2_results{sfx}.csv, e2_tables{sfx}.md, e2_curves{sfx}.csv")


if __name__ == "__main__":
    main()
    if INT:
        main(PUBLIC + list(INT.BENCHES), INT.SUFFIX, None)
