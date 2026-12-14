"""Fast checks of the Milestone 1 numbers (new). Run from the repository root:  python -m pytest -q tests"""
import os, subprocess, sys
import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "experiments"), ROOT]
sys.dont_write_bytecode = True
from sop_lib import core, to_code                                      # noqa: E402
from milp import solve_highs, solve_compact                            # noqa: E402
from adapters.timetabling import load_case, make_instance, build_problem, free_run   # noqa: E402

CASE04G = [("A", 0, [(1, 3), (2, 5), (3, 5)]), ("B", 0, [(1, 5), (2, 2), (3, 3)])]


@pytest.fixture(scope="module")
def g():
    inst = make_instance("case04g", CASE04G, headway=3)
    P = build_problem(inst, max_delay=8)
    z, _, mu = core.dw_lp(P)
    return inst, P, z, mu


def test_rho_convention():
    assert to_code(0.5) == 1.0                       # rho_code = 2 rho_paper


def test_upstream_pinned():
    sha = {"second-order-pricing": "72a2e4aec62296e89e86d61ab672b80cf78c7d96",
           "sop-vrptw-routeopt": "e42766570334fdc5ab8f01b07dd4ceb573cdb11f"}
    for name, want in sha.items():
        d = os.path.join(ROOT, "upstream", name)
        got = subprocess.run(["git", "-C", d, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
        assert got == want, f"{name} is at {got}, expected {want} (run: git submodule update --init)"


def test_case04_no_gap():
    inst = load_case("case04_two_trains_three_resources.json")
    assert sum(free_run(inst, j) for j in inst.jobs) == 30
    P = build_problem(inst, max_delay=8)
    z, _, _ = core.dw_lp(P)
    assert z == pytest.approx(38) and solve_highs(P, True)["obj"] == pytest.approx(38)


def test_case04g_lp_ip(g):
    inst, P, z, mu = g
    assert len(P.cols) == 330 and z == pytest.approx(30)
    assert solve_highs(P, True)["obj"] == pytest.approx(31)
    assert solve_compact(inst)["obj"] == pytest.approx(31)          # pool-free check
    L, _ = core.lagrangian(P, mu)
    assert L == pytest.approx(30)                                    # classical LR at the LP duals = z_LP


@pytest.mark.parametrize("frac,expect", [(0.0, 30.0), (0.5, 30.5), (1.0, 31.0), (1.01, 31.0)])
def test_case04g_sop_cumulative_dp(g, frac, expect):
    inst, P, z, mu = g
    rho_star = 31 - 30                                              # rho*_paper = (z_IP - L(mu)) / delta^2, delta = 1
    q, sel, st = core.cumulative_dp(P, mu, to_code(frac * rho_star))
    assert q == pytest.approx(expect)
    if frac > 1:                                                     # Prop 2: above rho* the minimizer is feasible
        assert P.feasible(sel) and P.objective(sel) == pytest.approx(31)


def test_case04g_screening_tail_bound(g):
    """A1: any plan with a column of own delay >= 31 has augmented value >= 23 + 31 - sum(mu b) = 46 > 31 at rho = 0."""
    inst, P, z, mu = g
    S = float(np.sum(mu * P.rhs))
    assert 23 + 31 - S >= 46 - 1e-9
