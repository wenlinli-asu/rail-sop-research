"""New code: the path (column) MILP / LP of an upstream Problem with HiGHS (highspy, the default), and optionally with
CPLEX through its command-line interface (write MPS, `cplex -c "read m.mps" "optimize" "write m.sol" "quit"`).
CPLEX is optional: set CPLEX_BIN to the `cplex` executable (or put `cplex` on PATH); otherwise the CPLEX check is
skipped and reported as "skipped: CPLEX not found". CPLEX runs in a temporary directory, so cplex.log stays out of the tree.

The model is exactly upstream's X with hard rows:  min c'x  s.t. sum_{j in k} x_j = 1 (each train), H x <= u (each
cell-minute), x in {0,1} (MILP) or [0,1] (LP). Only rows with a capacity are written (the same R as upstream).
"""
import math, os, re, shutil, subprocess, sys, tempfile, time
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np
import highspy

sys.dont_write_bytecode = True


def cplex_bin():
    b = os.environ.get("CPLEX_BIN") or shutil.which("cplex")
    return b if b and os.path.isfile(b) and os.access(b, os.X_OK) else None


def build_highs(P, integer=True):
    h = highspy.Highs(); h.setOptionValue("output_flag", False); h.setOptionValue("threads", 1)
    h.setOptionValue("random_seed", 0)
    inf = highspy.kHighsInf
    n = len(P.cols)
    for j, c in enumerate(P.cols):
        h.addVar(0.0, 1.0); h.changeColCost(j, c.cost)
        if integer: h.changeColIntegrality(j, highspy.HighsVarType.kInteger)
    for k in P.subunits:
        idx = P.by_k[k]; h.addRow(1.0, 1.0, len(idx), np.array(idx, dtype=np.int32), np.ones(len(idx)))
    rows = {}
    for j in range(n):
        for i, v in P.load[j].items(): rows.setdefault(i, []).append((j, v))
    for i in range(len(P.R)):
        ent = rows.get(i, [])
        lo = P.rhs[i] if P.sense[i] == "=" else -inf
        h.addRow(lo, float(P.rhs[i]), len(ent), np.array([e[0] for e in ent], dtype=np.int32),
                 np.array([e[1] for e in ent], float))
    return h


def solve_highs(P, integer=True, time_limit=600):
    h = build_highs(P, integer); h.setOptionValue("time_limit", float(time_limit))
    t0 = time.time(); h.run(); secs = time.time() - t0
    st = h.modelStatusToString(h.getModelStatus()); info = h.getInfo()
    x = np.array(h.getSolution().col_value)
    obj = info.objective_function_value
    bound = info.mip_dual_bound if integer else obj
    sel = [j for j in range(len(P.cols)) if x[j] > 0.5] if integer else None
    return dict(status=st, obj=obj, bound=bound, secs=secs, sel=[P.cols[j].name for j in sel] if sel else None,
                nodes=info.mip_node_count if integer else None)


