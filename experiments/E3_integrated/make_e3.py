"""E3 results: labelled CSV and figures, read from logs/e3_<bench>.json only (matplotlib).

    python experiments/E3_integrated/make_e3.py
Writes results/e3_results.csv and results/figures/e3_*.png (and the same CSV under experiments/E3_integrated/logs/).
"""
import csv, json, sys
from pathlib import Path
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent; ROOT = HERE.parent.parent
sys.path[:0] = [str(ROOT)]
sys.dont_write_bytecode = True
from adapters import integrated as I

LOGS = HERE / "logs"; RES = ROOT / "results"; FIG = RES / "figures"; FIG.mkdir(parents=True, exist_ok=True)
B = {b: json.loads((LOGS / f"e3_{b}.json").read_text()) for b in ("I1", "I2") if (LOGS / f"e3_{b}.json").exists()}


def rows_for(b, R):
    out = []; z = R["LP_dw"]["z"]; v = R["MILP_highs"]["obj"]; gap = v - z
    pc = lambda q: None if (q is None or gap <= 1e-9) else round(100 * (q - z) / gap, 2)
    add = lambda method, value, label, rho=None, secs=None, states=None, note="": out.append(
        dict(bench=b, method=method, rho_over_rho_star=rho, value=value, label=label, pct_gap_closed=pc(value) if label.startswith("valid LB") else None,
             secs=secs, states_or_nodes=states, note=note))
    add("LP (upstream dw_lp)", z, "valid LB", secs=R["LP_dw"]["secs"])
    add("MILP, HiGHS", v, "feasible UB + optimality proof", secs=R["MILP_highs"]["secs"], states=R["MILP_highs"].get("nodes"))
    c = R["MILP_cplex"]; add("MILP, CPLEX CLI (optional)", c.get("obj"), "feasible UB + optimality proof" if "optimal" in str(c.get("status")) else str(c.get("status")), secs=c.get("secs"))
    e = R["upstream_exact"]; add("upstream exact (B&B)", e["v"], "NOT a bound (timed out)" if e["timed_out"] else "optimal", secs=e["secs"], states=e["nodes"])
    if "enumeration" in R: add("enumeration of every plan", R["enumeration"]["v"], "optimal", secs=R["enumeration"]["secs"], states=R["enumeration"]["plans"])
    add("classical LR at the LP duals", R["LR_at_LP_duals"]["LB"], "valid LB")
    add("classical LR, subgradient 300 it", R["LR_subgradient"]["LB"], "valid LB", secs=R["LR_subgradient"]["secs"])
    for k, s in R["sequential"].items():
        if isinstance(s, dict): add(f"sequential / heuristic: {k}", s.get("total"), s["label"], note=str(s.get("plan") or s.get("trains") or s.get("sequence") or s.get("path") or ""))
    a = R["one_at_a_time_block_coordinate"]
    add("block-coordinate augmented optimization heuristic (upstream core.one_at_a_time) at rho*; not ADMM", a["value"], "heuristic estimate", note=f"plan feasible {a['feasible']}, objective {a['objective']}")
    for row in R.get("sop_sweep", []):
        f = row["frac"]
        cd = row["cumulative_dp"]
        if cd.get("complete"): add("SOP upstream cumulative_dp", cd["q"], "valid LB" + ("; LB = UB optimality proof" if abs(cd["q"] - v) < 1e-6 * max(1, v) else ""), f, cd["secs"], cd["states"],
                                   note=f"returned minimizer r = 0: {cd['zero_residual']}")
        else: add("SOP upstream cumulative_dp", None, "not complete", f, note=cd.get("note", ""))
        jm = row["joint_min"]; add("SOP upstream joint_min", jm["q"], "NOT a bound (timed out)" if jm["timed_out"] else "valid LB", f, jm["secs"], jm["nodes"],
                                   note=f"via {jm['via']}; returned minimizer r = 0: {jm['zero_residual']}")
        g = row["grouped_dp"]; add("SOP grouped two-level DP", g.get("q"), "valid LB" if g.get("complete") else "not complete", f, g.get("secs"), g.get("inner"), note=g.get("note", ""))
        mq = row["miqp_cplex"]; add("z_AU value check: CPLEX MIQP best bound (not the SOP kernel)", mq.get("bound"),
                                    "valid LB" if mq.get("complete") else str(mq.get("status")), f, mq.get("secs"))
        for nm, m in row["merged"].items():
            add(f"SOP merged state: {nm}", m.get("q"), "valid LB" if m.get("complete") else "not complete", f, m.get("secs"), m.get("cells"))
        if "partial_quadratic" in row:
            p = row["partial_quadratic"]; h = [x for x in p["history"] if "q_S" in x]
            add("SOP partial-quadratic bound (upstream cumulative_dp, quadratic on a row subset)", p["best_valid_LB"],
                "valid LB" + (" (= z_AU exactly)" if p["exact"] else ""), f, sum(x["secs"] for x in h) if h else None,
                max((x["states"] for x in h), default=None), note=f"rows with quadratic: {h[-1]['S'] if h else 0}")
    if "rho_min" in R: add("rho_min / rho* (bisection)", R["rho_min"]["ratio"], "ratio", note=R["rho_min"]["how"])
    return out


