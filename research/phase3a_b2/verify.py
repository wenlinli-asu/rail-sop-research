"""Independent standard-library check of B2. No NumPy, optimizer, upstream or project imports."""

import json
from fractions import Fraction as F
from itertools import combinations
from collections import Counter
from math import lcm
from pathlib import Path

if not __debug__:
    raise SystemExit("Do not use -O")
here = Path(__file__).resolve().parent
load = lambda name: json.loads((here / "certificates" / f"{name}.json").read_text())
instance = json.loads((here / "instance.json").read_text())
names = ["E1", "E2", "W1", "W2"]
ready = [0, 2, 1, 3]
assert list(instance["ready_min"].items()) == list(zip(names, [0, 20, 10, 30]))
assert instance["eastbound"] == list("AXYB") and instance["horizon_min"] == 120
assert all(instance[key] == 10 for key in ("run_min", "post_exit_min", "arrival_gap_min", "step_min"))
paths = []
for i, r in enumerate(ready):
    for p in combinations(range(r, 12), 3):
        sec = ["AX", "XY", "YB"] if i < 2 else ["YB", "XY", "AX"]
        claims = {(s, t + j) for s, t in zip(sec, p) for j in (0, 1)}
        for station, t in zip("XY" if i < 2 else "YX", p):
            claims.add((station, t + 1))
        paths.append((i, p, p[-1] - 2 - r, claims))
assert len(paths) == 589


def clash(a, b):
    return paths[a][0] == paths[b][0] or bool(paths[a][3] & paths[b][3])


def primal_dual(rec):
    weights = {j: F(v) for j, v in rec["support"]}
    mu = {(s, t): F(v) for s, t, v in rec["row_prices"]}
    cuts = [(set(ids), F(v)) for ids, v in rec["clique_prices"]]
    pi = list(map(F, rec["train_prices"]))
    assert len(pi) == 4 and min(weights.values()) > 0 and all(u >= 0 for u in mu.values())
    for ids, v in cuts:
        assert v >= 0 and all(clash(a, b) for a, b in combinations(ids, 2))
    for j, (i, _, c, s) in enumerate(paths):
        assert pi[i] <= c + sum(mu.get(r, 0) for r in s) + sum(v for ids, v in cuts if j in ids)
    value = sum(pi) - sum(mu.values()) - sum(v for _, v in cuts)
    assert value == F(rec["value"]) == sum(w * paths[j][2] for j, w in weights.items())
    for i in range(4):
        assert sum(w for j, w in weights.items() if paths[j][0] == i) == 1
    for row in set.union(*(s for _, _, _, s in paths)):
        assert sum(w for j, w in weights.items() if row in paths[j][3]) <= 1
    return weights


master = load("master")
primal_dual(master["lp"])
w = primal_dual(master["clique"])


# Enumerate all support cliques by ordered extension, independently of Bron-Kerbosch.
def check_all(q, mass):
    assert mass <= 1
    for i, a in enumerate(q):
        check_all([b for b in q[i + 1 :] if clash(a, b)], mass + w[a])


check_all(sorted(w), F(0))
g = master["graph"]
q = g["rank_two"]
assert all(any(clash(i, j) for i, j in combinations(triple, 2)) for triple in combinations(q, 3))
assert sum(w[j] for j in q) == F(13, 6)
rim, hub = g["wheel"]["rim"], g["wheel"]["hub"]
assert len(set(rim)) == len(rim) == 5 and hub not in rim
assert all(clash(hub, j) for j in rim)
assert all(clash(rim[i], rim[j]) == (j - i in (1, 4)) for i, j in combinations(range(5), 2))
assert sum(w[j] for j in rim) + 2 * w[hub] == F(13, 6)
print("All LP columns, dual cliques, support cliques, rank and wheel verified", flush=True)


def schedule(s):
    assert len(s) == 4
    for i, (a, b, c) in enumerate(s):
        assert ready[i] * 10 <= a and a + 10 <= b and b + 10 <= c and c + 10 <= 120
    for i, j in combinations(range(4), 2):
        reverse = (i < 2) != (j < 2)
        x, y = s[i], s[j]
        assert all(abs(a - b) >= 20 for a, b in zip(x, y[::-1] if reverse else y))
        if reverse:
            assert abs(x[0] - y[1]) >= 10 and abs(x[1] - y[0]) >= 10
    assert sum(p[-1] for p in s) - 140 == 100


integer = load("integer")
e = integer["enumeration"]
assert len(e["optima"]) == len(set(map(str, e["optima"]))) == 24
for p in e["optima"] + [integer["dp"]["schedule"]]:
    schedule([[10 * t for t in row] for row in p])
for record in integer["milp"]:
    schedule(record["schedule_min"])
    assert record["bound"] == record["minutes"] == 100