def solve_cplex(P, time_limit=600):
    """optional cross-check: the same path MILP, written as MPS by HiGHS and solved by the CPLEX CLI."""
    exe = cplex_bin()
    if exe is None: return dict(status="skipped: CPLEX not found (set CPLEX_BIN)")
    h = build_highs(P, True)
    work = Path(tempfile.mkdtemp(prefix="cplex_")); h.writeModel(str(work / "m.mps"))
    cmd = [exe, "-c", f"read {work / 'm.mps'}", f"set timelimit {time_limit}", "set threads 1",
           "set mip tolerances mipgap 0", "set mip tolerances absmipgap 1e-6", "optimize", f"write {work / 'm.sol'}", "quit"]
    t0 = time.time(); log = subprocess.run(cmd, capture_output=True, text=True, cwd=work).stdout; secs = time.time() - t0
    if not (work / "m.sol").exists():
        shutil.rmtree(work, ignore_errors=True); return dict(status="no solution", secs=secs)
    root = ET.parse(work / "m.sol").getroot(); head = root.find("header").attrib
    vals = {v.attrib["name"]: float(v.attrib["value"]) for v in root.find("variables")}
    st = head.get("solutionStatusString", "?"); obj = float(head["objectiveValue"])
    if "optimal" in st and "tolerance" not in st: bnd = obj
    else:
        mm = re.findall(r"best bound =\s*([-0-9.e+]+)", log); bnd = float(mm[-1]) if mm else float("nan")
    lp = h.getLp(); names = list(lp.col_names_) if lp.col_names_ else [f"c{j}" for j in range(lp.num_col_)]
    sel = [P.cols[j].name for j, nm in enumerate(names) if vals.get(nm, vals.get(f"c{j}", 0.0)) > 0.5]
    shutil.rmtree(work, ignore_errors=True)
    return dict(status=st, obj=obj, bound=bnd, secs=secs, sel=sel)


def solve_compact(inst, time_limit=600):
    """Pool-free check of z_IP (new code): start times s[k,i] (continuous), chain rows, and for every pair of trains
    on a common cell one order binary y with big-M disjunction (e_a + H <= s_b) or (e_b + H <= s_a). With integer
    data and y fixed the rows are difference constraints, so the optimum is integral. Waiting off the cell is free."""
    H = inst.effective_headway_min
    h = highspy.Highs(); h.setOptionValue("output_flag", False); h.setOptionValue("threads", 1)
    inf = highspy.kHighsInf
    var = {}; n = 0
    M = sum(t.duration_min for j in inst.jobs for t in j.tasks) + max(j.release_min for j in inst.jobs) + 10 * (H + 1) * len(inst.jobs)
    for job in inst.jobs:
        for i, t in enumerate(job.tasks):
            h.addVar(job.release_min, inf); var[(job.train_id, i)] = n
            h.changeColCost(n, 1.0 if i == len(job.tasks) - 1 else 0.0); n += 1
        for i in range(len(job.tasks) - 1):
            a, b = var[(job.train_id, i)], var[(job.train_id, i + 1)]
            h.addRow(job.tasks[i].duration_min, inf, 2, np.array([b, a], dtype=np.int32), np.array([1.0, -1.0]))
    jobs = list(inst.jobs)
    for p in range(len(jobs)):
        for q in range(p + 1, len(jobs)):
            for i, ti in enumerate(jobs[p].tasks):
                for j, tj in enumerate(jobs[q].tasks):
                    if ti.resource_id != tj.resource_id: continue
                    y = n; h.addVar(0.0, 1.0); h.changeColIntegrality(y, highspy.HighsVarType.kInteger); n += 1
                    sa, sb = var[(jobs[p].train_id, i)], var[(jobs[q].train_id, j)]
                    # y=1: a first:  sb - sa - M y >= da + H - M   ;  y=0: b first: sa - sb + M y >= db + H
                    h.addRow(ti.duration_min + H - M, inf, 3, np.array([sb, sa, y], dtype=np.int32), np.array([1.0, -1.0, -M]))
                    h.addRow(tj.duration_min + H, inf, 3, np.array([sa, sb, y], dtype=np.int32), np.array([1.0, -1.0, M]))
    const = sum(j.tasks[-1].duration_min - j.release_min for j in inst.jobs)
    h.setOptionValue("time_limit", float(time_limit))
    t0 = time.time(); h.run(); secs = time.time() - t0
    info = h.getInfo(); x = np.array(h.getSolution().col_value)
    starts = {job.train_id: tuple(round(x[var[(job.train_id, i)]]) for i in range(len(job.tasks))) for job in inst.jobs}
    return dict(status=h.modelStatusToString(h.getModelStatus()), obj=info.objective_function_value + const,
                bound=info.mip_dual_bound + const, secs=secs, starts=starts, big_M=M)
