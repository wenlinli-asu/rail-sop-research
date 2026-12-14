"""E1: two trains, three cells. Every method on the same instance, through the adapter (new runner).

    python experiments/E1_timetabling/run_e1.py          # from the repository root

Tiers
    standalone  everything except the rows below: upstream SOP kernel, LP, MILPs (HiGHS; CPLEX if CPLEX_BIN is set),
                compact MILP, enumeration, upstream LR + subgradient.
    legacy      (optional, NOT reproducible from this repository) our earlier private prototype: its resource-time LR
                (24.66 on case04g), its joint resource-order DP and its single-train DP. Run only when RAIL_LEGACY_IDP
                points to that prototype's `idp` directory; otherwise these rows are skipped and marked as such.

Instances
    case04  our old benchmark case04_two_trains_three_resources.json (A, B: cells 1-2-3, 5 min each, H = 3, release 0)
    case04g the same line, rules and releases, durations changed (A 3-5-5, B 5-2-3): the instance with an LP-IP gap.
Pools (adapters/timetabling.py)
    X_ref = every schedule with own delay <= 30 (LP checked unchanged at delay caps 12, 20, 30)
    X_UB  = every schedule with own delay <= UB - sum of free runs: keeps every plan of cost <= UB, so z_IP and every
            certificate are those of X_ref; the augmented minimizations run here (Prop 1 on X_UB with z_IP(X_UB) = z_IP).
Writes logs/e1_results.json and logs/e1_table.md.
"""
import itertools, json, math, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE); ROOT = os.path.dirname(EXP)
sys.path[:0] = [EXP, ROOT]
sys.dont_write_bytecode = True
from sop_lib import core, sop_point, to_code, certified                       # new runner on upstream core
from milp import solve_highs, solve_cplex, solve_compact                       # new (CPLEX optional)
from adapters.timetabling import load_case, make_instance, build_problem, occupation, free_run   # new adapter

LEGACY = os.environ.get("RAIL_LEGACY_IDP")                                     # optional: our earlier private prototype
if LEGACY and os.path.isdir(LEGACY):
    sys.path.insert(0, LEGACY)
    from prototype.idp_lab.lagrangian import run_lagrangian_relaxation         # legacy (read-only, not in this repo)
    from prototype.idp_lab.global_resource_dp import solve_global_resource_dp  # legacy
    from prototype.idp_lab.physical_chain_dp import solve_physical_chain_dp    # legacy
    from prototype.resource_reservation_lite.io import load_instance as legacy_load
else:
    LEGACY = None

FRACS = (0.0, 0.1, 0.25, 0.5, 1.0, 1.01)
TL = 600
REF_CAP = 30


def subgradient(P, iters=300, ub=None):
    """classical LR: upstream lagrangian(P, mu) as the oracle, projected subgradient with a Polyak step (new loop)."""
    m = len(P.R); mu = np.zeros(m); best = (-math.inf, None, 0); t0 = time.time()
    for it in range(iters):
        L, arg = core.lagrangian(P, mu)
        if L > best[0] + 1e-12: best = (L, mu.copy(), it)
        g = P.usage(arg) - P.rhs
        g = np.where((mu <= 0) & (g < 0), 0.0, g)
        nn = float(g @ g)
        if nn < 1e-12: break
        step = 1.0 * max(ub - L, 1e-3) / nn if ub is not None else 1.0 / (it + 1)
        mu = np.maximum(0.0, mu + step * g)
    return dict(LB=best[0], best_iter=best[2], iters=it + 1, secs=time.time() - t0)


