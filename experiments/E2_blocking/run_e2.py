"""E2 (Milestone 2): rail blocking with Prof. Zhou's SOP framework, every method on each benchmark.

    python experiments/E2_blocking/run_e2.py [bench ...]       public benches: ex5x1 ex5x2 (default: all available)

Benchmarks
    ex5x1, ex5x2  Zhou's four-yard Example 5 (upstream sop/apps/blocking4.py, demand x1 / x2), unchanged.
Upstream data and code only (repo venv + requirements.txt; CPLEX optional: without it the CPLEX rows say "skipped").
Internal benchmarks are not part of this repository; e2_lib.load_internal() returns None here and they are not run.
Rows of the table say what every number is: valid LB, feasible UB, optimality proof, heuristic, or NOT a bound.
Writes logs/e2_<bench>.json.
"""
import csv, json, math, os, resource, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; EXP = HERE.parent; ROOT = EXP.parent
sys.path[:0] = [str(HERE), str(EXP), str(ROOT)]
sys.dont_write_bytecode = True
from e2_lib import (core, grouped_dp, merged_dp, merge_keys, stage_counts, cumdp_guarded, trace, cplex_milp, miqp_cplex,
                    Column, Problem, load_internal)
from sop_lib import to_code
from milp import build_highs, solve_highs
from sop.apps import blocking4                                   # upstream (read-only)

PUBLIC = ("ex5x1", "ex5x2")
INT = load_internal()                                            # None in the public repository

FRACS = (0.0, 0.1, 0.25, 0.5, 1.0, 1.01)
TL = 600
JM_TL = 300        # upstream joint_min time limit; a timed-out value is reported as NOT a bound
LOGS = Path(os.environ.get("E2_LOGS") or HERE / "logs"); LOGS.mkdir(parents=True, exist_ok=True)

def peak_mb():
    r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss; c = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return round(r / 2 ** 20, 1), round(c / 2 ** 20, 1)          # macOS: bytes


def ex5(mult):
    return blocking4.build(mult=mult)


def ex5_groups():
    return [["yard a", "kab", "kac", "kad"], ["yard b", "kbc", "kbd"], ["yard c", "kcd"]]


def subgradient(P, iters=300, ub=None):
    """classical LR: upstream lagrangian(P, mu) as the oracle, projected subgradient, Polyak step (same loop as E1)."""
    m = len(P.R); mu = np.zeros(m); best = (-math.inf, None, 0); t0 = time.time()
    for it in range(iters):
        L, arg = core.lagrangian(P, mu)
        if L > best[0] + 1e-12: best = (L, mu.copy(), it)
        g = P.usage(arg) - P.rhs
        g = np.where((mu <= 0) & (g < 0), 0.0, g)
        nn = float(g @ g)
        if nn < 1e-12: break
        step = max(ub - L, 1e-3) / nn
        mu = np.maximum(0.0, mu + step * g)
    return dict(LB=best[0], best_iter=best[2], iters=it + 1, secs=time.time() - t0)


def row_families(P):
    fam = {}
    for t, r in P.R:
        key = r.split(":")[0]
        fam[key] = fam.get(key, 0) + 1
    return fam


def lp_explain(P, lam, mu, top=25):
    names = [r[1] for r in P.R]
    frac = sorted(((P.cols[j].k, P.cols[j].name, round(x, 6)) for j, x in lam.items() if 1e-6 < x < 1 - 1e-6),
                  key=lambda t: (str(t[0]), -t[2]))
    n = sum(np.array([P.load[j].get(i, 0) for i in range(len(P.R))]) * x for j, x in lam.items())
    priced = sorted(((names[i], round(float(mu[i]), 4), round(float(n[i]), 4), float(P.rhs[i])) for i in range(len(P.R)) if mu[i] > 1e-9),
                    key=lambda t: -t[1])
    return dict(fractional_columns=frac, priced_rows=priced[:top], priced_rows_total=len(priced))


