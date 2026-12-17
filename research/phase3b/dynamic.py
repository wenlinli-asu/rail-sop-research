"""Integral time-lattice DPs. All costs here are in ten-minute units."""

from itertools import product
from math import lcm
from fractions import Fraction as F


def exact_aug(n, T, price, p, cap, check=lambda: None):
    """Exact SOP DP. Directional counts suffice at the unbranched root."""
    m = n // 2
    den = lcm(p.denominator, *(v.denominator for v in price.values()))
    P = int(p * den)
    tables = {}
    for key, u in price.items():
        a = int(u * den)
        assert a >= 0 and P >= 0
        table = [
            min(a * (k + s - 1) + P * (k + s - 1) ** 2 for s in (0, 1))
            for k in range(n + 1)
        ]
        tables[key] = [v - table[0] for v in table]
    zero = [0] * (n + 1)
    start = sum(min(0, P - int(u * den)) for u in price.values())
    # Precharge all empty rows. Complete each section row once its second contribution is known.
    labels = {(0,) * 9: start}
    sizes = []
    best = cap * den  # a feasible schedule with filling slacks
    for t in range(T):
        check()
        layer = {}
        due = min(m, (t + 2) // 2), min(m, (t + 1) // 2)
        A, B, C, X, Y = [
            tables.get((k, t + (k in ("X", "Y"))), zero)
            for k in ("AX", "XY", "YB", "X", "Y")
        ]
        for state, cost in labels.items():
            a, b, c, d, e, f, l, h, r = state
            free = (due[0] - a, a - b, b - c, due[1] - d, d - e, e - f)
            wait = sum(free)
            for i, j, k, u, v, w in product(*(range(x + 1) for x in free)):
                x, y, z = i + w, j + v, k + u
                val = (
                    cost
                    + (wait - x - y - z) * den
                    + A[l + x]
                    + B[h + y]
                    + C[r + z]
                    + X[i + v]
                    + Y[j + u]
                )
                if val >= best:
                    continue
                q = a + i, b + j, c + k, d + u, e + v, f + w, x, y, z
                if any(q[s] < m and t >= T - 3 + s % 3 for s in range(6)):
                    continue
                if val < layer.get(q, best):
                    layer[q] = val
        labels = layer
        sizes.append(len(labels))
    for q, val in labels.items():
        assert q[2] == q[5] == m
        best = min(
            best,
            val
            + sum(
                tables.get((s, T), zero)[z] for s, z in zip(("AX", "XY", "YB"), q[-3:])
            ),
        )
    return F(best, den), sizes


def aggregate(n, T, p):
    """Relax to one anonymous section and a possible Y conflict, mu=p on all rows."""

    def section(first):
        # number dispatched, starts in previous slot
        layer = {(0, 0): 0}
        for t in range(first, T):
            nxt = {}
            for (k, prev), v in layer.items():
                for x in range(n - k + 1):
                    l = prev + x
                    val = v + t * x + p * l * (l - 1)
                    if val < nxt.get((k + x, x), 10**12):
                        nxt[k + x, x] = val
            layer = nxt
        return min(v + p * x * (x - 1) for (k, x), v in layer.items() if k == n)

    late, early = section(2), section(1)
    return min(late, early + 2 * p) - n * (n + 1) // 2, (late, early)


def joint(n, T, cap, check, record):
    """Hard-capacity DP with labelled trains and an admissible remaining-wait bound."""
    routes = [(0, 1, 2) if i % 2 == 0 else (2, 1, 0) for i in range(n)]
    states = {((0,) * n, 0): 0}
    for t in range(T):
        layer = {}
        for step, ((q, prev), cost) in enumerate(states.items()):
            if step % 256 == 0:
                check()
            groups = [[], [], []]
            for i, k in enumerate(q):
                if i <= t and k < 3:
                    groups[routes[i][k]].append(i)
            eligible = sum(map(len, groups))
            for moves in product(
                *(
                    [
                        [None] if prev >> j & 1 else [None] + g
                        for j, g in enumerate(groups)
                    ]
                )
            ):
                go = [i for i in moves if i is not None]
                v = cost + eligible - len(go)
                if v >= cap or len(
                    {q[i] + 1 if i % 2 == 0 else 2 - q[i] for i in go}
                ) != len(go):
                    continue
                a = list(q)
                for i in go:
                    a[i] += 1
                if min(a) + T - t - 1 < 3:
                    continue
                key = (
                    tuple(a),
                    sum(1 << j for j, i in enumerate(moves) if i is not None),
                )
                if v < layer.get(key, cap):
                    layer[key] = v
                    if len(layer) > 200000:
                        raise MemoryError("layer guard")
        states = layer
        record(t + 1, len(states), min(states.values(), default=cap))
        if not states:
            return cap
    return min(states.values(), default=cap)
