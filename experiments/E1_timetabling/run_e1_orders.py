"""E1 add-on (new): best A-first and B-first schedules (and mixed orders) on a pool wider than X_UB.
X_UB drops every plan above UB, so an order whose best plan costs more than UB does not appear there.
Here: enumeration over own delay <= 12 (every order signature = who enters cell 1, 2, 3 first), cross-checked by the
compact big-M MILP with the order of every common cell fixed.

    python experiments/E1_timetabling/run_e1_orders.py
"""
import itertools, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); EXP = os.path.dirname(HERE); ROOT = os.path.dirname(EXP)
sys.path[:0] = [EXP, ROOT]; sys.dont_write_bytecode = True
import numpy as np, highspy
from adapters.timetabling import load_case, make_instance, build_problem, occupation

CAP = 12


def fixed_order(inst, first):
    """compact model with every common cell ordered: first[cell] in {'A','B'} enters first."""
    H = inst.effective_headway_min; A, B = inst.jobs
    h = highspy.Highs(); h.setOptionValue("output_flag", False); inf = highspy.kHighsInf
    var = {}; n = 0
    for job in (A, B):
        for i, t in enumerate(job.tasks):
            h.addVar(job.release_min, inf); var[(job.train_id, i)] = n; h.changeColCost(n, 1.0 if i == len(job.tasks) - 1 else 0.0); n += 1
        for i in range(len(job.tasks) - 1):
            h.addRow(job.tasks[i].duration_min, inf, 2, np.array([var[(job.train_id, i + 1)], var[(job.train_id, i)]], dtype=np.int32), np.array([1.0, -1.0]))
    for i, ta in enumerate(A.tasks):
        for j, tb in enumerate(B.tasks):
            if ta.resource_id != tb.resource_id: continue
            a, b = var[("A", i)], var[("B", j)]
            if first[ta.resource_id] == "A": h.addRow(ta.duration_min + H, inf, 2, np.array([b, a], dtype=np.int32), np.array([1.0, -1.0]))
            else: h.addRow(tb.duration_min + H, inf, 2, np.array([a, b], dtype=np.int32), np.array([1.0, -1.0]))
    h.run(); x = h.getSolution().col_value
    const = sum(j.tasks[-1].duration_min - j.release_min for j in inst.jobs)
    return h.getInfo().objective_function_value + const, {k: round(x[v]) for k, v in var.items()}


def main():
    insts = [("case04", load_case("case04_two_trains_three_resources.json")),
             ("case04g", make_instance("case04g_two_trains_three_cells_gap",
                                       [("A", 0, [(1, 3), (2, 5), (3, 5)]), ("B", 0, [(1, 5), (2, 2), (3, 3)])], headway=3))]
    out = {}; lines = []
    for tag, inst in insts:
        P = build_problem(inst, max_delay=CAP); t0 = time.time(); best = {}
        for combo in itertools.product(*[P.by_k[k] for k in P.subunits]):
            if not P.feasible(combo): continue
            occ = occupation(inst, [P.cols[j].name for j in combo])
            sA = {c: s for c, s, _ in occ["A"]}; sB = {c: s for c, s, _ in occ["B"]}
            sig = "".join("A" if sA[c] < sB[c] else "B" for c in sorted(sA))
            v = P.objective(combo)
            if v < best.get(sig, (1e9,))[0]: best[sig] = (v, occ)
        secs = time.time() - t0
        lines.append(f"### {tag}: enumeration over own delay <= {CAP} ({len(P.cols)} columns), {secs:.1f} s")
        for sig, (v, occ) in sorted(best.items(), key=lambda t: t[1][0]):
            fo, _ = fixed_order(inst, {c: sig[i] for i, c in enumerate(sorted({t.resource_id for t in inst.jobs[0].tasks}))})
            lines.append(f"- order {sig} (cell 1,2,3): best {v:g} (compact MILP with this order fixed: {fo:g}); "
                         + "; ".join(f"{k}: " + ", ".join(f"cell {c} [{a},{b})" for c, a, b in o) for k, o in occ.items()))
        out[tag] = {sig: dict(v=v, occupation=occ) for sig, (v, occ) in best.items()}
    print("\n".join(lines))
    with open(os.path.join(HERE, "logs", "e1_orders.json"), "w") as fh: json.dump(out, fh, indent=1)
    with open(os.path.join(HERE, "logs", "e1_orders.md"), "w") as fh: fh.write("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
