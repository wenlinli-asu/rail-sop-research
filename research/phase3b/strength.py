"""Uncapped separation on the 589-column B2 master. Independent of timed runs."""

from fractions import Fraction as F
from itertools import permutations
from pathlib import Path
import json
import sys
import networkx as nx
import numpy as np
from scipy.optimize import linprog

sys.path.insert(0, "../phase3a_b2")
from graph import b2, master

paths, rows, H, D, adj = b2()
cost = [p[-1] for p in paths]
groups = [np.flatnonzero(d) for d in D]
rat = lambda x: F(float(x)).limit_denominator(10**6)


def close(initial, mode):
    store = {}

    def add(q, rhs=1, hub=None):
        a = np.zeros(len(paths), dtype=int)
        a[list(q)] = 1
        if hub is not None:
            a[hub] = rhs
        store[a.tobytes()] = (
            a,
            rhs,
            list(map(int, q)),
            None if hub is None else int(hub),
        )

    for c in initial:
        add(np.flatnonzero(c))
    if mode != "clique":
        add([10, 0, 364, 231, 220], 2, 340)
    if mode == "rank":
        add([0, 10, 27, 85, 220, 231, 340, 364], 2)
    while True:
        cuts = list(store.values())
        A = np.vstack([H.T] + [c[0] for c in cuts])
        rhs = [1] * len(rows) + [c[1] for c in cuts]
        sol = linprog(cost, A, rhs, D, np.ones(4), method="highs")
        assert sol.success
        w = {int(j): rat(x) for j, x in enumerate(sol.x) if x > 1e-8}
        g = nx.Graph()
        g.add_nodes_from(w)
        g.add_edges_from((i, j) for i in w for j in w if i < j and adj[i, j])
        wt = lambda q: sum(w[j] for j in q)
        for clique in nx.find_cliques(g):
            if wt(clique) <= 1:
                continue
            for perm in permutations(groups):
                q = list(clique)
                mask = adj[q].all(0)
                for group in perm:
                    more = group[mask[group]]
                    if len(more):
                        q.extend(more)
                        mask &= adj[more].all(0)
                add(q)
        holes = wheels = 0
        if mode in ("holes", "wheels") and len(store) == len(cuts):
            for rim in nx.chordless_cycles(g):
                k = len(rim) // 2
                if len(rim) % 2 == 0 or k < 2:
                    continue
                holes += 1
                if wt(rim) > k:
                    add(rim, k)
                if mode == "wheels":
                    for hub in nx.common_neighbors(g, rim[0], rim[1]):
                        if all(adj[j, hub] for j in rim):
                            wheels += 1
                            if wt(rim) + k * w[hub] > k:
                                add(rim, k, hub)
        print(
            mode,
            len(w),
            len(cuts),
            sol.fun,
            "new",
            len(store) - len(cuts),
            "holes/wheels",
            holes,
            wheels,
            flush=True,
        )
        if len(store) == len(cuts):
            break
    pi = list(map(rat, sol.eqlin.marginals))
    prices = [(i, rat(-v)) for i, v in enumerate(sol.ineqlin.marginals) if v < -1e-9]
    val = sum(pi) - sum(rhs[i] * v for i, v in prices)
    assert val == sum(w[j] * cost[j] for j in w)
    assert all(
        cost[j] + sum(int(A[i, j]) * v for i, v in prices)
        >= pi[int(np.argmax(D[:, j]))]
        for j in range(len(cost))
    )
    return dict(
        value=str(val),
        support=list(w.items()),
        pi=pi,
        physical=[(*rows[i], v) for i, v in prices if i < len(rows)],
        cuts=[(*cuts[i - len(rows)][1:], v) for i, v in prices if i >= len(rows)],
        generated=len(cuts),
        holes=holes,
        wheels=wheels,
    )


if __name__ == "__main__":
    initial = master((paths, rows, H, D, adj))[2]
    results = {
        mode: close(initial, mode)
        for mode in ("clique", "one", "holes", "wheels", "rank")
    }
    Path("certificates/strength.json").write_text(json.dumps(results, default=str))
