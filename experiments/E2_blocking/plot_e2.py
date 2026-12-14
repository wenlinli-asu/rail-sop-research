"""Figures for E2 (new; matplotlib, from requirements.txt). Reads only the CSV/JSON logs.

    python experiments/E2_blocking/plot_e2.py

    logs/fig_gap_closing.png       % of the LP gap closed vs rho/rho*, per benchmark, per method (valid LBs only)
    logs/fig_stage_states.png      upstream cumulative_dp: states per stage (log scale), per benchmark
    logs/fig_transition_<b>.png    the joint state along the optimal plan: one row per coupled row, one column per stage
"""
import csv, json, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

LOGS = Path(__file__).resolve().parent / "logs"
sys.path.insert(0, str(LOGS.parent)); sys.dont_write_bytecode = True
from e2_lib import load_internal
INT = load_internal()
NAMES = {"ex5x1": "Example 5, x1", "ex5x2": "Example 5, x2"}
SFX = ""
KEEP = {"SOP upstream cumulative_dp": "cumulative_dp", "SOP upstream joint_min (B&B)": "joint_min (B&B)",
        "SOP grouped two-level DP (upstream grouped_dp_ex5 logic)": "grouped DP",
        "z_AU value check: CPLEX MIQP (best bound)": "z_AU check: CPLEX MIQP (not SOP kernel)",
        "SOP merged-state DP: width 4 (upstream agg_ex5 logic)": "merged: width 4",
        "SOP merged-state DP: keep volume/capacity rows, merge forcing rows (upstream agg_ex5 logic)": "merged: keep volume rows",
        "SOP merged-state DP: sum by row kind (forcing, min-volume, each capacity row) (upstream agg_ex5 logic)": "merged: sum by row kind"}


def gap_closing():
    rows = list(csv.DictReader(open(LOGS / f"e2_curves{SFX}.csv")))
    benches = [b for b in NAMES if any(r["bench"] == b for r in rows)]
    fig, axes = plt.subplots(1, len(benches), figsize=(4.2 * len(benches), 3.6), sharey=True)
    axes = np.atleast_1d(axes)
    for ax, b in zip(axes, benches):
        for m, lab in KEEP.items():
            pts = sorted((float(r["rho_frac"]), float(r["closed_pct"])) for r in rows if r["bench"] == b and r["method"] == m)
            if pts:
                ax.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", ms=3, label=lab, lw=1.2)
        ax.plot([0, 1], [0, 100], color="0.7", lw=0.8, ls="--", label="rho/rho* line")
        ax.set_title(NAMES[b]); ax.set_xlabel("rho / rho*"); ax.grid(alpha=0.3)
    axes[0].set_ylabel("% of LP gap closed (valid LBs only)")
    axes[-1].legend(fontsize=7, loc="lower right")
    fig.tight_layout(); fig.savefig(LOGS / f"fig_gap_closing{SFX}.png", dpi=150)


def stage_states():
    fig, ax = plt.subplots(figsize=(6.5, 3.8))
    for b in NAMES:
        if b == "ex5x2": continue                      # same state counts as ex5x1
        p = LOGS / f"e2_{b}.json"
        if not p.exists(): continue
        R = json.loads(p.read_text())
        xs = [s["stage"] for s in R["stage_counts"] if s.get("states") is not None]
        ys = [s["states"] for s in R["stage_counts"] if s.get("states") is not None]
        ax.semilogy(xs, ys, marker="o", label=NAMES.get(b, b))
        miss = [s for s in R["stage_counts"] if s.get("states") is None]
        if miss:
            ax.semilogy([miss[0]["stage"]], [miss[0]["upper_estimate"]], marker="x", color="k", ls="none")
            ax.annotate("not run: <= estimate", (miss[0]["stage"], miss[0]["upper_estimate"]), fontsize=7)
    ax.set_xlabel("stage (subunit, in upstream order: flows, then yards)"); ax.set_ylabel("distinct joint states")
    ax.grid(alpha=0.3, which="both"); ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(LOGS / f"fig_stage_states{SFX}.png", dpi=150)


def transition(b):
    p = LOGS / f"e2_{b}.json"
    if not p.exists(): return
    R = json.loads(p.read_text()); T = R["trace_optimum"]
    names = sorted({k for t in T for k in t["state_nonzero"]} | {k for t in T for k in t["delta"]},
                   key=lambda s: (["f", "min", "handle", "link", "tracks"].index(s.split(":")[0]) if s.split(":")[0] in ["f", "min", "handle", "link", "tracks"] else 9, s))
    M = np.array([[t["state_nonzero"].get(n, 0.0) for t in T] for n in names])
    fig, ax = plt.subplots(figsize=(1.0 + 0.55 * len(T), 0.9 + 0.19 * len(names)))
    v = max(1.0, np.abs(M).max())
    ax.imshow(M, cmap="coolwarm", vmin=-v, vmax=v, aspect="auto")
    for i in range(M.shape[0]):
        for j in range(M.shape[1]):
            if abs(M[i, j]) > 1e-9: ax.text(j, i, f"{M[i, j]:g}", ha="center", va="center", fontsize=6)
    ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=6)
    ax.set_xticks(range(len(T))); ax.set_xticklabels([f"{t['subunit']}\n{t['column'].split(':', 1)[1]}" for t in T], fontsize=6, rotation=60, ha="right")
    ax.set_title(f"{NAMES.get(b, b)}: cumulative joint state along the optimal plan (units of {R['unit_cars']} cars)", fontsize=8)
    fig.tight_layout(); fig.savefig(LOGS / f"fig_transition_{b}.png", dpi=150)


if __name__ == "__main__":
    gap_closing(); stage_states(); transition("ex5x1")
    if INT:                                            # internal figures: different file names, never committed
        NAMES.update(INT.NAMES); SFX = INT.SUFFIX
        gap_closing(); stage_states()
        for b in INT.BENCHES: transition(b)
    print("figures written to", LOGS)
