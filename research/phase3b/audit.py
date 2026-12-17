"""Standard library exact verification of Phase 3A and strengthened root certificates."""

from fractions import Fraction as F
from itertools import combinations
from collections import Counter
from pathlib import Path
import json
import runpy
from dynamic import exact_aug

assert __debug__
base = Path("../phase3a_b2")
runpy.run_path(str(base / "verify.py"))
ready = (0, 2, 1, 3)
paths = []
for i, r in enumerate(ready):
    for a, b, c in combinations(range(r, 12), 3):
        section = (a, b, c) if i < 2 else (c, b, a)
        claims = {
            (s, t + d) for s, t in zip(("AX", "XY", "YB"), section) for d in (0, 1)
        }
        claims |= {("X", 1 + (a if i < 2 else b)), ("Y", 1 + (b if i < 2 else a))}
        paths.append((i, c - 2 - r, claims))
rows = set.union(*(p[2] for p in paths))


def clash(i, j):
    a, b = paths[i], paths[j]
    return i != j and (a[0] == b[0] or bool(a[2] & b[2]))


def no_odd_violation(vertices, weights, cap):
    # A parity double cover detects every violating odd closed walk by shortest paths.
    size = 2 * len(vertices)
    d = [[F(100)] * size for _ in range(size)]
    for i, a in enumerate(vertices):
        for j, b in enumerate(vertices):
            if clash(a, b):
                v = cap - weights[a] - weights[b]
                assert v >= 0
                d[2 * i][2 * j + 1] = d[2 * i + 1][2 * j] = v
    for k in range(size):
        for i in range(size):
            if d[i][k] >= cap:
                continue
            for j in range(size):
                if d[k][j] < cap:
                    d[i][j] = min(d[i][j], d[i][k] + d[k][j])
    assert all(d[i][i + 1] >= cap for i in range(0, size, 2))


def check(rec, mode):
    pi = list(map(F, rec["pi"]))
    w = {j: F(v) for j, v in rec["support"]}
    mu = {(s, t): F(v) for s, t, v in rec["physical"]}
    assert (
        len(pi) == 4
        and min(w.values()) > 0
        and mu.keys() <= rows
        and all(v >= 0 for v in mu.values())
    )
    for i in range(4):
        assert sum(v for j, v in w.items() if paths[j][0] == i) == 1
    for r in rows:
        assert sum(v for j, v in w.items() if r in paths[j][2]) <= 1

    def visit(q, mass):
        assert mass <= 1
        for k, j in enumerate(q):
            visit([u for u in q[k + 1 :] if clash(j, u)], mass + w[j])

    visit(list(w), F(0))
    if mode != "clique":
        assert sum(w.get(j, 0) for j in [10, 0, 364, 231, 220, 340, 340]) <= 2
    rank = [0, 10, 27, 85, 220, 231, 340, 364]
    if mode == "rank":
        assert sum(w.get(j, 0) for j in rank) <= 2
    if mode in ("holes", "wheels"):
        no_odd_violation(list(w), w, 1)
        if mode == "wheels":
            for h in w:
                no_odd_violation([j for j in w if clash(j, h)], w, 1 - w[h])
    prices = Counter()
    obj = sum(pi) - sum(mu.values())
    for rhs, q, hub, v in rec["cuts"]:
        assert rhs == 1 and hub is None and F(v) >= 0
        assert all(clash(i, j) for i, j in combinations(q, 2))
        for i in q:
            prices[i] += F(v)
        obj -= F(v)
    for j, (i, d, s) in enumerate(paths):
        assert pi[i] <= d + sum(mu.get(r, 0) for r in s) + prices[j]
    assert (
        obj == F(rec["value"]) == sum(paths[j][1] * v for j, v in w.items()) == F(55, 6)
    )
    print(mode, len(w), "positive columns, exact primal = dual =", obj)


for mode, rec in json.load(open("certificates/strength.json")).items():
    check(rec, mode)
sop = json.load(open(base / "certificates/sop.json"))
assert set(map(tuple, sop["rows"])) == rows
for b, p, q in zip(sop["breakpoints"], [0, F(1, 2), 1], [8, F(19, 2), 10], strict=True):
    mu = dict(zip(map(tuple, sop["rows"]), map(F, b["mu"]), strict=True))
    assert min(mu.values()) >= p == F(b["rho"]) and F(b["value"]) == q
    assert exact_aug(4, 12, mu, p, 10)[0] == q
    print("independent temporal augmented DP", p, q)
assert [(a["intercept"], a["slope"]) for a in sop["upper"]] == [(8, 3), (9, 1)]
for k in [1, 2, 5, 10]:
    for s in range(12 * k):
        rounded = [(s - j + k - 1) // k for j in range(k)]
        assert sum(rounded) == s
        for L in [1, 2]:
            for j, a in enumerate(rounded):
                for t in range(14):
                    assert (a <= t < a + L) == (s <= k * t + j < s + k * L)
    print("window sampling OK, minutes per row", 10 // k)
