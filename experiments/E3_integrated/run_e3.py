"""E3 (Milestone 3): integrated blocking + train service + timetable with Prof. Zhou's SOP framework.

    python experiments/E3_integrated/run_e3.py [I1] [I2]          (default: both; I1 about 30-45 min, I2 seconds)

Tier: standalone (upstream blocking4 data + our adapter adapters/integrated.py; CPLEX optional via CPLEX_BIN).
Benchmarks (adapters/integrated.py says where every parameter comes from):
    I1  Example 5 four-yard line (upstream blocking4 x1) with block trains on cells, two departure slots per day.
    I2  Two blocks at one bottleneck (paper Section 7.2).
Labels: valid LB / feasible UB / optimality proof / heuristic estimate / NOT a bound (timed out).
Writes logs/e3_<bench>.json after every part.
"""
import itertools, json, math, os, resource, sys, time
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; EXP = HERE.parent; ROOT = EXP.parent
sys.path[:0] = [str(HERE), str(EXP / "E2_blocking"), str(EXP), str(ROOT)]
sys.dont_write_bytecode = True
from e2_lib import (core, grouped_dp, merged_dp, merge_keys, stage_counts, cumdp_guarded, trace, cplex_milp, miqp_cplex,
                    Column, Problem, row_term)
from sop_lib import to_code
from milp import build_highs, solve_highs, solve_cplex, cplex_bin
from adapters import integrated as I
from e2_lib import partial_point, guarded

FRACS = (0.0, 0.1, 0.25, 0.5, 1.0, 1.01)
JM_TL, TL = 300, 600
LOGS = Path(os.environ.get("E3_LOGS") or HERE / "logs"); LOGS.mkdir(parents=True, exist_ok=True)


def peak_mb():
    r = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss; c = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    return round(r / 2 ** 20, 1), round(c / 2 ** 20, 1)


def restrict(P, keep):
    return Problem(P.name + " [restricted]", [c for c in P.cols if keep(c)], rows=P.rows, writing=P.writing)


def reorder(P, order):
    return Problem(P.name, [P.cols[j] for k in order for j in P.by_k[k]], rows=P.rows, writing=P.writing)


def idx(P, names):
    by = {c.name: j for j, c in enumerate(P.cols)}; return [by[n] for n in names]


def subgradient(P, iters=300, ub=None):
    m = len(P.R); mu = np.zeros(m); best = (-math.inf, 0); t0 = time.time()
    for it in range(iters):
        L, arg = core.lagrangian(P, mu)
        if L > best[0] + 1e-12: best = (L, it)
        g = P.usage(arg) - P.rhs
        g = np.where((mu <= 0) & (g < 0) & (np.array(P.sense) != "="), 0.0, g)
        nn = float(g @ g)
        if nn < 1e-12: break
        mu = mu + max(ub - L, 1e-3) / nn * g
        mu = np.array([x if P.sense[i] == "=" else max(0.0, x) for i, x in enumerate(mu)])
    return dict(LB=best[0], best_iter=best[1], iters=it + 1, secs=time.time() - t0)


def lp_explain(P, lam, mu):
    names = [r[1] for r in P.R]
    frac = sorted(((str(P.cols[j].k), P.cols[j].name, round(x, 6)) for j, x in lam.items() if 1e-6 < x < 1 - 1e-6))
    n = P.usage([]) * 0
    for j, x in lam.items():
        for i, v in P.load[j].items(): n[i] += v * x
    priced = sorted(((names[i], round(float(mu[i]), 4), round(float(n[i]), 4), float(P.rhs[i])) for i in range(len(P.R))
                     if abs(mu[i]) > 1e-9), key=lambda t: -abs(t[1]))
    fam = {}
    for nm, m_, _, _ in priced: fam[nm.split(":")[0]] = fam.get(nm.split(":")[0], 0) + 1
    return dict(fractional_columns=frac, priced_rows=priced, priced_by_family=fam)


def enumerate_minimizers(P, mu, rc, tol=1e-6):
    best = math.inf; out = []
    for sel in itertools.product(*[P.by_k[k] for k in P.subunits]):
        v = core.al_value(P, sel, mu, rc)
        if v < best - tol: best, out = v, [sel]
        elif abs(v - best) <= tol: out.append(sel)
    return best, [dict(names=[P.cols[j].name for j in s], cost=P.objective(s), feasible=bool(P.feasible(s))) for s in out]