def enumerate_pairs(P, inst):
    """exact enumeration over X_UB (new): every pair of columns, feasibility by the hard rows, best plan by cell order."""
    ks = P.subunits; t0 = time.time(); n = 0; feas = 0; best = (math.inf, None); by_order = {}
    for combo in itertools.product(*[P.by_k[k] for k in ks]):
        n += 1
        if not P.feasible(combo): continue
        feas += 1; v = P.objective(combo)
        occ = occupation(inst, [P.cols[j].name for j in combo])
        sig = "".join("A" if occ["A"][i][1] < occ["B"][[c for c, _, _ in occ["B"]].index(cell)][1] else "B"
                      for i, (cell, _, _) in enumerate(sorted(occ["A"])))   # who enters each cell first, cells 1,2,3
        if v < by_order.get(sig, (math.inf,))[0]: by_order[sig] = (v, [P.cols[j].name for j in combo])
        if v < best[0]: best = (v, [P.cols[j].name for j in combo])
    return dict(pairs=n, feasible=feas, v=best[0], x=best[1], by_order=by_order, secs=time.time() - t0)


def legacy_instance(inst):
    """the same instance as an object of the legacy prototype (through its own JSON loader)."""
    import tempfile
    d = dict(name=inst.name, time_step_min=inst.time_step_min, safety_headway_min=inst.safety_headway_min,
             metadata=inst.metadata, jobs=[dict(train_id=j.train_id, release_min=j.release_min,
             tasks=[dict(resource_id=t.resource_id, duration_min=t.duration_min) for t in j.tasks]) for j in inst.jobs])
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as fh: json.dump(d, fh)
    try: return legacy_load(fh.name)
    finally: os.unlink(fh.name)


def run(tag, inst):
    R = dict(instance=tag, name=inst.name, headway=inst.effective_headway_min,
             jobs=[(j.train_id, j.release_min, [(t.resource_id, t.duration_min) for t in j.tasks]) for j in inst.jobs])
    fr = sum(free_run(inst, j) for j in inst.jobs)
    # --- reference pool: LP and MILPs
    lp_caps = {}
    for cap in (12, 20, REF_CAP):
        Pc = build_problem(inst, max_delay=cap); t0 = time.time(); z, _, _ = core.dw_lp(Pc)
        lp_caps[cap] = dict(columns=len(Pc.cols), rows=len(Pc.R), z_LP=z, secs=time.time() - t0)
    Pref = build_problem(inst, max_delay=REF_CAP)
    R["LP_by_delay_cap"] = lp_caps
    R["LP_highs_ref"] = solve_highs(Pref, integer=False)
    R["MILP_highs_ref"] = solve_highs(Pref, integer=True, time_limit=TL)
    R["MILP_cplex_ref"] = solve_cplex(Pref, time_limit=TL)
    R["MILP_compact_highs"] = solve_compact(inst, time_limit=TL)
    z_lp = lp_caps[REF_CAP]["z_LP"]; v = R["MILP_highs_ref"]["obj"]
    # --- X_UB
    D = int(round(v - fr)); P = build_problem(inst, max_delay=D)
    t0 = time.time(); zU, lamU, muU = core.dw_lp(P); tU = time.time() - t0
    R["X_UB"] = dict(max_delay=D, columns=len(P.cols), rows=len(P.R), z_LP=zU, secs=tU)
    t0 = time.time(); vE, selE, stE = core.exact(P, time_limit=TL)
    R["upstream_exact_XUB"] = dict(v=vE, x=[P.cols[j].name for j in selE] if selE else None, nodes=stE["nodes"],
                                   timed_out=stE.get("timed_out"), secs=time.time() - t0)
    R["enumeration_XUB"] = enumerate_pairs(P, inst)
    # --- classical LR
    L_lp, _ = core.lagrangian(P, muU)
    R["LR_upstream_at_LP_duals"] = dict(LB=L_lp)
    R["LR_upstream_subgradient"] = subgradient(P, 300, ub=v)
    if LEGACY:                                   # optional legacy comparison (our earlier private prototype)
        li = legacy_instance(inst)
        t0 = time.time(); old = run_lagrangian_relaxation(li, iterations=300)
        R["LR_old_idp_lab"] = dict(LB=old.best_dual_bound, UB=old.upper_bound, horizon=old.horizon_min, secs=time.time() - t0)
        t0 = time.time(); g = solve_global_resource_dp(li)
        R["old_global_resource_dp"] = dict(v=g.objective_total_travel, states=g.states_evaluated, secs=time.time() - t0,
                                           dispatch=[(d.train_id, d.resource_id, d.start_min, d.end_min) for d in g.dispatches])
        R["old_single_train_dp_free_run"] = {j.train_id: solve_physical_chain_dp(li, j.train_id).completion_min for j in inst.jobs}
    else:
        R["LR_old_idp_lab"] = R["old_global_resource_dp"] = None
        R["legacy"] = "skipped: RAIL_LEGACY_IDP not set (legacy tier, not reproducible from this repository)"
    # --- SOP sweep on X_UB at the LP duals of X_UB
    gap = v - zU; rho_star = gap / 1.0
    R["threshold"] = dict(z_LR_mu=L_lp, z_IP=v, rho_star_paper=rho_star, rho_star_code=to_code(rho_star), delta=1)
    sweep = []
    for f in FRACS:
        rp = f * rho_star
        sweep.append(dict(frac=f, **sop_point(P, muU, rp, zU, v, "cumulative_dp")))
        sweep.append(dict(frac=f, **sop_point(P, muU, rp, zU, v, "joint_min", time_limit=TL)))
    R["sop_sweep"] = sweep
    R["sop_joint_min_routes_to"] = "branch-and-bound (m = %d coupled rows > 12, so joint_min does not call cumulative_dp)" % len(P.R) \
        if len(P.R) > 12 else "cumulative_dp"
    R["schedules"] = {sig: dict(v=val, occupation=occupation(inst, x)) for sig, (val, x) in R["enumeration_XUB"]["by_order"].items()}
    return R


