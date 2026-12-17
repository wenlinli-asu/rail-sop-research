"""Exact capacity-slack minima, independent of the multiplier search in penalty.py."""

from fractions import Fraction as F
from math import lcm
from pathlib import Path
import sys
import json
import numpy as np
from graph import b2

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "upstream/second-order-pricing"))
from sop import core

paths, rows, H, D, _ = b2()
A, B, C, E = [np.flatnonzero(d) for d in D]
cost = np.array([p[-1] for p in paths], np.int64)
H = H.astype(np.int64)
P = core.Problem(
    "B2",
    [
        core.Column(k, float(c), h=tuple((rows[i], 1) for i in np.flatnonzero(h)), name=f"{k}{s}")
        for (k, s, c), h in zip(paths, H)
    ],
    caps=dict.fromkeys(rows, 1),
)


def exact(mu, rho):
    """Price in slots. Integer arithmetic on a common denominator, checked with upstream row_term.
    For prefix A,B the remaining two binary row incidences have an exact bilinear expansion.
    Nonnegative cross increments give safe pruning, including on rows left empty by both trains.
    """
    den = lcm(rho.denominator, *(u.denominator for u in mu))
    v = np.array([int(u * den) for u in mu], dtype=np.int64)
    r = int(rho * den)
    assert min(v) >= 0 and r >= 0 and max(max(v), r, den) < 10**10
    table = np.stack([np.minimum(0, r - v), v * 0, v + r, 2 * v + 4 * r, 3 * v + 9 * r])
    for m in range(5):
        for i, u in enumerate(mu):
            assert abs(core.row_term(m, 1, "<=", float(u), 2 * float(rho))[0] - table[m, i] / den) < 1e-8
    d1 = np.diff(table, axis=0)
    d2 = np.diff(d1, axis=0)
    assert d2.min() >= 0 and d1.min() >= 0
    cols = np.arange(len(rows))
    ab = H[A, None, :] + H[B]
    prefix = (cost[A, None] + cost[B]) * den + table[ab, cols].sum(2)
    # Every C,E movement incurs at least its increment at zero load.
    cheap = cost * den + H @ d1[0]
    bound = cheap[C].min() + cheap[E].min()
    best = 10**15
    choices = 0
    for ij in np.argsort(prefix, axis=None):
        i, j = divmod(int(ij), len(B))
        if prefix[i, j] + bound >= best:
            break
        n = ab[i, j]
        w = d1[n, cols]
        lc = cost[C] * den + H[C] @ w
        le = cost[E] * den + H[E] @ w
        if prefix[i, j] + lc.min() + le.min() >= best:
            continue
        a = np.flatnonzero(prefix[i, j] + lc + le.min() < best)
        b = np.flatnonzero(prefix[i, j] + le + lc.min() < best)
        joint = prefix[i, j] + lc[a, None] + le[b] + (H[C[a]] * d2[n, cols]) @ H[E[b]].T
        choices += joint.size
        if joint.min() < best:
            x, y = np.unravel_index(joint.argmin(), joint.shape)
            best = int(joint[x, y])
            sel = list(map(int, [A[i], B[j], C[a[x]], E[b[y]]]))
    q = F(best, den)
    assert abs(core.al_value(P, sel, np.array(mu, float), 2 * float(rho)) - float(q)) < 1e-8
    return q, sel, choices


def prices(sparse):
    return [F(sparse.get(row, 0)) for row in rows]


def critical(mu):
    # Each minimizing selection and its minimizing slack give an affine upper witness.
    rho = F(0)
    trace = []
    while True:
        q, p, _ = exact(mu, rho)
        trace.append([str(rho), str(q), p])
        if q == 10:
            return rho, trace
        n = H[p].sum(0)
        slope = sum((int(a) - 1) ** 2 if a > 0 else int(m > rho) for a, m in zip(n, mu))
        assert slope > 0 and q < 10
        rho += (10 - q) / slope


def mix(ids, expected):
    # Common slack-free choices are upper witnesses for every mu >= 0.
    load = [H[p].sum(0) for p in ids]
    assert np.all(load[0] + load[1] <= 2)
    mean = F(sum(int(sum(cost[p])) for p in ids), 2)
    slope = F(sum(int(n @ (n - 1)) for n in load), 2)
    assert (mean, slope) == expected
    print("universal upper line", expected, ids)
    return dict(ids=ids, intercept=int(mean), slope=int(slope))


if __name__ == "__main__":
    lp = prices({(s, t): v for s in ("XY", "YB") for t, v in [(2, 3), (4, 2), (6, 1)]})
    half = prices({("XY", 4): F(1, 2), ("YB", 2): F(3, 2), ("YB", 4): 1, ("YB", 5): F(1, 2)})
    proof = []
    for rho, lam, expected in [(F(0), lp, 8), (F(1, 2), half, F(19, 2)), (F(1), prices({}), 10)]:
        mu = [v + rho for v in lam]
        q, p, n = exact(mu, rho)
        assert q == expected
        proof.append(dict(rho=str(rho), mu=list(map(str, mu)), value=str(q), argmin=p))
        print("breakpoint", rho, q, p, "last-pair evaluations", n, flush=True)
    upper = [
        mix([[0, 220, 470, 579], [34, 320, 340, 505]], (8, 3)),
        mix([[0, 220, 470, 579], [40, 330, 340, 505]], (9, 1)),
    ]
    balanced = prices(
        {
            (s, t): v
            for s in ("XY", "YB")
            for t, v in [(2, 2), (3, F(5, 4)), (4, 1), (5, 1), (6, F(1, 2)), (7, F(1, 2))]
        }
        | {("Y", 2): F(5, 4), ("Y", 4): F(1, 4)}
    )
    sensitivity = {}
    for name, mu in [("LP", lp), ("balanced", balanced), ("zero", prices({})), ("uniform", [F(1)] * len(rows))]:
        threshold, trace = critical(mu)
        vals = []
        for r in (F(0), F(1, 4), F(1, 2), F(3, 4), F(1), F(2)):
            q, p, n = exact(mu, r)
            vals.append([str(r), str(q), p])
        sensitivity[name] = dict(mu=list(map(str, mu)), threshold=str(threshold), trace=trace, points=vals)
        print(name, "threshold", threshold, "values", [z[1] for z in vals], flush=True)
    Path("certificates/sop.json").write_text(
        json.dumps(dict(rows=rows, breakpoints=proof, upper=upper, fixed=sensitivity), separators=(",", ":"))
        + "\n"
    )