def main():
    allrows = [r for b, R in B.items() for r in rows_for(b, R)]
    for p in (RES / "e3_results.csv", LOGS / "e3_results.csv"):
        with open(p, "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(allrows[0])); w.writeheader(); w.writerows(allrows)
    # gap closing curves
    fig, axes = plt.subplots(1, len(B), figsize=(5.2 * len(B), 3.8), squeeze=False)
    for ax, (b, R) in zip(axes[0], B.items()):
        z = R["LP_dw"]["z"]; v = R["MILP_highs"]["obj"]
        for meth, key, mk in (("cumulative_dp", "cumulative_dp", "o-"), ("joint_min", "joint_min", "s--"), ("grouped DP", "grouped_dp", "^:"),
                              ("CPLEX MIQP (value check)", "miqp_cplex", "x-")):
            xs, ys = [], []
            for row in R["sop_sweep"]:
                d = row[key]; q = d.get("bound") if key == "miqp_cplex" else d.get("q")
                ok = d.get("complete") and not d.get("timed_out")
                if q is not None and ok: xs.append(row["frac"]); ys.append(100 * (q - z) / (v - z))
            if xs: ax.plot(xs, ys, mk, label=meth, ms=5)
        pq = [(row["frac"], row["partial_quadratic"]["best_valid_LB"]) for row in R["sop_sweep"] if row.get("partial_quadratic", {}).get("best_valid_LB") is not None]
        if pq: ax.plot([a for a, _ in pq], [100 * (q - z) / (v - z) for _, q in pq], "d-.", label="partial-quadratic LB")
        ax.axhline(100, color="0.6", lw=0.8); ax.set_xlabel("rho / rho*"); ax.set_ylabel("% of LP gap closed")
        ax.set_title(f"{b}: z_LP {z:,.2f}, z_IP {v:,.2f}", fontsize=9); ax.legend(fontsize=7); ax.grid(alpha=0.3)
    fig.tight_layout(); fig.savefig(FIG / "e3_gap_closing.png", dpi=150); plt.close(fig)
    # cross-layer joint state along the optimum (I1): rows by family x subunit stage
    if "I1" in B:
        R = B["I1"]; tr = R["trace_optimum"]; rows = sorted({r for t in tr for r in t["state_nonzero"]} | {r for t in tr for r in t["delta"]},
                                                          key=lambda r: (["f", "min", "handle", "link", "sv", "tf", "cell"].index(r.split(":")[0]), r))
        M = np.array([[t["state_nonzero"].get(r, 0.0) for t in tr] for r in rows])
        fig, ax = plt.subplots(figsize=(8.5, 0.16 * len(rows) + 1.6))
        lim = max(1, np.abs(M).max()); im = ax.imshow(M, aspect="auto", cmap="RdBu_r", vmin=-lim, vmax=lim)
        ax.set_yticks(range(len(rows))); ax.set_yticklabels(rows, fontsize=5.5)
        ax.set_xticks(range(len(tr))); ax.set_xticklabels([f"{t['subunit']}\n{t['column'].split(':', 1)[1][:14]}" for t in tr], fontsize=5.5, rotation=60, ha="right")
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                if M[i, j]: ax.text(j, i, f"{M[i, j]:g}", ha="center", va="center", fontsize=4.5)
        ax.set_title("I1: cumulative joint state along the integrated optimum (row usage after each subunit; rows by family)", fontsize=8)
        fig.colorbar(im, ax=ax, fraction=0.02); fig.tight_layout(); fig.savefig(FIG / "e3_joint_state_I1.png", dpi=170); plt.close(fig)
        # time-space diagram of the integrated optimum, blocks on trains
        sel = R["MILP_highs"]["sel"]; pos = I.B4.POS
        fig, ax = plt.subplots(figsize=(8, 4))
        colors = plt.cm.tab10.colors
        for n, name in enumerate(x for x in sel if x.startswith("train") and not x.endswith("not run")):
            b = (name.split()[1].split(":")[0][0], name.split()[1].split(":")[0][1]); dep = int(name.split("dep ")[1][:2])
            t = dep; ys = [pos[b[0]]]; ts = [t]
            for g in I.sections_of(b): t += I.RUN[g]; ts.append(t); ys.append(pos[g[1]])
            cars = [s.split(":")[0] for s in sel if ":" in s and not s.startswith(("train", "a:", "b:", "c:")) and I.bname(b) in s.split(":")[1].split("@")[0].split("+")]
            for day in (0, 24):
                ax.plot([x + day for x in ts], ys, "-o", color=colors[n], ms=3, lw=2, label=f"train {I.bname(b)} (block {I.bname(b)}; ODs {', '.join(cars)})" if day == 0 else None)
        ax.set_yticks(list(pos.values())); ax.set_yticklabels([f"yard {k} ({v} mi)" for k, v in pos.items()])
        ax.set_xlabel("hour (cyclic day, two days shown)"); ax.set_xlim(0, 48); ax.grid(alpha=0.3); ax.legend(fontsize=7, loc="lower right")
        ax.set_title(f"I1 integrated optimum ({R['MILP_highs']['obj']:,.0f}): block trains on the single-track sections", fontsize=9)
        fig.tight_layout(); fig.savefig(FIG / "e3_time_space_I1.png", dpi=150); plt.close(fig)
    if "I2" in B:
        fig, axes = plt.subplots(1, 2, figsize=(9, 3.6))
        N = np.arange(29); axes[0].plot(N, [I.W(x) for x in N], "k-"); axes[0].set_xlabel("trains N at the section"); axes[0].set_ylabel("wait W(N), train-h")
        for (yA, yB), mk in (((0, 0), "o"), ((1, 0), "s"), ((0, 1), "^"), ((1, 1), "D")):
            n = I.N_A * yA + I.N_B * yB; axes[0].plot(n, I.W(n), mk, label=f"plan {yA}{yB}")
        axes[0].legend(fontsize=7); axes[0].grid(alpha=0.3); axes[0].set_title("I2: the section's report W(N)", fontsize=9)
        R = B["I2"]; lam = R["LP_explained"]["fractional_columns"]
        axes[1].bar(range(len(lam)), [x for _, _, x in lam]); axes[1].set_xticks(range(len(lam))); axes[1].set_xticklabels([n for _, n, _ in lam], fontsize=7, rotation=30)
        axes[1].set_title(f"I2: fractional LP columns (z_LP {R['LP_dw']['z']:.2f} < z_IP {R['MILP_highs']['obj']:.0f})", fontsize=9)
        fig.tight_layout(); fig.savefig(FIG / "e3_I2_section.png", dpi=150); plt.close(fig)
    (RES / "e3_tables.md").write_text(tables())
    print(f"wrote {len(allrows)} rows to results/e3_results.csv and figures e3_*.png")


def tables():
    f2 = lambda x: "—" if x is None else (f"{x:,.2f}" if abs(x) >= 100 else f"{x:.4g}")
    L = []
    for b, R in B.items():
        z = R["LP_dw"]["z"]; v = R["MILP_highs"]["obj"]; pc = lambda q: f"{100 * (q - z) / (v - z):.1f}%"
        L += [f"### {b}", "", "| Method | Value | Label |", "|---|---|---|",
              f"| LP (upstream `dw_lp`) | {f2(z)} | valid LB |",
              f"| classical LR at the LP duals | {f2(R['LR_at_LP_duals']['LB'])} | valid LB |",
              f"| classical LR, 300 subgradient steps | {f2(R['LR_subgradient']['LB'])} | valid LB |",
              f"| MILP (HiGHS; CPLEX; upstream `exact`) | {f2(v)} | feasible UB + optimality proof |"]
        for k, s in R["sequential"].items():
            if isinstance(s, dict): L.append(f"| sequential: {k} | {f2(s.get('total'))} | {s['label']} |")
        a = R["one_at_a_time_block_coordinate"]
        L.append(f"| block-coordinate augmented optimization heuristic (upstream `one_at_a_time`, not ADMM) at ρ* | {f2(a['value'])} | heuristic estimate (plan feasible: {a['feasible']}, cost {f2(a['objective'])}) |")
        L += ["", "| ρ/ρ* | cumulative_dp | joint_min (300 s) | grouped DP | merged state: best finished (variants finished) | CPLEX MIQP check | partial-quadratic | % closed |",
              "|---|---|---|---|---|---|---|---|"]
        for row in R["sop_sweep"]:
            cd = row["cumulative_dp"]; jm = row["joint_min"]; g = row["grouped_dp"]; mq = row["miqp_cplex"]
            ms = [m.get("q") for m in row["merged"].values() if m.get("complete")]
            pq = row.get("partial_quadratic", {}).get("best_valid_LB")
            best = g.get("q") if g.get("complete") else (cd.get("q") if cd.get("complete") else None)
            L.append(f"| {row['frac']} | {f2(cd['q']) if cd.get('complete') else 'not complete'} | {f2(jm['q'])}{' (NOT a bound, timed out)' if jm['timed_out'] else ''} | "
                     f"{f2(g.get('q')) if g.get('complete') else 'not complete'} | {(f2(max(ms)) + f' ({len(ms)} of {len(row["merged"])})') if ms else '—'} | "
                     f"{f2(mq.get('bound')) if mq.get('complete') else mq.get('status')} | {f2(pq)} | {pc(best) if best is not None else '—'} |")
        if R.get("rho_min"): L.append(f"\nρ_min/ρ* = {R['rho_min']['ratio']:.4f} (bisection, 20 steps, by {R['rho_min']['how']}).")
        L.append("")
        mins = R.get("minimizers", {})
        for f, m in mins.items():
            pl = m.get("plans") or m.get("minimizers") or []
            L.append(f"- ρ = {f}ρ*: z_AU = {f2(m.get('z_AU'))}; {len(pl)} minimizer(s), complete: {m.get('complete')}; "
                     f"r = 0 for all: {all(p.get('residual_zero', p.get('feasible')) for p in pl) if pl else '—'} ({m.get('how')})")
        L.append("")
    L += integration_md() + transitions_md()
    return "\n".join(L)


def integration_md():
    L = ["### Integration benefit (separate from SOP gap closing)", "",
         "| | best sequential (feasible UB) | integrated optimum z_IP | integration benefit = (seq − z_IP)/seq | LP gap closed by SOP at 1.0ρ* |",
         "|---|---|---|---|---|"]
    for b, R in B.items():
        seq = min(s["total"] for s in R["sequential"].values() if isinstance(s, dict) and s.get("total") is not None
                  and s.get("label", "").startswith("feasible UB") and not str(s.get("label")).startswith("feasible UB (stops"))
        v = R["MILP_highs"]["obj"]; z = R["LP_dw"]["z"]
        q = next(r["grouped_dp"]["q"] for r in R["sop_sweep"] if r["frac"] == 1.0)
        L.append(f"| {b} | {seq:,.2f} | {v:,.2f} | {100 * (seq - v) / seq:.2f}% | {100 * (q - z) / (v - z):.1f}% |")
    L += ["", "Best sequential = the better of blocking-first and timetable-first (the single-move search of I2 is a different, "
          "integrated heuristic and is not counted as sequential).", ""]
    return L


def transitions_md():
    p = LOGS / "e3_states.json"
    if not p.exists(): return []
    S = json.loads(p.read_text()); L = []
    s2 = S["I2"]
    L += ["### I2: the full cumulative joint state, stage by stage", "",
          f"Order {', '.join(s2['order'])}; state = the load of the request row R2:s (μ = {s2['mu']['R2:s']:g}). States per stage: "
          f"{[s['states'] for s in s2['stages']]} (upstream cumulative_dp on prefix problems: {s2['upstream_stage_counts']}).", ""]
    for s in s2["stages"][:2]:
        L.append(f"- after {s['subunit']}: " + "; ".join(f"R2 = {t['state']['R2:s']:g} (cost {t['cost']:g}: {', '.join(t['plan'])})" for t in s["table"]))
    last = s2["stages"][2]
    L.append(f"- after {last['subunit']}: {last['states']} states, R2 = " + ", ".join(f"{t['state']['R2:s']:g}" for t in last["table"]))
    for f, d in s2["final"].items():
        L.append(f"- final charge at {f}ρ*: min over states of cost + row_term(R2) = {d['z_AU']:g} (upstream cumulative_dp = "
                 f"{d['upstream_cumulative_dp']:g}), reached at " + "; ".join(
                     f"R2 = {t['state']['R2:s']:g} ({', '.join(t['plan'])}, cost {t['cost']:g}, {'feasible' if t['state']['R2:s'] == 0 else 'infeasible'})"
                     for t in d["minimizing_states"]))
    g = S["I1_grouped"]
    L += ["", "### I1: grouped two-level DP, stage by stage (at ρ*)", "",
          f"{len(g['cross_rows'])} cross-group rows stay in the outer state; every other row is settled (charged) when its group's menu is built.", "",
          "| group | inner states after each subunit | rows settled inside | menu size | outer states after the group |", "|---|---|---|---|---|"]
    for d in g["groups_detail"]:
        L.append(f"| {d['group'][0]} + {len(d['group']) - 1} | " + ", ".join(f"{x['subunit']}: {x['states']:,}" for x in d["inner_states_per_subunit"]) +
                 f" | {len(d['rows_settled_inside'])} | {d['menu_size']:,} | {d['outer_states_after_group']:,} |")
    L += ["", f"z_AU at ρ* = {g['z_AU_at_rho_star']:,.2f} (e2_lib.grouped_dp: {g['e2_lib_grouped_dp']:,.2f}).", ""]
    return L


if __name__ == "__main__":
    main()
