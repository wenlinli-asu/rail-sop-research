"""Minimize rho for attainment of the IP on the LP-optimal face. Check by exact slack separation."""

from fractions import Fraction as F
import numpy as np
from audit_sop import rows, H, D, paths, cost, exact
from scipy.optimize import linprog


def solve():
    n = len(rows)
    a = np.c_[-H.astype(float), D.T, np.zeros(len(paths))]
    b = cost.copy()
    eq = np.r_[-np.ones(n), np.ones(4), 0]
    for k in range(100):
        sol = linprog(
            np.eye(n + 5)[-1], a, b, [eq], [8], bounds=[(0, None)] * n + [(None, None)] * 4 + [(0, None)]
        )
        assert sol.success
        mu = [F(float(x)).limit_denominator(10000) for x in sol.x[:n]]
        rho = F(float(sol.x[-1])).limit_denominator(10000)
        q, p, _ = exact(mu, rho)
        print(k, rho, q, p, flush=True)
        if q == 10:
            assert exact(mu, F(0))[0] == 8
            print("nonzero", [(r, str(v)) for r, v in zip(rows, mu) if v])
            print(
                "dual",
                [
                    (j, str(F(float(v)).limit_denominator()))
                    for j, v in enumerate(sol.ineqlin.marginals)
                    if v < -1e-8
                ],
                sol.eqlin.marginals,
            )
            return
        residual = [int(x) - 1 if x else -int(y > rho) for x, y in zip(H[p].sum(0), mu)]
        a = np.vstack([a, np.r_[-np.array(residual), np.zeros(4), -sum(x * x for x in residual)]])
        b = np.r_[b, sum(cost[p]) - 10]
    raise RuntimeError


if __name__ == "__main__":
    solve()
