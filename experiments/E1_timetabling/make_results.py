"""Results CSV and figures for Milestone 1 (new; reads logs only, solves nothing).

    python experiments/E1_timetabling/make_results.py        # needs matplotlib for the figures (optional)

Writes results/e1_results.csv (every number with a label) and results/figures/*.png.
"""
import csv, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
LOG = os.path.join(HERE, "logs"); RES = os.path.join(ROOT, "results"); FIG = os.path.join(RES, "figures")


def rows_of(R, group):
    v = R["MILP_highs_ref"]["obj"]; z = R["LP_by_delay_cap"]["30"]["z_LP"] if "30" in R["LP_by_delay_cap"] else R["LP_by_delay_cap"][30]["z_LP"]
    gap = v - z; pc = lambda lb: "" if gap < 1e-9 or lb is None else round(100 * (lb - z) / gap, 2)
    out = [(group, R["instance"], "LP (upstream dw_lp, X_ref)", "", z, "valid LB", pc(z)),
           (group, R["instance"], "MILP path, HiGHS (X_ref)", "", v, "feasible UB + optimality proof", "")]
    c = R["MILP_cplex_ref"]
    if c and c.get("obj") is not None:
        out.append((group, R["instance"], "MILP path, CPLEX CLI (X_ref) [optional solver]", "", c["obj"], "feasible UB + optimality proof", ""))
    out.append((group, R["instance"], "MILP compact big-M, HiGHS", "", R["MILP_compact_highs"]["obj"], "feasible UB + optimality proof", ""))
    out.append((group, R["instance"], "enumeration of all pairs (X_UB)", "", R["enumeration_XUB"]["v"], "optimal (exhaustive)", ""))
    out.append((group, R["instance"], "classical LR at LP duals", "", R["LR_upstream_at_LP_duals"]["LB"], "valid LB", pc(R["LR_upstream_at_LP_duals"]["LB"])))
    out.append((group, R["instance"], "classical LR, subgradient 300 it", "", R["LR_upstream_subgradient"]["LB"], "valid LB", pc(R["LR_upstream_subgradient"]["LB"])))
    o = R.get("LR_old_idp_lab")
    if o: out.append((group, R["instance"], "[legacy] old prototype LR, 300 it", "", o["LB"], "valid LB (legacy, not reproducible from this repo)", pc(o["LB"])))
    for s in R["sop_sweep"]:
        lab = "valid LB" if s["complete"] else "NOT a bound (timed out)"
        if s["complete"] and gap > 1e-9 and abs(s["LB"] - v) < 1e-9: lab = "valid LB = z_IP (LB = UB optimality proof)"
        out.append((group, R["instance"], f"SOP {s['method']}", s["frac"], s["LB"] if s["complete"] else "", lab, pc(s["LB"]) if s["complete"] else ""))
    return out


def main():
    E1 = json.load(open(os.path.join(LOG, "e1_results.json"))); OP = json.load(open(os.path.join(LOG, "e1_opposing.json")))
    os.makedirs(FIG, exist_ok=True)
    rows = [r for R in E1 for r in rows_of(R, "same direction")] + [r for R in OP for r in rows_of(R, "opposing (A4)")]
    with open(os.path.join(RES, "e1_results.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["group", "instance", "method", "rho_over_rho_star", "value", "label", "pct_LP_gap_closed"]); w.writerows(rows)
    a1 = json.load(open(os.path.join(LOG, "a1_fullpool.json")))
    with open(os.path.join(RES, "a1_full_pool.csv"), "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["mu", "rho_over_rho_star", "z_AU_X_UB", "z_AU_X_ref", "tail_lower_bound", "z_AU_full_pool"])
        for blk in a1["runs"]:
            for p in blk["points"]:
                w.writerow([blk["mu"], p["frac"], p["q_X_UB_cumulative_dp"], p["q_X_ref_enum"], p["tail_lower_bound"], p["q_full"]])
    print(f"wrote {len(rows)} rows to results/e1_results.csv and results/a1_full_pool.csv")
    try:
        import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
    except ImportError:
        print("matplotlib not installed: figures skipped"); return
    # gap-closing curve (% of the LP gap closed; classical LR at the LP duals = 0%)
    fig, a = plt.subplots(figsize=(5.6, 3.6))
    for R, title, c in ((E1[1], "case04g (same direction)", "tab:blue"), (OP[1], "case04og (opposing, sensitivity)", "tab:green")):
        for meth, mk in (("cumulative_dp", "o-"), ("joint_min", "x--")):
            pts = [(s["frac"], s["closed_pct"]) for s in R["sop_sweep"] if s["method"] == meth and s["complete"]]
            a.plot([p[0] for p in pts], [p[1] for p in pts], mk, color=c, label=f"{title}: SOP {meth}", ms=6)
    a.plot([0, 1], [0, 100], ":", color="gray", lw=1, label="rho/rho* line")
    a.axhline(0, color="k", lw=0.8)
    a.set_xlabel("rho / rho*   (rho*_paper = (z_IP - L(mu_LP)) / delta^2)"); a.set_ylabel("% of LP gap closed (valid LB)")
    a.set_title("SOP lower bound vs rho (classical LR at LP duals = 0%)", fontsize=10); a.grid(alpha=.3); a.legend(fontsize=7)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "e1_gap_closing.png"), dpi=150); plt.close(fig)
    # space-time diagram: LP half-plans vs the optimal integer timetable (case04g)
    ex = json.load(open(os.path.join(LOG, "case04g_explain.json")))
    H = E1[1]["headway"]; dur = {"A": [3, 5, 5], "B": [5, 2, 3]}
    def draw(a, plans, title):
        for nm, wgt, col, ls in plans:
            tid, s = nm.split(":s="); starts = eval(s)
            t = [starts[0]]; y = [0]
            for i, st in enumerate(starts):
                t += [st, st + dur[tid][i]]; y += [i, i + 1]
                a.add_patch(plt.Rectangle((st + dur[tid][i], i), H, 1, color=col, alpha=0.12 * wgt * 2, lw=0))
            a.plot(t[1:], y[1:], ls, color=col, lw=2, alpha=0.5 + 0.5 * (wgt == 1), label=f"{nm} (weight {wgt:g})")
        a.set_yticks([0.5, 1.5, 2.5]); a.set_yticklabels(["cell 1", "cell 2", "cell 3"]); a.set_ylim(0, 3)
        a.set_xlim(0, 24); a.set_xlabel("minute"); a.set_title(title, fontsize=10); a.grid(alpha=.3); a.legend(fontsize=7, loc="lower right")
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
    cols = {"A": "tab:blue", "B": "tab:orange"}
    draw(ax[0], [(nm, x, cols[nm[0]], "-" if i % 2 == 0 else "--") for i, (nm, c, x) in enumerate(ex["lp_columns"])],
         f"LP solution, z_LP = {ex['z_LP']:g}: two half-plans per train")
    draw(ax[1], [(nm, 1.0, cols[nm[0]], "-") for nm in ex["best_feasible"]], "optimal timetable, z_IP = 31 (B first, A waits 8 min)")
    fig.text(0.5, -0.02, "line = position of the train's head in the chain of cells; shaded = headway H = 3 min after leaving a cell",
             ha="center", fontsize=8)
    fig.tight_layout(); fig.savefig(os.path.join(FIG, "e1_space_time_case04g.png"), dpi=150, bbox_inches="tight"); plt.close(fig)
    print("figures written to results/figures/")


if __name__ == "__main__":
    main()