assert e["count"] == integer["dp"]["count"] == sum(v[1] for v in e["by_order"]) == 390898
print("Integer schedules and recorded counts verified", flush=True)

# One binary split. Each child has a feasible witness and three capacity prices.
for early, section in [(False, "XY"), (True, "YB")]:
    assert any((plan[0][1] == 1) == early for plan in e["optima"])
    for i, starts, cost, claims in paths:
        if i == 0 and (starts[1] == 1) != early:
            continue
        if early and i != 0 and ("Y", 2) in claims:
            continue  # E1 alone consumes this arrival row.
        t = min(t for s, t in claims if s == section)
        assert t >= 2
        assert t + sum(v for u, v in [(3, 6), (5, 4), (7, 2)] if (section, u) in claims) >= 8
        assert starts[2] >= t + (1 if not early else (0 if i < 2 else 2))
    assert 4 * 8 - (6 + 4 + 2) + 4 - 14 == 10
print("Both children of the first-entry split have LP = IP = 100 minutes", flush=True)

sop = load("sop")
rows = [tuple(r) for r in sop["rows"]]
assert set(rows) == set.union(*(s for _, _, _, s in paths)) and len(rows) == 57
ids = [[rows.index(r) for r in s] for _, _, _, s in paths]


def verify_value(mu, rho, q, argmin):
    # Rebuild an exact search independently, using nonnegative *incremental* overlap costs.
    scale = lcm(q.denominator, rho.denominator, *(v.denominator for v in mu))
    price = [int(v * scale) for v in mu]
    r = int(rho * scale)
    target = int(q * scale)
    assert min(price) >= 0 and r >= 0

    # For zero load, slack 0 or 1. For positive load, slack 0 suffices.
    def term(j, n):
        return min(price[j] * (n + s - 1) + r * (n + s - 1) ** 2 for s in [0, 1])

    load = Counter(j for i in argmin for j in ids[i])
    assert [paths[i][0] for i in argmin] == list(range(4))
    assert sum(paths[i][2] * scale for i in argmin) + sum(term(j, load[j]) for j in range(len(rows))) == target
    initial = [term(j, 0) for j in range(len(rows))]
    moves = [[term(j, n + 1) - term(j, n) + initial[j] for n in range(4)] for j in range(len(rows))]
    assert all(min(x) >= 0 for x in moves)
    menus = [[] for _ in range(4)]
    for k, (i, _, c, _) in enumerate(paths):
        menus[i].append((scale * c - sum(initial[j] for j in ids[k]), ids[k]))
    menus = [sorted(menus[k]) for k in (3, 2, 1, 0)]
    left = [sum(menu[0][0] for menu in menus[i:]) for i in range(5)]
    counts = [0] * len(rows)

    def visit(i, total):
        if total + left[i] >= target:
            return
        assert i < 4, "witness beaten"
        for base, claim in menus[i]:
            if total + base + left[i + 1] >= target:
                break
            val = total + base + sum(moves[j][counts[j]] for j in claim)
            if val + left[i + 1] >= target:
                continue
            for j in claim:
                counts[j] += 1
            visit(i + 1, val)
            for j in claim:
                counts[j] -= 1

    visit(0, sum(initial))


for b in sop["breakpoints"]:
    verify_value(list(map(F, b["mu"])), F(b["rho"]), F(b["value"]), b["argmin"])
for u in sop["upper"]:
    n = [Counter(j for i in p for j in ids[i]) for p in u["ids"]]
    assert all([paths[i][0] for i in p] == list(range(4)) for p in u["ids"])
    assert max((n[0] + n[1]).values()) <= 2
    assert sum(paths[i][2] for p in u["ids"] for i in p) == 2 * u["intercept"]
    assert sum(k * (k - 1) for load in n for k in load.values()) == 2 * u["slope"]
print("Joint multiplier envelope certificates verified", flush=True)
for key, record in sop["fixed"].items():
    for r, q, p in record["points"] + record["trace"]:
        verify_value(list(map(F, record["mu"])), F(r), F(q), p)
    print(key, "fixed-price values verified", flush=True)

# Fill every unused row. The resulting affine functions are global upper witnesses.
for name, selection, slope in [("LP", [0, 220, 470, 579], 1), ("balanced", [0, 220, 449, 569], 2)]:
    record = sop["fixed"][name]
    assert [paths[i][0] for i in selection] == list(range(4))
    n = Counter(j for i in selection for j in ids[i])
    assert sum(paths[i][2] for i in selection) + sum(F(record["mu"][j]) * (v - 1) for j, v in n.items()) == 8
    assert sum((v - 1)**2 for v in n.values()) == slope
    points = {F(p): F(q) for p, q, _ in record["points"]}
    assert points[0] == 8 and points[F(2, slope)] == 10
print("Fixed LP-optimal multiplier envelopes verified", flush=True)
