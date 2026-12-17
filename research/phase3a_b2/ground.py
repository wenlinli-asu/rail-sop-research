"""Three IP checks. No master matrix or clique cuts are used."""

from collections import Counter
from itertools import combinations, permutations, product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "validation/phase2_independent"))
from model import Inst
from milp import build
import highspy

names = ("E1", "E2", "W1", "W2")
ready = (0, 2, 1, 3)
routes = ((0, 1, 2), (0, 1, 2), (2, 1, 0), (2, 1, 0))
T = 12


def pair_ok(i, p, j, q):
    s = q if (i < 2) == (j < 2) else q[::-1]
    if any(abs(a - b) < 2 for a, b in zip(p, s)):
        return False
    return (i < 2) == (j < 2) or (p[0] != q[1] and p[1] != q[0])


def verify(sched):
    assert len(sched) == 4
    for r, (a, b, c) in zip(ready, sched):
        assert r <= a < b < c < T
    for i, j in combinations(range(4), 2):
        assert pair_ok(i, sched[i], j, sched[j])
    return sum(p[2] - 2 - r for p, r in zip(sched, ready))


def enumerate_orders():
    # Generate triples of strict movement times directly. Reject a prefix only for a physical conflict.
    menus = [list(combinations(range(r, T), 3)) for r in ready]
    ok = {
        (i, j): [{b for b, q in enumerate(menus[j]) if pair_ok(i, p, j, q)} for p in menus[i]]
        for i, j in combinations(range(4), 2)
    }
    counts, best, winners = Counter(), {}, []
    for a, p in enumerate(menus[0]):
        for b in sorted(ok[0, 1][a]):
            q = menus[1][b]
            last = ok[0, 3][a] & ok[1, 3][b]
            for k in sorted(ok[0, 2][a] & ok[1, 2][b]):
                for l in sorted(last & ok[2, 3][k]):
                    plan = (p, q, menus[2][k], menus[3][l])
                    order = tuple(sorted(range(4), key=lambda i: plan[i][1]))
                    cost = sum(path[2] for path in plan) - 14
                    counts[order] += 1
                    best[order] = min(best.get(order, cost), cost)
                    if not winners or cost < winners[0][0]:
                        winners = [(cost, plan)]
                    elif cost == winners[0][0]:
                        winners.append((cost, plan))
    for value, plan in winners:
        assert verify(plan) == value
    return dict(
        z=winners[0][0],
        sizes=list(map(len, menus)),
        count=sum(counts.values()),
        optima=[p for _, p in winners],
        by_order=[
            [" ".join(names[i] for i in order), counts[order], best.get(order)] for order in permutations(range(4))
        ],
    )


def dp():
    # One slot per run and per arrival window. State is after arrivals at the slot boundary.
    values = {((0, 0, 0, 0), 0): (0, 1, 1, ((), (), (), ()))}
    sizes = [1]
    for t in range(T):
        nxt = {}
        for (pos, blocked), (cost, count, nopt, prefix) in values.items():
            eligible = [i for i, k in enumerate(pos) if k < 3 and ready[i] <= t]
            for mask in product((0, 1), repeat=len(eligible)):
                go = {i for i, b in zip(eligible, mask) if b}
                sections = [routes[i][pos[i]] for i in go]
                if len(set(sections)) != len(go) or any(blocked & (1 << s) for s in sections):
                    continue
                destinations = {pos[i] + 1 if i < 2 else 2 - pos[i] for i in go}
                if len(destinations) != len(go):
                    continue
                state = tuple(k + (i in go) for i, k in enumerate(pos))
                if min(state) + T - t - 1 < 3:
                    continue
                key = (state, sum(1 << s for s in sections))
                v = cost + len(eligible) - len(go)
                old, total, ways, path = nxt.get(key, (float("inf"), 0, 0, None))
                if v < old:
                    path = tuple(p + (t,) if i in go else p for i, p in enumerate(prefix))
                nxt[key] = (
                    min(old, v),
                    total + count,
                    (ways if old <= v else 0) + (nopt if v <= old else 0),
                    path,
                )
        values = nxt
        sizes.append(len(values))
    z = min(x[0] for x in values.values())
    optimal = [x for x in values.values() if x[0] == z]
    return dict(
        z=z,
        count=sum(x[1] for x in values.values()),
        optimal=sum(x[2] for x in optimal),
        states=sizes,
        schedule=optimal[0][3],
    )


def compact(step):
    # Phase 2's waiting rows are redundant at capacity 4. Model native units of 'step' minutes.
    R = 10 // step
    ins = Inst(
        ready=tuple((k, t * R) for k, t in zip(names, ready)),
        T=T * R,
        run=R,
        clear=R,
        g_arr=R,
        places=(("X", 4), ("Y", 4)),
    )
    h, variables = build(ins)
    log = HERE / "logs" / f"milp_{step}min.log"
    log.write_text("")
    for k, v in [
        ("threads", 1),
        ("mip_rel_gap", 0.0),
        ("mip_abs_gap", 0.0),
        ("log_to_console", False),
        ("log_file", str(log)),
        ("output_flag", True),
    ]:
        h.setOptionValue(k, v)
    h.run()
    assert h.getModelStatus() == highspy.HighsModelStatus.kOptimal
    sol = h.getSolution().col_value
    p = [[t * step for (i, k, t), idx in variables.items() if sol[idx] > 0.5 and i == name] for name in names]
    info = h.getInfo()
    return dict(
        minutes=step * info.objective_function_value,
        bound=step * info.mip_dual_bound,
        nodes=info.mip_node_count,
        schedule_min=p,
    )


if __name__ == "__main__":
    e = enumerate_orders()
    d = dp()
    print("enumeration", e["sizes"], e["count"], len(e["optima"]), e["z"], flush=True)
    print("joint DP", d, flush=True)
    assert (e["z"], e["count"], len(e["optima"])) == (d["z"], d["count"], d["optimal"])
    assert verify(d["schedule"]) == e["z"]
    m = [compact(step) for step in (10, 1)]
    print("compact MILP", m)
    for r in m:
        assert abs(r["minutes"] - 10 * e["z"]) < 1e-6 and abs(r["bound"] - r["minutes"]) < 1e-6
    Path("certificates/integer.json").write_text(json.dumps(dict(enumeration=e, dp=d, milp=m), indent=1) + "\n")
