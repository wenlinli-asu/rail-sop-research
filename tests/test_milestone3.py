"""Fast checks of the Milestone 3 numbers (integrated benchmarks I1, I2). Run from the repository root:
    python -m pytest -q tests
The I1 SOP point (exact grouped DP, about 35 s and 1.5 GB) runs only with E3_SLOW=1.
"""
import os, sys
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "experiments", "E2_blocking"), os.path.join(ROOT, "experiments"), ROOT]
sys.dont_write_bytecode = True
from e2_lib import core, grouped_dp, stage_counts                     # noqa: E402
from sop_lib import to_code                                           # noqa: E402
from milp import solve_highs                                          # noqa: E402
from adapters import integrated as I                                  # noqa: E402

GROUPS_I1 = [["yard a", "kab", "kac", "kad", "train ab", "train ac", "train ad"], ["yard b", "kbc", "kbd", "train bc", "train bd"],
             ["yard c", "kcd", "train cd"]]


@pytest.fixture(scope="module")
def i1():
    P, meta = I.build_i1(); z, _, mu = core.dw_lp(P); L, _ = core.lagrangian(P, mu)
    return P, z, mu, L


@pytest.fixture(scope="module")
def i2():
    P, meta = I.build_i2(); z, _, mu = core.dw_lp(P); L, _ = core.lagrangian(P, mu)
    return P, z, mu, L


def test_i1_size_and_rows(i1):
    P = i1[0]
    fam = {}
    for _, r in P.R: fam[r.split(":")[0]] = fam.get(r.split(":")[0], 0) + 1
    assert (len(P.cols), len(P.R)) == (68, 71)
    assert fam == {"f": 15, "min": 6, "handle": 1, "link": 1, "cell": 24, "sv": 6, "tf": 18}


def test_i1_lp_ip(i1):
    P, z, mu, L = i1
    assert z == pytest.approx(681471.4285714, abs=1e-3)
    assert L == pytest.approx(z, abs=1e-3)
    r = solve_highs(P, True, 120)
    assert r["obj"] == pytest.approx(709400.0)
    assert {"train ab:dep 12 arr 15", "train bc:dep 00 arr 05", "train cd:dep 12 arr 16"} <= set(r["sel"]) or \
           {"train ab:dep 00 arr 03", "train bc:dep 12 arr 17", "train cd:dep 00 arr 04"} <= set(r["sel"])   # two mirror optima


def test_blocking_layer_is_upstream_example5():
    P = I.build_i1(trains=False)[0]
    assert core.dw_lp(P)[0] == pytest.approx(513508.2417582418, abs=1e-3)


def test_i2_table9_and_gap(i2):
    P, z, mu, L = i2
    assert z == pytest.approx(53.75) and solve_highs(P, True, 60)["obj"] == pytest.approx(54.0)
    assert float(mu[0]) == pytest.approx(3.0)                        # the request row R2 is priced at Delta = 3
    assert [I.W(n) for n in (0, 12, 16, 28)] == [0.0, 6.0, 24.0, 126.0]


def test_i2_sop_gap_closing_and_states(i2):
    P, z, mu, L = i2
    rs = 54.0 - L
    assert rs == pytest.approx(0.25)
    for f, want in ((0.1, 53.775), (0.5, 53.875), (1.0, 54.0), (1.01, 54.0)):
        assert core.cumulative_dp(P, mu, to_code(f * rs))[0] == pytest.approx(want, abs=1e-9)   # upstream SOP kernel
    assert [s["states"] for s in stage_counts(P, mu, 0.0)] == [2, 4, 57]


@pytest.mark.skipif(os.environ.get("E3_SLOW") != "1", reason="slow: set E3_SLOW=1")
def test_i1_sop_exact_grouped_dp(i1):
    P, z, mu, L = i1
    rs = 709400.0 - L
    g = grouped_dp(P, mu, to_code(0.5 * rs), GROUPS_I1, max_states=1_500_000)
    assert g["complete"] and g["q"] == pytest.approx(695435.7142857, abs=1e-3)