def nogood_minimizers(P, mu, rc, cap=50, tol=0.01):
    if not cplex_bin(): return dict(complete=False, note="skipped: CPLEX not found (set CPLEX_BIN)")
    found = []; z = None
    while len(found) < cap:
        r = miqp_cplex(P, mu, rc, TL, nogoods=[f["sel"] for f in found])
        if not r["complete"] or r["sel"] is None: return dict(complete=False, z_AU=z, plans=found, note=r["status"])
        if z is None: z = r["bound"]
        if r["value"] > z + tol: return dict(complete=True, z_AU=z, plans=found, next_best=r["value"])
        s = sorted(r["sel"]); found.append(dict(sel=s, names=[P.cols[j].name for j in s], cost=P.objective(s),
                                                feasible=bool(P.feasible(s))))
    return dict(complete=False, z_AU=z, plans=found, note=f"cap {cap}")


# ---------------------------------------------------------------- sequential plans and the price-only / single-move rules
def sequential_i1(P):
    out = {}
    P0, _ = I.build_i1(trains=False); m0 = solve_highs(P0, integer=True)
    chosen = set(m0["sel"])
    keep = lambda c: (str(c.k).startswith("train") or c.name in chosen or c.name.split("@")[0] in chosen)
    r = solve_highs(restrict(P, keep), integer=True)
    out["blocking_first"] = dict(layer1_plan=m0["sel"], layer1_cost=m0["obj"], total=r["obj"], status=r["status"], sel=r["sel"],
                                 label="feasible UB (layer 1 optimal alone, then trains and timetable for its blocks)")
    # timetable first: the cheapest set of block trains that gives every OD a chain of train-served blocks, each train
    # at the earliest slot that keeps the cells free (priority rule); then layer 1 and the flows given those trains
    blocks = I.B4.blocks(); cost = {b: I.H * I.C_TRMILE * I.B4.miles(b) for b in blocks}
    ods = list(I.B4.DEMAND)
    best = None
    for r_ in range(1, len(blocks) + 1):
        for T in itertools.combinations(blocks, r_):
            if all(any(all(b in T for b in s) for s in I.B4.sequences(*k)) for k in ods):
                c = sum(cost[b] for b in T)
                if best is None or c < best[0]: best = (c, T)
    T = best[1]; used = set(); fix = {}
    for b in T:
        for s in I.SLOTS:
            cells = set(I.occupancy(b, s)[0])
            if not cells & used: fix[b] = s; used |= cells; break
    names = {f"train {I.bname(b)}:dep {s:02d} arr {I.occupancy(b, s)[1]:02d}" for b, s in fix.items()}
    keep = lambda c: (not str(c.k).startswith("train")) or c.name in names or (c.name.endswith("not run") and
                                                                              c.k.split()[1] not in {I.bname(b) for b in fix})
    r = solve_highs(restrict(P, keep), integer=True)
    out["timetable_first"] = dict(trains=sorted(names), train_cost=best[0], total=r["obj"], status=r["status"], sel=r["sel"],
                                  label="feasible UB (cheapest covering trains at earliest free slots, then layer 1 and flows)")
    return out


def sequential_i2(P):
    J = lambda yA, yB: I.W(I.N_A * yA + I.N_B * yB) + I.DELTA * (I.N_A * (1 - yA) + I.N_B * (1 - yB))
    seq = []; y = (1, 1)
    for _ in range(4):
        seq.append("".join(map(str, y))); N = I.N_A * y[0] + I.N_B * y[1]
        lam = (N / I.CAP - I.T_WIN / 2) if N >= I.CAP * I.T_WIN else 0.0
        y = (1, 1) if lam < I.DELTA else (0, 0)
    y = (1, 1); single = [y]
    while True:                                              # one block at a time, the better single move
        cands = [((1 - y[0], y[1]), J(1 - y[0], y[1])), ((y[0], 1 - y[1]), J(y[0], 1 - y[1]))]
        nb = min(cands, key=lambda t: t[1])
        if nb[1] < J(*y) - 1e-9: y = nb[0]; single.append(y)
        else: break
    pc = None
    pc_dir = os.environ.get("PARTC_CODE")                    # Appendix A code (read-only), optional cross-check of W(N)
    if pc_dir and Path(pc_dir, "rail_report.py").exists():
        sys.path.insert(0, pc_dir); import rail_report as RR
        pc = all(abs(RR.wait_fluid(N, I.CAP, I.T_WIN) - I.W(N)) < 1e-9 for N in range(29))
    return dict(blocking_first=dict(plan="A main, B main (each block's cost alone)", total=J(1, 1), label="feasible UB"),
                timetable_first=dict(plan="section picks N = 0 (its cost alone), both blocks forced to alt", total=J(0, 0),
                                     label="feasible UB"),
                price_only_both_blocks=dict(sequence=seq, label="heuristic: oscillates between 11 and 00, no plan reached, no bound"),
                single_moves_from_11=dict(path=["".join(map(str, s)) for s in single], total=J(*y),
                                          label="feasible UB (stops at a plan no single move improves)"),
                W_checked_against_appendix_A_code=pc)