def table(R):
    v = R["MILP_highs_ref"]["obj"]; z = R["LP_by_delay_cap"][REF_CAP]["z_LP"]; zU = R["X_UB"]["z_LP"]
    gap = v - z
    def pc(lb):
        return "—" if gap < 1e-9 or lb is None else f"{100 * (lb - z) / gap:.1f}"
    rows = [("LP (upstream dw_lp, X_ref)", z, None, pc(z), R["LP_by_delay_cap"][REF_CAP]["secs"], "—", "LB (LP)")]
    rows.append(("LP (HiGHS, X_ref)", R["LP_highs_ref"]["obj"], None, pc(R["LP_highs_ref"]["obj"]), R["LP_highs_ref"]["secs"], "—", "LB (LP)"))
    for key, nm in (("MILP_highs_ref", "MILP path, HiGHS (X_ref)"), ("MILP_cplex_ref", "MILP path, CPLEX 22.2 CLI (X_ref)"),
                    ("MILP_compact_highs", "MILP compact big-M, HiGHS (no pool)")):
        r = R[key]
        rows.append((nm, r.get("bound"), r.get("obj"), pc(r.get("bound")), r.get("secs"), r.get("nodes", "—"), r.get("status")))
    rows.append(("LR upstream lagrangian at LP duals (X_UB)", R["LR_upstream_at_LP_duals"]["LB"], None,
                 pc(R["LR_upstream_at_LP_duals"]["LB"]), None, "—", "LB"))
    s = R["LR_upstream_subgradient"]
    rows.append((f"LR upstream lagrangian + subgradient, {s['iters']} it", s["LB"], None, pc(s["LB"]), s["secs"], "—", "LB"))
    o = R["LR_old_idp_lab"]
    if o: rows.append(("[legacy] LR our old idp_lab (300 it)", o["LB"], o["UB"], pc(o["LB"]), o["secs"], "—", "LB; UB = priority rule"))
    else: rows.append(("[legacy] LR our old idp_lab (300 it)", None, None, "—", None, "—", "skipped: legacy code absent"))
    e = R["upstream_exact_XUB"]
    rows.append(("upstream exact (B&B, X_UB)", e["v"], e["v"], pc(e["v"]), e["secs"], e["nodes"], "optimal" if not e["timed_out"] else "TIMED OUT"))
    en = R["enumeration_XUB"]
    rows.append((f"enumeration, all {en['pairs']} pairs (X_UB)", en["v"], en["v"], pc(en["v"]), en["secs"], en["pairs"], "optimal"))
    g = R["old_global_resource_dp"]
    if g: rows.append(("[legacy] our old global resource-order DP", g["v"], g["v"], pc(g["v"]), g["secs"], g["states"], "optimal (order DP)"))
    else: rows.append(("[legacy] our old global resource-order DP", None, None, "—", None, "—", "skipped: legacy code absent"))
    for s in R["sop_sweep"]:
        lab = f"SOP {s['method']} {s['frac']}ρ* (ρ_paper={s['rho_paper']:.3g}, ρ_code={s['rho_code']:.3g})"
        if not s["complete"]: st = "TIMED OUT: not a bound"
        else:
            st = "valid LB" + ("; LB = UB optimality proof" if abs(s["LB"] - v) < 1e-9 else "")
            st += "; returned minimizer r = 0" if s["certificate"] else "; returned minimizer r != 0 (see A2)"
        rows.append((lab, s["LB"] if s["complete"] else None, None, pc(s["LB"]), s["secs"], s["states_or_nodes"], st))
    out = [f"### {R['instance']}: {R['jobs']}, H = {R['headway']}",
           f"z_LP(X_ref) = {z:g}, z_LP(X_UB) = {zU:g}, z_IP = {v:g}, LP gap = {gap:g} ({100 * gap / v:.2f}% of z_IP); "
           f"rho*_paper = {R['threshold']['rho_star_paper']:g}, rho*_code = {R['threshold']['rho_star_code']:g}; "
           f"X_ref: delay <= {REF_CAP}, {R['LP_by_delay_cap'][REF_CAP]['columns']} columns; "
           f"X_UB: delay <= {R['X_UB']['max_delay']}, {R['X_UB']['columns']} columns, {R['X_UB']['rows']} cell-minute rows.",
           "", "| Method | LB | UB | % gap closed | s | states / nodes | status |", "|---|---|---|---|---|---|---|"]
    f = lambda x: "—" if x is None else (f"{x:.4g}" if isinstance(x, float) else str(x))
    for r in rows: out.append("| " + " | ".join(f(x) for x in r) + " |")
    out.append("")
    out.append("Schedules by order (who enters cells 1, 2, 3 first), best of each order, from the enumeration of X_UB:")
    for sig, d in sorted(R["schedules"].items(), key=lambda t: t[1]["v"]):
        out.append(f"- {sig}: total {d['v']:g}; " + "; ".join(f"{k}: " + ", ".join(f"cell {c} [{a},{b})" for c, a, b in occ)
                                                       for k, occ in d["occupation"].items()))
    return "\n".join(out)


def main():
    insts = [("case04", load_case("case04_two_trains_three_resources.json")),
             ("case04g", make_instance("case04g_two_trains_three_cells_gap",
                                       [("A", 0, [(1, 3), (2, 5), (3, 5)]), ("B", 0, [(1, 5), (2, 2), (3, 3)])], headway=3,
                                       meta=dict(note="case04 with durations changed; built for a nonzero LP-IP gap")))]
    res, md = [], []
    for tag, inst in insts:
        r = run(tag, inst); res.append(r); md.append(table(r)); print(md[-1], flush=True)
    with open(os.path.join(HERE, "logs", "e1_results.json"), "w") as fh:
        json.dump(res, fh, indent=1, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
    with open(os.path.join(HERE, "logs", "e1_table.md"), "w") as fh:
        fh.write("\n\n".join(md) + "\n")


if __name__ == "__main__":
    main()
