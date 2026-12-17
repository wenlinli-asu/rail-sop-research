"""Full path master on the data lattice, with exact support clique separation."""

from itertools import combinations_with_replacement, permutations
import networkx as nx
import numpy as np
from scipy.optimize import linprog


def build(ready, T=9, run=1, h=1, g=1):
    paths, claims = [], []
    for k, r in ready.items():
        for d in combinations_with_replacement(range(T - 3 * run - r + 1), 3):
            starts = tuple(r + i * run + s for i, s in enumerate(d))
            paths.append((k, starts, d[-1]))
            line = "AXYB" if k.startswith("E") else "BYXA"
            use = set()
            for i, t in enumerate(starts):
                section = "".join(sorted(line[i : i + 2], key="AXYB".index))
                use.update((section, u) for u in range(t, t + run + h))
                if i < 2:
                    use.update((line[i + 1], u) for u in range(t + run, t + run + g))
            claims.append(use)
    rows = sorted(set.union(*claims))
    H = np.array([[r in s for r in rows] for s in claims], np.uint8)
    D = np.array([[p[0] == k for p in paths] for k in ready], np.uint8)
    adj = (H @ H.T + D.T @ D) > 0
    np.fill_diagonal(adj, False)
    return paths, rows, H, D, adj


def master(data):
    paths, rows, H, D, adj = data
    c = [p[-1] for p in paths]
    groups = [np.flatnonzero(row) for row in D]
    cuts, hist = [], []
    while True:
        A = np.vstack([H.T, *cuts])
        sol = linprog(c, A, np.ones(len(A)), D, np.ones(len(D)), method="highs")
        assert sol.success, sol.message
        hist.append(sol.fun)
        if len(hist) == 1:
            base = sol
        support = np.flatnonzero(sol.x > 1e-8)
        graph = nx.from_numpy_array(adj[np.ix_(support, support)])
        violated = [support[q] for q in nx.find_cliques(graph) if sol.x[support[q]].sum() > 1 + 1e-8]
        if not violated:
            return base, sol, cuts, hist
        for q in violated:
            for order in permutations(groups):
                mask = adj[q].all(0)
                selected = np.zeros(len(paths), bool)
                selected[q] = True
                for group in order:
                    ids = group[mask[group]]
                    if len(ids):
                        selected[ids] = True
                        mask &= adj[ids].all(0)
                if not any(np.array_equal(selected, t) for t in cuts):
                    cuts.append(selected)


def enum(data):
    paths, rows, H, D, adj = data
    c = np.array([p[-1] for p in paths])
    i, j, k = [np.flatnonzero(row) for row in D]
    best, count = np.inf, 0
    for a in i:
        for b in j[~adj[a, j]]:
            choices = k[~(adj[a, k] | adj[b, k])]
            count += len(choices)
            if not len(choices):
                continue
            cost = c[a] + c[b] + c[choices]
            best = min(best, cost.min())
    return int(best), count


def b2():
    import json
    from pathlib import Path

    data = json.loads(Path(__file__).with_name("instance.json").read_text())
    assert data["eastbound"] == list("AXYB")
    step = data["step_min"]
    times = list(data["ready_min"].values()) + [
        data[k] for k in ("horizon_min", "run_min", "post_exit_min", "arrival_gap_min")
    ]
    assert all(t % step == 0 for t in times)
    return build({k: r // step for k, r in data["ready_min"].items()}, *(t // step for t in times[-4:]))
