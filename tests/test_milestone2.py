"""Fast checks of the Milestone 2 numbers (Example 5, public). Run from the repository root:  python -m pytest -q tests"""
import os, sys
import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "experiments", "E2_blocking"), os.path.join(ROOT, "experiments"), ROOT]
sys.dont_write_bytecode = True
from e2_lib import core, grouped_dp, stage_counts                     # noqa: E402
from sop_lib import to_code                                           # noqa: E402
from milp import solve_highs                                          # noqa: E402
from sop.apps import blocking4                                        # noqa: E402  (upstream, unchanged)

GROUPS = [["yard a", "kab", "kac", "kad"], ["yard b", "kbc", "kbd"], ["yard c", "kcd"]]


@pytest.fixture(scope="module")
def x1():
    P = blocking4.build(1.0); z, _, mu = core.dw_lp(P); L, _ = core.lagrangian(P, mu)
    return P, z, mu, L


def test_lp_ip(x1):
    P, z, mu, L = x1
    assert z == pytest.approx(513508.2417582418, abs=1e-3)
    assert L == pytest.approx(z, abs=1e-3)                            # classical LR at the LP duals = z_LP
    assert solve_highs(P, True, 120)["obj"] == pytest.approx(556000.0)


def test_sop_gap_closing(x1):
    P, z, mu, L = x1
    rs = 556000.0 - L                                                 # rho*_paper, delta = 1
    assert rs == pytest.approx(42491.758, abs=1e-2)
    for f, want in ((0.1, 530174.1758), (0.5, 551089.2857), (1.0, 556000.0)):
        q, sel, st = core.cumulative_dp(P, mu, to_code(f * rs))      # upstream SOP kernel
        assert q == pytest.approx(want, abs=1e-3)
    g = grouped_dp(P, mu, to_code(0.5 * rs), GROUPS)                   # grouped DP agrees with cumulative_dp
    assert g["complete"] and g["q"] == pytest.approx(551089.2857, abs=1e-3)


def test_joint_state_never_merges(x1):
    P, z, mu, L = x1
    sc = stage_counts(P, mu, 0.0, budget_s=60, max_states=100_000)
    assert [s["states"] for s in sc] == [2, 6, 30, 60, 180, 360, 2880, 11520, 23040]
    assert sc[-1]["cumulative"] == 38079                              # upstream cumstate_ex5.py: 38,078 + empty start


def test_tree_has_no_layers(x1):
    assert len(core.row_layers(x1[0])) == 0          # no '=' rows with rhs 1: core.tree has nothing to branch on


def test_x2_closes_by_quarter_rho_star():
    P = blocking4.build(2.0); z, _, mu = core.dw_lp(P); L, _ = core.lagrangian(P, mu)
    rs = 1194000.0 - L
    assert z == pytest.approx(986842.1052631579, abs=1e-3)
    assert core.cumulative_dp(P, mu, to_code(0.25 * rs))[0] == pytest.approx(1194000.0, abs=1e-3)