def run(bench):
    t_all = time.time()
    if bench.startswith("ex5"):
        mult = 1.0 if bench == "ex5x1" else 2.0
        P = ex5(mult); groups = ex5_groups(); label = f"Example 5 four-yard line, demand x{mult:g} (upstream blocking4)"
        meta = dict(UNIT=blocking4.UNIT)
    else:
        P, meta, groups, label = INT.build(bench)
    R = dict(bench=bench, label=label, problem=P.name, subunits=len(P.subunits),
             columns_per_subunit={str(k): len(v) for k, v in P.by_k.items()}, columns=len(P.cols), rows=len(P.R),
             row_families=row_families(P), unit_cars=meta.get("UNIT"),
             joint_choices=float(math.prod(len(v) for v in P.by_k.values())), rows_written=None if "hrows" not in meta else dict(
                 handling_rows_yards=meta["hrows"], segment_rows_links=meta["lrows"], block_routes={f"{a}->{b}": r for (a, b), r in meta["routes"].items()}))
    print(f"== {bench}: {label}; {len(P.subunits)} subunits, {len(P.cols)} columns, {len(P.R)} rows {R['row_families']}", flush=True)
    # LP
    t0 = time.time(); z, lam, mu = core.dw_lp(P); R["LP_dw"] = dict(z=z, secs=time.time() - t0)
    R["LP_highs"] = solve_highs(P, integer=False)
    R["LP_explained"] = lp_explain(P, lam, mu)
    # exact MILP on the DEGH form
    R["MILP_highs"] = solve_highs(P, integer=True, time_limit=TL)
    c = cplex_milp(build_highs(P, True), TL)
    R["MILP_cplex"] = dict(status=c["status"], obj=c["obj"], bound=c["bound"], secs=c["secs"])
    v = R["MILP_highs"]["obj"]; sel_names = R["MILP_highs"]["sel"]
    selIP = [next(j for j in range(len(P.cols)) if P.cols[j].name == nm) for nm in sel_names]
    R["MILP_highs_feasible_in_P"] = bool(P.feasible(selIP)) and abs(P.objective(selIP) - v) < 1e-6
    t0 = time.time(); vE, selE, stE = core.exact(P, time_limit=TL)
    R["upstream_exact"] = dict(v=vE, timed_out=bool(stE.get("timed_out")), nodes=stE.get("nodes"), secs=time.time() - t0)
    if bench not in PUBLIC:
        R.update(INT.extras(bench, P, sel_names, TL, cplex_milp))
    # classical LR
    L, argL = core.lagrangian(P, mu); R["LR_at_LP_duals"] = dict(LB=L)
    R["LR_subgradient"] = subgradient(P, 300, ub=v)
    gap = v - z; rs = (v - L) / 1.0
    R["threshold"] = dict(z_IP=v, L_mu=L, rho_star_paper=rs, rho_star_code=to_code(rs), delta="1 unit = %s cars" % meta.get("UNIT"))
    # the joint state, stage by stage (upstream cumulative_dp on prefix Problems), and along the optimum
    R["stage_counts"] = stage_counts(P, mu, 0.0, budget_s=120, max_states=1_500_000)
    R["trace_optimum"] = trace(P, selIP)
    full_dp_ok = all(s.get("states") is not None for s in R["stage_counts"])
    if not full_dp_ok:
        g = cumdp_guarded(P, mu, to_code(0.5 * rs), timeout_s=300)
        R["cumulative_dp_guarded_attempt"] = dict({k: g[k] for k in g if k != "sel"}, note2="state count does not depend on (mu, rho): one attempt decides")
    # SOP sweep
    sweep = []
    keys = merge_keys(P)
    fracs = FRACS if gap > 1e-6 else (0.0,)          # no LP gap: rho* = 0, every grid point is the same minimization
    R["sweep_note"] = None if gap > 1e-6 else "z_LP = z_IP: rho* = 0, so every point of the grid is rho = 0; run once"
    for f in fracs:
        rp = f * rs; rc = to_code(rp); row = dict(frac=f, rho_paper=rp, rho_code=rc)
        if full_dp_ok:
            t0 = time.time(); q, sel, st = core.cumulative_dp(P, mu, rc)
            row["cumulative_dp"] = dict(q=q, states=st["states"], secs=time.time() - t0, complete=True,
                                        zero_residual=bool(np.all(np.abs(P.residual(sel, mu, rc)) < 1e-9)),
                                        x=[P.cols[j].name for j in sel])
        else:
            row["cumulative_dp"] = dict(q=None, complete=False, note="not run to completion (see cumulative_dp_guarded_attempt)")
        t0 = time.time(); q, sel, st = core.joint_min(P, mu, rc, time_limit=JM_TL)
        row["joint_min"] = dict(q=q, nodes=st.get("nodes"), timed_out=bool(st.get("timed_out")), via="cumulative_dp" if st.get("dp") else "B&B",
                                secs=time.time() - t0, complete=not st.get("timed_out"),
                                zero_residual=bool(sel is not None and np.all(np.abs(P.residual(sel, mu, rc)) < 1e-9)))
        g = grouped_dp(P, mu, rc, groups, max_states=1_500_000); row["grouped_dp"] = g
        mq = miqp_cplex(P, mu, rc, TL); row["miqp_cplex"] = {k: mq[k] for k in mq if k != "sel"}
        row["miqp_cplex"]["zero_residual"] = bool(mq["sel"] is not None and np.all(np.abs(P.residual(mq["sel"], mu, rc)) < 1e-9))
        row["merged"] = {}
        for nm, key in keys:
            skip, cap = INT.merged_policy(bench, nm) if bench not in PUBLIC else (None, 3_000_000)
            if skip:
                row["merged"][nm] = dict(q=None, complete=False, note=skip); continue
            row["merged"][nm] = merged_dp(P, mu, rc, key, max_cells=cap)
        sweep.append(row)
        jm = row["joint_min"]; cd = row["cumulative_dp"]
        print(f"  {f:>4} rho*: rho_p={rp:.6g} rho_c={rc:.6g} | cumdp {cd.get('q')} | joint_min {jm['q']:.6g}"
              f"{' TIMED OUT' if jm['timed_out'] else ''} | grouped {g.get('q')} | miqp {mq['status']} {mq['value']} (bound {mq['bound']})"
              f" | merged " + ", ".join(f"{k[:12]}={(r.get('q') or float('nan')):.6g}" for k, r in row["merged"].items()), flush=True)
    R["sop_sweep"] = sweep
    R["peak_rss_mb_self_children"] = peak_mb(); R["secs_total"] = time.time() - t_all
    out = LOGS if bench in PUBLIC else INT.LOGS
    (out / f"e2_{bench}.json").write_text(json.dumps(R, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
    return R


def main():
    benches = sys.argv[1:] or list(PUBLIC) + list(INT.BENCHES if INT else ())
    for b in benches:
        if b not in PUBLIC and (INT is None or b not in INT.BENCHES):
            print(f"== {b}: skipped: not a public benchmark of this repository", flush=True); continue
        run(b)


if __name__ == "__main__":
    main()