# ---------------------------------------------------------------- one benchmark
def run(bench):
    t_all = time.time(); out = LOGS / f"e3_{bench}.json"
    P, meta = I.build_i1() if bench == "I1" else I.build_i2()
    R = dict(bench=bench, problem=P.name, meta=meta, subunits=len(P.subunits), columns=len(P.cols), rows=len(P.R),
             columns_per_subunit={str(k): len(v) for k, v in P.by_k.items()},
             row_families={}, joint_choices=float(math.prod(len(v) for v in P.by_k.values())))
    for t, r in P.R: R["row_families"][r.split(":")[0]] = R["row_families"].get(r.split(":")[0], 0) + 1
    save = lambda: out.write_text(json.dumps(R, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
    print(f"== {bench}: {P.name}; {len(P.cols)} columns, {len(P.R)} rows {R['row_families']}", flush=True)
    t0 = time.time(); z, lam, mu = core.dw_lp(P); R["LP_dw"] = dict(z=z, secs=time.time() - t0)
    R["LP_highs"] = solve_highs(P, integer=False); R["LP_explained"] = lp_explain(P, lam, mu)
    R["MILP_highs"] = solve_highs(P, integer=True, time_limit=TL)
    R["MILP_cplex"] = solve_cplex(P, TL)
    v = R["MILP_highs"]["obj"]; selIP = idx(P, R["MILP_highs"]["sel"])
    R["MILP_feasible_in_P"] = bool(P.feasible(selIP)) and abs(P.objective(selIP) - v) < 1e-6
    t0 = time.time(); vE, selE, stE = core.exact(P, time_limit=TL)
    R["upstream_exact"] = dict(v=vE, timed_out=bool(stE.get("timed_out")), nodes=stE.get("nodes"), secs=time.time() - t0)
    if R["joint_choices"] <= 1e5:
        t0 = time.time(); best = min(P.objective(s) for s in itertools.product(*[P.by_k[k] for k in P.subunits]) if P.feasible(s))
        R["enumeration"] = dict(v=best, plans=R["joint_choices"], secs=time.time() - t0)
    L, _ = core.lagrangian(P, mu); R["LR_at_LP_duals"] = dict(LB=L)
    R["LR_subgradient"] = subgradient(P, 300, ub=v)
    rs = v - L; R["threshold"] = dict(z_LP=z, z_IP=v, L_mu=L, rho_star_paper=rs, rho_star_code=to_code(rs))
    R["sequential"] = sequential_i1(P) if bench == "I1" else sequential_i2(P)
    st0 = R["sequential"]["blocking_first"].get("sel")
    start = idx(P, st0) if st0 else None
    if start:
        start = sorted(start, key=lambda j: P.subunits.index(P.cols[j].k))
    else:
        start = idx(P, ["A:main", "B:main", "s:N=28"])
    val, sel = core.one_at_a_time(P, mu, to_code(rs), start=start)
    R["one_at_a_time_block_coordinate"] = dict(value=val, plan=[P.cols[j].name for j in sel], feasible=bool(P.feasible(sel)),
                                               objective=P.objective(sel), start="blocking-first plan",
                                               label="heuristic estimate: block-coordinate augmented optimization heuristic "
                                                     "(upstream core.one_at_a_time at rho*; not ADMM, the paper's Section 6 ADMM "
                                                     "has no runnable code); its plan is a feasible UB if feasible")
    R["trace_optimum"] = trace(P, selIP); save()
    print(f"  z_LP {z:.4f}  z_IP {v}  L(mu) {L:.4f}  rho* {rs:.4f}  seq {[(k, x.get('total')) for k, x in R['sequential'].items() if isinstance(x, dict)]}", flush=True)

    # the joint state, stage by stage, for three subunit orders
    yards = [k for k in P.subunits if str(k).startswith("yard")]; trains = [k for k in P.subunits if str(k).startswith("train")]
    flows = [k for k in P.subunits if k not in yards and k not in trains]
    if bench == "I1":
        grp = [["yard a", "kab", "kac", "kad", "train ab", "train ac", "train ad"], ["yard b", "kbc", "kbd", "train bc", "train bd"],
               ["yard c", "kcd", "train cd"]]
        orders = {"flows, yards, trains (build order)": flows + yards + trains,
                  "trains, yards, flows": trains + yards + flows,
                  "by yard: yard, its flows, its trains": [k for g in grp for k in g]}
    else:
        grp = [["block A", "block B"], ["section s"]]
        orders = {"blocks, then section": ["block A", "block B", "section s"], "section, then blocks": ["section s", "block A", "block B"]}
    R["stage_counts"] = {}
    for nm, od in orders.items():
        R["stage_counts"][nm] = stage_counts(reorder(P, od), mu, 0.0, budget_s=180, max_states=2_000_000)
        print("  stages", nm, [s.get("states") for s in R["stage_counts"][nm]], flush=True); save()
    best_order = min(orders, key=lambda nm: (sum(s.get("states") is None for s in R["stage_counts"][nm]),
                                             sum(s.get("states") or 0 for s in R["stage_counts"][nm])))
    PO = reorder(P, orders[best_order]); R["dp_order"] = best_order
    full_dp = all(s.get("states") is not None for s in R["stage_counts"][best_order])
    if not full_dp:
        g = cumdp_guarded(PO, mu, to_code(0.5 * rs), timeout_s=300)
        R["cumulative_dp_guarded_attempt"] = {k: g[k] for k in g if k != "sel"}
        full_dp = g.get("complete", False)
    save()

    # SOP sweep
    keys = merge_keys(P); sweep = []
    for f in (FRACS if rs > 1e-9 else (0.0,)):
        rp = f * rs; rc = to_code(rp); row = dict(frac=f, rho_paper=rp, rho_code=rc)
        if full_dp:
            t0 = time.time(); q, sel, st = core.cumulative_dp(PO, mu, rc)
            row["cumulative_dp"] = dict(q=q, states=st["states"], secs=time.time() - t0, complete=True,
                                        zero_residual=bool(np.all(np.abs(PO.residual(sel, mu, rc)) < 1e-9)),
                                        x=[PO.cols[j].name for j in sel])
        else:
            row["cumulative_dp"] = dict(q=None, complete=False, note="state space too large (see stage_counts)")
        t0 = time.time(); q, sel, st = core.joint_min(P, mu, rc, time_limit=JM_TL)
        row["joint_min"] = dict(q=q, nodes=st.get("nodes"), timed_out=bool(st.get("timed_out")), secs=time.time() - t0,
                                complete=not st.get("timed_out"), via="cumulative_dp" if st.get("dp") else "B&B",
                                zero_residual=bool(sel is not None and np.all(np.abs(P.residual(sel, mu, rc)) < 1e-9)))
        row["grouped_dp"] = guarded(lambda: grouped_dp(P, mu, rc, grp, max_states=1_500_000), (), 300)
        mq = miqp_cplex(P, mu, rc, TL); row["miqp_cplex"] = {k: mq[k] for k in mq if k != "sel"}
        row["merged"] = {nm: guarded(lambda key=key: merged_dp(P, mu, rc, key, max_cells=1_000_000), (), 300) for nm, key in keys}
        if bench == "I1":
            pp = []; S = set(); names = [r[1] for r in P.R]; byname = {c.name: j for j, c in enumerate(P.cols)}
            for it in range(25):
                r = partial_point(P, mu, rc, S, 120)
                if not r.get("complete"): pp.append(dict(S=len(S), note=r.get("note"))); break
                s2 = [byname[n] for n in r["sel"]]; full = core.al_value(P, s2, mu, rc); short = {}
                for i in range(len(P.R)):
                    if i in S: continue
                    nn = sum(P.load[j].get(i, 0) for j in s2)
                    d = row_term(nn, P.rhs[i], P.sense[i], mu[i], rc)[0] - mu[i] * (nn - P.rhs[i])
                    if d > 1e-6: short[i] = d
                pp.append(dict(S=len(S), q_S=r["q"], states=r["states"], secs=r["secs"], full=full, short=len(short)))
                if not short: break
                S |= set(sorted(short, key=lambda i: -short[i])[:4])
            done = [h for h in pp if "q_S" in h]
            row["partial_quadratic"] = dict(best_valid_LB=max((h["q_S"] for h in done), default=None),
                                            exact=bool(done) and done[-1]["short"] == 0, history=pp)
        sweep.append(row)
        print(f"  {f:>4} rho*: cumdp {row['cumulative_dp'].get('q')} | joint_min {row['joint_min']['q']:.6g}"
              f"{' TIMED OUT' if row['joint_min']['timed_out'] else ''} | grouped {row['grouped_dp'].get('q')} | miqp {mq.get('bound')}"
              f" | partial {row.get('partial_quadratic', {}).get('best_valid_LB')}", flush=True)
        R["sop_sweep"] = sweep; save()

    # every augmented minimizer at 1.0 and 1.01 rho*
    R["minimizers"] = {}
    for f in (1.0, 1.01):
        rc = to_code(f * rs)
        if R["joint_choices"] <= 1e5:
            zA, plans = enumerate_minimizers(P, mu, rc); R["minimizers"][str(f)] = dict(complete=True, z_AU=zA, plans=plans, how="enumeration")
        else:
            R["minimizers"][str(f)] = dict(nogood_minimizers(P, mu, rc), how="CPLEX MIQP no-good loop")
        save()

    # rho_min: the least rho at which z_AU(mu_LP, rho) reaches z_IP (bisection, 20 steps)
    R["rho_min"] = rho_min(P, PO, mu, rs, v, full_dp, grp)
    R["peak_rss_mb_self_children"] = peak_mb(); R["secs_total"] = time.time() - t_all; save()
    print(f"  rho_min/rho* = {R.get('rho_min', {}).get('ratio')}  total {R['secs_total']:.0f}s", flush=True)
    return R


def rho_min(P, PO, mu, rs, v, full_dp, grp):
    """the least rho at which z_AU(mu_LP, rho) reaches z_IP: bisection, 20 steps, with an exact z_AU method."""
    def zau(rp):
        rc = to_code(rp)
        if full_dp: return core.cumulative_dp(PO, mu, rc)[0], "upstream cumulative_dp"
        g = grouped_dp(P, mu, rc, grp, max_states=1_500_000)
        if g.get("complete"): return g["q"], "grouped two-level DP (exact)"
        q, s, st = core.joint_min(P, mu, rc, time_limit=JM_TL)
        if not st.get("timed_out"): return q, "upstream joint_min"
        mq = miqp_cplex(P, mu, rc, TL)
        return (mq["bound"] if mq.get("complete") else None), "CPLEX MIQP"
    if rs <= 1e-9: return None
    lo, hi = 0.0, rs; how = None; t0 = time.time(); ok = True
    for _ in range(20):
        mid = (lo + hi) / 2; q, how = zau(mid)
        if q is None: ok = False; break
        if q >= v - 1e-6 * max(1, abs(v)): hi = mid
        else: lo = mid
    return dict(rho_min_paper=hi if ok else None, ratio=(hi / rs) if ok else None, bracket=[lo, hi], how=how, secs=time.time() - t0)


def rho_min_only(bench):
    """recompute rho_min into an existing logs/e3_<bench>.json (used when the full run is stopped before it)."""
    out = LOGS / f"e3_{bench}.json"; R = json.loads(out.read_text())
    P, _ = I.build_i1() if bench == "I1" else I.build_i2()
    z, lam, mu = core.dw_lp(P); v = R["MILP_highs"]["obj"]; rs = R["threshold"]["rho_star_paper"]
    grp = ([["yard a", "kab", "kac", "kad", "train ab", "train ac", "train ad"], ["yard b", "kbc", "kbd", "train bc", "train bd"],
            ["yard c", "kcd", "train cd"]] if bench == "I1" else [["block A", "block B"], ["section s"]])
    R["rho_min"] = rho_min(P, P, mu, rs, v, False, grp)
    out.write_text(json.dumps(R, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o)))
    print(bench, R["rho_min"])


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--rho-min-only":
        for b in args[1:]: rho_min_only(b)
    else:
        for b in args or ["I2", "I1"]:
            run(b)
