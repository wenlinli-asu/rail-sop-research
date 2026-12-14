"""E3 joint-state transitions, stage by stage (new; display only, the bounds come from run_e3.py).

    python experiments/E3_integrated/run_e3_states.py

I2  the full cumulative joint state (order: block A, block B, section s): every state after every stage with its
    cheapest partial cost, and the final charge sum_i row_term(n_i) at 0.5 rho* and rho*. The state counts are checked
    against upstream cumulative_dp on prefix problems (e2_lib.stage_counts) and the minimum against upstream
    cumulative_dp itself.
I1  the grouped two-level DP (groups = yard + its flows + its trains): per group the inner states after each subunit,
    the menu size (distinct values of the cross-group rows), and the outer states after each group. The rows used only
    inside one group are charged (row_term) when the group's menu is built: they leave the state there.
    Same logic as e2_lib.grouped_dp (adapted from upstream grouped_dp_ex5.py), with counts recorded.
Writes logs/e3_states.json.
"""
import json, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent; EXP = HERE.parent; ROOT = EXP.parent
sys.path[:0] = [str(HERE), str(EXP / "E2_blocking"), str(EXP), str(ROOT)]
sys.dont_write_bytecode = True
from e2_lib import core, stage_counts, grouped_dp, row_term
from sop_lib import to_code
from adapters import integrated as I

GROUPS_I1 = [["yard a", "kab", "kac", "kad", "train ab", "train ac", "train ad"], ["yard b", "kbc", "kbd", "train bc", "train bd"],
             ["yard c", "kcd", "train cd"]]


def i2_states():
    P, _ = I.build_i2(); z, _, mu = core.dw_lp(P); L, _ = core.lagrangian(P, mu); rs = 54.0 - L
    names = [r[1] for r in P.R]
    st = {(0.0,) * len(P.R): (0.0, [])}; stages = []
    for k in P.subunits:
        nxt = {}
        for s, (c, path) in st.items():
            for j in P.by_k[k]:
                s2 = list(s)
                for i, v in P.load[j].items(): s2[i] += v
                s2 = tuple(s2); c2 = c + P.cols[j].cost
                if c2 < nxt.get(s2, (1e18,))[0]: nxt[s2] = (c2, path + [P.cols[j].name])
        st = nxt
        stages.append(dict(subunit=str(k), states=len(st),
                           table=[dict(state={names[i]: v for i, v in enumerate(s)}, cost=c, plan=p) for s, (c, p) in sorted(st.items())]))
    up = [s["states"] for s in stage_counts(P, mu, 0.0)]
    final = {}
    for f in (0.5, 1.0):
        rc = to_code(f * rs); best = None
        for s, (c, p) in st.items():
            v = c + sum(row_term(s[i], P.rhs[i], P.sense[i], mu[i], rc)[0] for i in range(len(P.R)))
            if best is None or v < best[0] - 1e-12: best = (v, s, p, c)
        q = core.cumulative_dp(P, mu, rc)[0]
        ties = []
        for s, (c, p) in sorted(st.items()):
            v = c + sum(row_term(s[i], P.rhs[i], P.sense[i], mu[i], rc)[0] for i in range(len(P.R)))
            if abs(v - best[0]) <= 1e-9: ties.append(dict(state={names[i]: x for i, x in enumerate(s)}, plan=p, cost=c))
        final[str(f)] = dict(z_AU=best[0], upstream_cumulative_dp=q, minimizing_states=ties)
    return dict(order=[str(k) for k in P.subunits], mu={names[i]: float(mu[i]) for i in range(len(names))}, rho_star_paper=rs,
                stages=stages, upstream_stage_counts=up, final=final)


def i1_grouped():
    P, _ = I.build_i1(); z, _, mu = core.dw_lp(P); L, _ = core.lagrangian(P, mu); rs = 709400.0 - L
    rc = to_code(rs); m = len(P.R); names = [r[1] for r in P.R]
    touch = {k: {i for j in P.by_k[k] for i in P.load[j]} for k in P.subunits}
    gtouch = [set().union(*[touch[k] for k in G]) for G in GROUPS_I1]
    cross = sorted(i for i in range(m) if sum(i in t for t in gtouch) >= 2)
    out = dict(groups=GROUPS_I1, cross_rows=[names[i] for i in cross], rho_star_paper=rs, groups_detail=[])
    F = {(0.0,) * len(cross): 0.0}; t0 = time.time()
    for G in GROUPS_I1:
        rows = sorted(gtouch[GROUPS_I1.index(G)]); ix = {i: a for a, i in enumerate(rows)}
        st = {(0.0,) * len(rows): 0.0}; inner = []
        for k in G:
            nxt = {}
            for s, c in st.items():
                for j in P.by_k[k]:
                    s2 = list(s)
                    for i, v in P.load[j].items(): s2[ix[i]] += v
                    s2 = tuple(s2); c2 = c + P.cols[j].cost
                    if c2 < nxt.get(s2, 1e18): nxt[s2] = c2
            st = nxt; inner.append(dict(subunit=k, states=len(st)))
        M = {}
        for s, c in st.items():
            c2 = c + sum(row_term(s[ix[i]], P.rhs[i], P.sense[i], mu[i], rc)[0] for i in rows if i not in cross)
            u = tuple(s[ix[i]] if i in ix else 0.0 for i in cross)
            if c2 < M.get(u, 1e18): M[u] = c2
        F2 = {}
        for a, ca in F.items():
            for u, cu in M.items():
                key = tuple(x + y for x, y in zip(a, u))
                if ca + cu < F2.get(key, 1e18): F2[key] = ca + cu
        F = F2
        out["groups_detail"].append(dict(group=G, rows_touched=len(rows), rows_settled_inside=[names[i] for i in rows if i not in cross],
                                         inner_states_per_subunit=inner, menu_size=len(M), outer_states_after_group=len(F)))
    q = min(c + sum(row_term(k[a], P.rhs[i], P.sense[i], mu[i], rc)[0] for a, i in enumerate(cross)) for k, c in F.items())
    g = grouped_dp(P, mu, rc, GROUPS_I1, max_states=1_500_000)
    out.update(z_AU_at_rho_star=q, e2_lib_grouped_dp=g.get("q"), secs=time.time() - t0)
    return out


def main():
    R = dict(I2=i2_states()); print("I2", R["I2"]["upstream_stage_counts"], [s["states"] for s in R["I2"]["stages"]],
                                    {k: v["z_AU"] for k, v in R["I2"]["final"].items()}, flush=True)
    R["I1_grouped"] = i1_grouped()
    print("I1", [(d["menu_size"], d["outer_states_after_group"]) for d in R["I1_grouped"]["groups_detail"]],
          R["I1_grouped"]["z_AU_at_rho_star"], R["I1_grouped"]["e2_lib_grouped_dp"], flush=True)
    (HERE / "logs" / "e3_states.json").write_text(json.dumps(R, indent=1, default=float))


if __name__ == "__main__":
    main()
