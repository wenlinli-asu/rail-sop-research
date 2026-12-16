"""Fast regression checks (about 20 s): pytest -q test_phase2.py"""
from fractions import Fraction as F
import numpy as np
from model import *
import cliques, dp, enumerate_all, master_lp, milp

EXPECT = dict(one_train=(0, 0), simultaneous=(20, 20), offset5=(20, 25), meet10=(20, 30), offset20=(20, 20), extra_X=(20, 30), extra_Y=(20, 20), by50=(30, 30), by49=(None, None), third_train=(None, None))
def near(a, b): return (a is None and b is None) or (a is not None and b is not None and abs(a - b) < 1e-6)

def test_exact_methods_agree():
    for k, (lp, ip) in EXPECT.items():
        e, d = enumerate_all.solve(CASES[k]), dp.solve(CASES[k])
        assert e["z"] == d["z"] == ip and e["n_feasible"] == d["n_feasible"]
        assert near(milp.solve(CASES[k])["z"], ip) and near(milp.solve(CASES[k], relax=True)["z"], lp)

def test_lp_certificate_exact():
    h = F(1, 2); w = {("E", (0, 10, 20)): h, ("E", (20, 30, 40)): h, ("W", (10, 20, 30)): h, ("W", (30, 40, 50)): h}
    assert master_lp.primal_value(M, w) == 20 == master_lp.dual_value(M, {(("sec", "XY"), 29): F(10), (("sec", "YB"), 29): F(10)})[0]

def test_cliques_close_gap():
    r = cliques.loop(M, ("F2",)); assert r["exact"][0] == 30
    assert abs(cliques.loop(M, ("F1",))["z"] - 70 / 3) < 1e-6

def test_zhou_zhong_gap_is_min_g_h():
    for g in (0, 3, 10, 15):
        I = vary(places=(("X", 2), ("Y", 2)), g_arr=g); assert near(milp.solve(I, relax=True)["z"], 20); assert enumerate_all.solve(I)["z"] == 20 + min(g, 10)
