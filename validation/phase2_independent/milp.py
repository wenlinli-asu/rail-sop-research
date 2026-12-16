"""Compact time-indexed MILP (no paths). d[i,k,t]=1 if train i starts its k-th section at minute t.
  sum_t d[i,k,t] = 1;  start k+1 by t needs start k by t-run:  D[i,k+1,t] <= D[i,k,t-run]  (D = cumulative sums)
  section s, minute m: sum_i sum_{t in (m-run-clear, m]} d[i,k(s),t] <= 1
  standing at a station during minute m: D[i,k,m-run] - D[i,k+1,m], summed over trains <= places
  optional: arrival / departure windows <= 1 (Types I and II).
Solved by HiGHS through highspy; also written as .lp for CPLEX if CPLEX_BIN is set."""
import os, re, subprocess, sys, tempfile
import highspy
from model import *


def build(I, relax=False):
    h = highspy.Highs(); h.setOptionValue("output_flag", False); inf = highspy.kHighsInf
    tr = list(I.trains()); r = I.trains(); R = I.run; B = R + I.clear; T = I.T; v = {}
    for i in tr:
        for k in range(3):
            lo, hi = r[i] + k * R, T - (3 - k) * R
            if I.max_dep is not None and k == 0: hi = min(hi, r[i] + I.max_dep)
            for t in range(lo, hi + 1, I.step):
                c = (t + R - r[i] - 3 * R) if k == 2 else 0
                v[i, k, t] = h.getNumCol(); h.addVar(0, 1); h.changeColCost(v[i, k, t], c)
                if not relax: h.changeColIntegrality(v[i, k, t], highspy.HighsVarType.kInteger)
    def row(lo, hi, terms):
        d = {}
        for j, a in terms: d[j] = d.get(j, 0) + a
        d = {j: a for j, a in d.items() if a}
        if d or lo > 0: h.addRow(lo, hi, len(d), list(d), [float(x) for x in d.values()])
    cum = lambda i, k, t, a: [(v[i, k, q], a) for q in range(r[i], t + 1) if (i, k, q) in v]
    win = lambda i, k, a, b: [(v[i, k, q], 1) for q in range(a, b + 1) if (i, k, q) in v]
    for i in tr:
        for k in range(3): row(1, 1, win(i, k, 0, T))
        for k in (0, 1):
            for t in range(0, T + 1): row(-inf, 0, cum(i, k + 1, t, 1) + cum(i, k, t - R, -1))
            if I.max_dwell is not None:
                for t in range(0, T + 1): row(0, inf, cum(i, k + 1, t + R + I.max_dwell, 1) + cum(i, k, t, -1))
    for s in SECTIONS:
        for m in range(T + B): row(-inf, 1, [q for i in tr for q in win(i, route(i).index(s), m - B + 1, m)])
    for st in STATIONS:
        for m in range(T + 1):
            row(-inf, I.cap()[st], [q for i in tr for k in [stops(i).index(st)] for q in cum(i, k, m - R, 1) + cum(i, k + 1, m, -1)])
            if I.g_arr: row(-inf, 1, [q for i in tr for q in win(i, stops(i).index(st), m - R - I.g_arr + 1, m - R)])
            if I.g_dep: row(-inf, 1, [q for i in tr for q in win(i, stops(i).index(st) + 1, m - I.g_dep + 1, m)])
    return h, v


def solve(I, relax=False, log=None):
    h, v = build(I, relax)
    if log: h.setOptionValue("output_flag", True); h.setOptionValue("log_to_console", False); h.setOptionValue("log_file", log)
    h.run(); st = h.modelStatusToString(h.getModelStatus()); info = h.getInfo()
    out = dict(status=st, z=None, bound=None, nodes=getattr(info, "mip_node_count", None), cols=h.getNumCol(), rows=h.getNumRow())
    if st == "Optimal":
        x = h.getSolution().col_value; out["z"] = info.objective_function_value
        out["bound"] = info.mip_dual_bound if not relax else info.objective_function_value
        if not relax: out["schedule"] = {i: [t for (a, k, t), j in v.items() if a == i and x[j] > .5] for i in I.trains()}
    return out


def cplex(I, log):
    exe = os.environ.get("CPLEX_BIN")
    if not exe: return "skipped (CPLEX_BIN not set)"
    h, _ = build(I)
    with tempfile.TemporaryDirectory() as d:
        h.writeModel(f"{d}/m.lp")
        cmd = "set logfile *\nset threads 1\nread m.lp\noptimize\ndisplay solution objective\nquit\n"
        o = subprocess.run([exe], input=cmd, capture_output=True, text=True, cwd=d).stdout
    open(log, "w").write(o)
    if re.search(r"infeasible", o, re.I) and not re.search(r"Objective =", o): return None
    g = re.findall(r"Objective\s*=\s*([-+0-9.eE]+)", o); return float(g[-1]) if g else "unparsed"


if __name__ == "__main__":
    for k, I in CASES.items():
        lp = solve(I, relax=True); r = solve(I, log=f"logs/milp_{k}.log"); c = cplex(I, f"logs/cplex_{k}.log")
        print(f"{k:13s} LP={lp['z']} MILP={r['z']} bound={r['bound']} nodes={r['nodes']} {r['status']:10s} CPLEX={c} size={r['rows']}x{r['cols']}", flush=True)
