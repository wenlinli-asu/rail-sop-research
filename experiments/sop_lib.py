"""New code (ours): a thin runner around the upstream SOP core. It never edits upstream; it only calls it.

ρ conventions
    paper (V8.10 manuscript, eq. 2.5):  z_AU = min c'x + μ'r + ρ_paper ‖r‖²
    code  (sop/core.py, row_term):      min c'x + μ'r + (ρ_code / 2) ‖r‖²
    so ρ_code = 2 · ρ_paper. Threshold ρ*_paper = (z_IP − z_LR(μ)) / δ², δ = 1 for integer data.
Everything below takes ρ_paper and converts it once, in `to_code`.
"""
import math, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
UPSTREAM = os.path.join(ROOT, "upstream", "second-order-pricing")
if UPSTREAM not in sys.path:
    sys.path.insert(0, UPSTREAM)

from sop import core  # noqa: E402  (upstream, read-only)


def to_code(rho_paper):
    return 2.0 * rho_paper


def certified(P, sel, mu, rho_code):
    """Prop 2(c): a minimizer with r = 0 is a feasible, optimal x."""
    if sel is None:
        return False
    return bool(np.all(np.abs(P.residual(sel, mu, rho_code)) < 1e-9))


def sop_point(P, mu, rho_paper, z_lp, z_ip, method="joint_min", time_limit=600):
    """one augmented minimization at (μ, ρ_paper). Returns a dict that says whether the value is a valid LB."""
    rc = to_code(rho_paper)
    t0 = time.time()
    if method == "cumulative_dp":
        q, sel, st = core.cumulative_dp(P, mu, rc)
        complete, states, via = True, st["states"], "cumulative_dp"
    else:
        q, sel, st = core.joint_min(P, mu, rc, time_limit=time_limit)
        complete = not st.get("timed_out", False)
        via = "cumulative_dp (inside joint_min)" if st.get("dp") else "branch-and-bound"
        states = st.get("nodes")
    secs = time.time() - t0
    cert = complete and certified(P, sel, mu, rc)
    gap = z_ip - z_lp
    lb = q if complete else None          # a timed-out minimization is NOT a lower bound
    return dict(method=method, via=via, rho_paper=rho_paper, rho_code=rc, q=q, LB=lb,
                complete=complete, closed_pct=(100.0 * (q - z_lp) / gap if (complete and gap > 1e-9) else None),
                certificate=cert, x=[P.cols[j].name for j in sel] if sel else None,
                states_or_nodes=states, secs=secs)


def lp_and_ip(P, time_limit=600):
    t0 = time.time(); z, lam, mu = core.dw_lp(P); t_lp = time.time() - t0
    t0 = time.time(); v, sel, st = core.exact(P, time_limit=time_limit); t_ip = time.time() - t0
    return dict(z_lp=z, lam=lam, mu=mu, t_lp=t_lp, v=v, v_sel=sel, v_stats=st, t_ip=t_ip)


def fmt(x, nd=4):
    if x is None:
        return "—"
    if isinstance(x, float):
        if math.isinf(x):
            return "inf"
        return f"{x:.{nd}g}" if abs(x) < 1e6 else f"{x:,.1f}"
    return str(x)
