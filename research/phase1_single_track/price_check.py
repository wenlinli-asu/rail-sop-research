"""Check the analytical SOP witnesses with the original kernel. No joint optimization."""
from ast import literal_eval
import json
import numpy as np
from run import HERE, core, corridor
from experiments.sop_lib import to_code

data = json.loads((HERE / "cases.json").read_text())
w = json.loads((HERE / "witnesses.json").read_text())["meet10"]
p = corridor("meet10", data, data["defaults"] | data["cases"]["meet10"])
mu = np.zeros(len(p.R))
for row, t, price in w["prices"]:
    mu[p.ridx["H", (row, t)]] = price
assert core.lagrangian(p, mu)[0] == 20
# Check the individual inequalities used to certify e + w + V >= 10.
# In route order alpha is the earlier-position variable, beta the later one.
for j, c in enumerate(p.cols):
    x, m, z = literal_eval(c.name.split("=")[1])
    alpha, beta = (m, z) if c.k == "E" else (x, m)
    excess = c.cost + sum(mu[i]*v for i, v in p.load[j].items()) - 20
    assert excess == c.cost - 10*(alpha >= 30) - 10*(beta >= 30)
    assert 10 <= alpha <= 40 and 20 <= beta <= 50
    assert excess >= max(0, alpha-30, beta-40)
    if beta < 30:
        assert excess >= beta-20
    elif alpha < 30:
        assert excess >= beta-30
# The following is one section's two start times, never two whole train paths.
for alpha in range(10, 41):
    for beta in range(20, 51):
        overlap = max(0, 20 - abs(alpha-beta))
        if alpha < 30 <= beta:
            assert overlap + beta-30 >= alpha-10
        else:
            assert overlap + max(0, alpha-30) + max(0, beta-20 if beta < 30 else beta-40) >= 10
print("Individual excesses and local overlap inequalities verified")
ids = {c.name: j for j, c in enumerate(p.cols)}
for name, starts in [("shared wait", {"E": [0, 10, 30], "W": [10, 30, 40]}),
                     ("legal meet", w["integer"])]:
    sel = [ids[f"{k}:s={tuple(s)}"] for k, s in starts.items()]
    rc = to_code(1)
    residual = p.residual(sel, mu, rc)
    violations = [p.R[i][1] for i in np.flatnonzero(residual)]
    assert violations == ([("Y", t) for t in range(20, 30)] if name == "shared wait" else [])
    assert core.al_value(p, sel, mu, rc) == 30
    print(name, starts, "delay", p.objective(sel), "feasible", p.feasible(sel),
          "nonzero rows", violations, "augmented cost at paper rho=1", core.al_value(p, sel, mu, rc))
