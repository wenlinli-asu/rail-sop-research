"""SOP in ten-minute cost units. Unrestricted prices reduce to mu=lambda+rho."""

from fractions import Fraction as F
import numpy as np
from scipy.optimize import linprog
from graph import b2

paths, rows, H, D, adj = b2()
c = np.array([p[-1] for p in paths])
A, B, C, E = [np.flatnonzero(d) for d in D]
pair = (H @ H.T).astype(int)
ones = np.ones(len(rows), dtype=int)


def separate(lam, rho, goal=10, batch=32):
    # Exact search with nonnegative remaining pair costs. A zero excess means goal is attained or exceeded.
    val = c + H @ lam
    ce = val[C, None] + val[E] + 2 * rho * pair[np.ix_(C, E)]
    pc = pair[:, C]
    pe = pair[:, E]
    ab = val[A, None] + val[B] + 2 * rho * pair[np.ix_(A, B)]
    upper = goal + sum(lam)
    answers = []
    for k in np.argsort(ab, axis=None):
        i, j = divmod(int(k), len(B))
        if ab[i, j] + ce.min() >= upper:
            break
        a, b = A[i], B[j]
        matrix = ce + 2 * rho * ((pc[a] + pc[b])[:, None] + pe[a] + pe[b]) + ab[i, j]
        if matrix.min() >= upper:
            continue
        ids = np.argpartition(matrix.ravel(), batch - 1)[:batch]
        for pos in ids:
            t, u = divmod(int(pos), len(E))
            if matrix[t, u] < upper:
                answers.append((matrix[t, u], tuple(map(int, (a, b, C[t], E[u])))))
        answers = sorted(answers)[:batch]
        if len(answers) == batch:
            upper = answers[-1][0]
    return [(float(x - sum(lam)), p) for x, p in answers]


def coeff(ids):
    n = H[list(ids)].sum(0).astype(int)
    return n - 1, int(n @ (n - 1)), int(c[list(ids)].sum())


def threshold():
    pool = {}
    for iteration in range(200):
        if not pool:
            lam = np.zeros(len(rows))
            rho = 0
        else:
            U = np.array([np.r_[r, v] for r, v, d in pool.values()])
            rhs = np.array([10 - d for r, v, d in pool.values()])
            sol = linprog(np.r_[0 * ones, 1], -U, -rhs, method="highs")
            assert sol.success
            lam, rho = sol.x[:-1], sol.x[-1]
        more = separate(lam, rho, goal=10 - 1e-7)
        print(iteration, len(pool), round(rho, 6), round(more[0][0], 6) if more else "done", flush=True)
        if not more:
            return (
                lam,
                rho,
                {p: F(float(-w)).limit_denominator() for p, w in zip(pool, sol.ineqlin.marginals) if w < -1e-8},
            )
        for _, p in more:
            pool[p] = coeff(p)
    raise RuntimeError("separation incomplete")


def maximize(rho):
    pool = {}
    for it in range(200):
        if not pool:
            lam, upper = 0 * ones, 10
        else:
            U = np.array([np.r_[-r, 1] for r, v, d in pool.values()])
            rhs = np.array([d + rho * v for r, v, d in pool.values()])
            sol = linprog(
                np.r_[0 * ones, -1], U, rhs, bounds=[(0, None)] * len(rows) + [(None, 10)], method="highs"
            )
            assert sol.success
            lam, upper = sol.x[:-1], sol.x[-1]
        more = separate(lam, rho, goal=upper - 1e-7)
        if not more:
            dual = {p: F(float(-w)).limit_denominator() for p, w in zip(pool, sol.ineqlin.marginals) if w < -1e-8}
            return lam, upper, dual, it
        for _, p in more:
            pool[p] = coeff(p)
    raise RuntimeError


if __name__ == "__main__":
    l, r, w = threshold()
    print([(row, str(F(float(v)).limit_denominator())) for row, v in zip(rows, l) if v > 1e-8])
    print("rho", F(float(r)).limit_denominator(), "dual", sum(w.values()), "weights", len(w))
    for p, f in w.items():
        print(p, f, coeff(p)[1:])

    for x in (0.5, 0.25, 0.75, 0.125):
        l, u, w, n = maximize(x)
        print(
            x, u, n, sum(f * coeff(p)[2] for p, f in w.items()), sum(f * coeff(p)[1] for p, f in w.items()), len(w)
        )
        print([(row, str(F(float(v)).limit_denominator())) for row, v in zip(rows, l) if v > 1e-8])
