"""Rational certificates for both full-column LPs and the conflict-graph obstruction."""

from collections import Counter
from fractions import Fraction as F
from itertools import combinations
from pathlib import Path
import json
import networkx as nx
import numpy as np
from graph import b2, master


def rat(x):
    return F(float(x)).limit_denominator(100000)


def certificate(data, sol, cuts=None):
    paths, rows, H, D, adj = data
    check_cliques = cuts is not None
    cuts = cuts or []
    mu = list(map(rat, -sol.ineqlin.marginals))
    pi = list(map(rat, sol.eqlin.marginals))
    primal = {i: rat(x) for i, x in enumerate(sol.x) if x > 1e-8}
    value = sum(paths[i][2] * w for i, w in primal.items())
    assert all(x >= 0 for x in mu)
    assert all(sum(w * int(d[i]) for i, w in primal.items()) == 1 for d in D)
    assert all(sum(w * int(r[i]) for i, w in primal.items()) <= 1 for r in H.T)
    assert value == sum(pi) - sum(mu)
    nonzero = [(j, v) for j, v in enumerate(mu) if v]
    mat = np.vstack([H.T, *cuts])
    for i, p in enumerate(paths):
        assert p[2] + sum(v for j, v in nonzero if mat[j, i]) >= pi[D[:, i].argmax()]
    # Check every added inequality, even if its final multiplier is zero.
    for cut in cuts:
        ids = np.flatnonzero(cut)
        assert adj[np.ix_(ids, ids)].sum() == len(ids) * (len(ids) - 1)
        assert not adj[ids].all(0).any()
    if check_cliques:
        ids = list(primal)
        support = nx.from_numpy_array(adj[np.ix_(ids, ids)])
        assert all(sum(primal[ids[i]] for i in q) <= 1 for q in nx.find_cliques(support))
    return dict(
        value=str(value),
        support=[[i, str(v)] for i, v in primal.items()],
        train_prices=list(map(str, pi)),
        row_prices=[[*rows[j], str(v)] for j, v in nonzero if j < len(rows)],
        clique_prices=[[np.flatnonzero(mat[j]).tolist(), str(v)] for j, v in nonzero if j >= len(rows)],
    )


def obstruction(data, cert):
    ids, weights = zip(*cert["support"])
    w = list(map(F, weights))
    G = nx.from_numpy_array(data[-1][np.ix_(ids, ids)])
    cliques = list(nx.find_cliques(G))

    def weight(q):
        return sum(w[i] for i in q)

    assert max(map(weight, cliques)) == 1
    comp = nx.complement(G)
    stable = list(nx.find_cliques(comp))
    holes = [q for q in nx.chordless_cycles(G) if len(q) >= 5 and len(q) % 2]
    anti = [q for q in nx.chordless_cycles(comp) if len(q) >= 7 and len(q) % 2]
    assert all(weight(q) <= len(q) // 2 for q in holes)
    assert all(weight(q) <= 2 for q in anti)
    wheels = [
        (q, i)
        for q in holes
        if len(q) == 5
        for i in G
        if all(G.has_edge(i, j) for j in q) and weight(q) + 2 * w[i] > 2
    ]
    rim, hub = wheels[0]
    wheel = dict(rim=[ids[j] for j in rim], hub=ids[hub], mass=str(weight(rim) + 2 * w[hub]), count=len(wheels))
    # Look for a violated rank-two set. A clique already excludes a rank-one violation.
    for size in range(5, len(ids) + 1):
        for q in combinations(G, size):
            if weight(q) > 2 and max(len(set(q).intersection(t)) for t in stable) == 2:
                return dict(
                    support_cliques=len(cliques),
                    stable_sizes=dict(Counter(map(len, stable))),
                    holes=dict(Counter(map(len, holes))),
                    antiholes=dict(Counter(map(len, anti))),
                    wheel=wheel,
                    rank_two=[ids[i] for i in q],
                    mass=str(weight(q)),
                    edges=[[ids[i], ids[j]] for i, j in G.subgraph(q).edges],
                )
    raise AssertionError("no rank-two witness")


if __name__ == "__main__":
    data = b2()
    base, cq, cuts, hist = master(data)
    lp = certificate(data, base)
    full = certificate(data, cq, cuts)
    graph = obstruction(data, full)
    print("objectives", hist, "maximal cuts", len(cuts))
    for z in (lp, full):
        print(z["value"], "active cliques", len(z["clique_prices"]))
        for i, w in z["support"]:
            print(i, data[0][i], w)
    print(graph)
    Path("certificates/master.json").write_text(
        json.dumps(
            dict(lp=lp, clique=full, graph=graph, rounds=hist, maximal_cuts=len(cuts)), separators=(",", ":")
        )
        + "\n"
    )
