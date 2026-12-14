"""Condensed per-benchmark tables, read from logs/e2_<bench>.json (no solving).
    python experiments/E2_blocking/condense.py > experiments/E2_blocking/logs/e2_condensed.md
"""
import json, sys
from pathlib import Path
LOG = Path(__file__).resolve().parent / "logs"
sys.path.insert(0, str(LOG.parent)); sys.dont_write_bytecode = True
from e2_lib import load_internal
INT = load_internal()
SHORT = {"exact (every state)": "exact", "keep volume/capacity rows, merge forcing rows": "keep vol/cap", "sum by row kind (forcing, min-volume, each capacity row)": "sum by kind", "merge all (one cell per stage)": "merge all"}
f = lambda v: "—" if v is None else f"{v:,.2f}".rstrip("0").rstrip(".")

def pct(q, zl, zi):
    return "" if q is None or zi - zl < 1e-9 else f" ({abs(100 * (q - zl) / (zi - zl)):.1f}%)" if abs(q - zl) < 1e-6 else f" ({100 * (q - zl) / (zi - zl):.1f}%)"

for b in sys.argv[1:] or ["ex5x1", "ex5x2"]:
    p = LOG / f"e2_{b}.json"
    if not p.exists(): print(f"\n### {b}: not run\n"); continue
    R = json.loads(p.read_text()); zl = R["LP_dw"]["z"]; zi = R["threshold"]["z_IP"]
    print(f"\n### {b}: {R['label']}\n")
    print(f"z_LP = {f(zl)}, z_IP = {f(zi)} (feasible UB + optimality proof: HiGHS and CPLEX), rho*_paper = {f(R['threshold']['rho_star_paper'])}; "
          f"classical LR at LP duals = {f(R['LR_at_LP_duals']['LB'])}, subgradient 300 it = {f(R['LR_subgradient']['LB'])} (valid LB); "
          f"{INT.condensed_line(R, f) if INT else ''}peak RSS (MB, self/children) = {R['peak_rss_mb_self_children']}\n")
    mk = None
    for s in R["sop_sweep"]:
        if s.get("merged"): mk = list(s["merged"]); break
    hdr = ["rho/rho*", "rho_paper", "cumulative_dp", "joint_min", "grouped DP", "z_AU check: CPLEX MIQP (bound), not the SOP kernel"] + [f"merged: {SHORT.get(k, k)}" for k in (mk or [])]
    print("| " + " | ".join(hdr) + " |"); print("|" + "---|" * len(hdr))
    for s in R["sop_sweep"]:
        c = s.get("cumulative_dp") or {}; j = s.get("joint_min") or {}; g = s.get("grouped_dp") or {}; m = s.get("miqp_cplex") or {}
        def cell(d, key="q", extra=""):
            if not d: return "—"
            if not d.get("complete", True): return f"not complete{(' (incumbent ' + f(d.get(key)) + ', NOT a bound)') if d.get(key) is not None else ''}"
            return f(d.get(key)) + pct(d.get(key), zl, zi) + extra
        row = [str(s["frac"]), f(s["rho_paper"]),
               cell(c, extra=f", {c.get('states'):,} st" if c.get("states") else ""),
               cell(j, extra=f", {j.get('nodes'):,} nodes" if j.get("nodes") is not None else ""),
               cell(g, extra=f", {g.get('inner')}/{g.get('outer')} st" if g.get("inner") else ""),
               cell(m, key="bound")]
        for k in (mk or []):
            d = (s.get("merged") or {}).get(k)
            row.append(cell(d, extra=f", {d.get('cells'):,} cells" if d and d.get("cells") else ""))
        print("| " + " | ".join(row) + " |")
