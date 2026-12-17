"""Run the unmodified upstream BPLab example, plus an independent cover check."""

from pathlib import Path
from itertools import combinations
import sys
import json
from fractions import Fraction as F

up = Path(__file__).resolve().parents[2] / "upstream/second-order-pricing"
sys.path[:0] = [str(up / "experiments/bplab_lib"), str(up)]
from bplab import vrp
from sop.apps import vrptw4

folder = up / "data/instances/ex2_vrptw4"
ref = json.loads((folder / "reference/book.json").read_text())
ins = vrp.VRPInstance(str(folder))
engine = vrp.RouteEngine(ins)
routes, K = vrptw4.routes()
assert len(routes) == len(engine.routes) == ref["elementary_routes"]
assert sorted((r["c"], r["name"]) for r in engine.routes) == [
    (c, "-".join(p)) for c, p in routes
]
best = min(
    (sum(c for c, p in group), group)
    for k in range(1, K + 1)
    for group in combinations([(c, p) for c, p in routes if len(p) > 2], k)
    if sorted(i for c, p in group for i in p[1:-1]) == sorted(ins.cust)
)
assert best[0] == ref["opt_cost"]
print("routes including empty", len(routes), "independent optimum", best)
root = vrp.column_generation(engine, [], [])
pi = {i: F(str(v)) for i, v in root["pi"].items()}
assert all(sum(pi[i] for i in p[1:-1]) <= c for c, p in routes)
assert sum(pi.values()) == ref["root_LP"] == root["z"]
print("LP", root["z"], "weights", root["lam"], "dual", pi)
results = {}
for rule in ("first_arc", "first", "st3", "strong", "layer_st3", "layer_exact"):
    z = vrp.solve(vrp.RouteEngine(ins), rule)
    assert z["UB"] == best[0]
    assert sorted(i for route in z["best"] for i in route.split("-")[1:-1]) == sorted(
        ins.cust
    )
    assert sum(r["c"] for r in engine.routes if r["name"] in z["best"]) == best[0]
    results[rule] = z
    print(rule, z)
Path("certificates/vrp.json").write_text(json.dumps(results, indent=2))

# Independent node dual/primal check over every feasible route in the other generator.
nodes = {}
for label, expected in [("root", F(131, 2)), ("never", 74), ("must", 75)]:
    dom = [] if label == "root" else [(label, frozenset([("2", "4")]))]
    r = vrp.column_generation(engine, dom, root["cols"])
    dual = {i: F(float(v)).limit_denominator() for i, v in r["pi"].items()}
    weights = {j: F(float(v)).limit_denominator() for j, v in r["lam"].items()}
    allowed = {}
    for c, p in routes:
        uses = ("2", "4") in zip(p, p[1:])
        if (label == "never" and uses) or (
            label == "must" and not uses and {"2", "4"}.intersection(p)
        ):
            continue
        allowed["-".join(p)] = (c, p)
        assert sum(dual[i] for i in p[1:-1]) <= c
    assert weights.keys() <= allowed.keys() and min(weights.values()) >= 0
    for i in ins.cust:
        assert sum(w for j, w in weights.items() if i in allowed[j][1]) == 1
    assert (
        sum(dual.values())
        == expected
        == sum(w * int(allowed[j][0]) for j, w in weights.items())
    )
    nodes[label] = dict(value=str(expected), x=weights, pi=dual)
Path("certificates/vrp_nodes.json").write_text(json.dumps(nodes, default=str, indent=2))
