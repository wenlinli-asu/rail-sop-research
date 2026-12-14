"""E2 helpers. Nothing here is a new SOP kernel: the augmented minimum is upstream `cumulative_dp` / `joint_min`;
the grouped and merged-state DPs are upstream's Example-5 scripts with their Ex5 globals turned into parameters;
the MIQP is an independent VALUE check of the same z_AU formula (CPLEX), not an algorithm we propose.

  grouped_dp     adapted from upstream experiments/grouped_dp_ex5.py (menu() / grouped(), logic unchanged; groups,
                 P, mu, rho are parameters; a state cap is added so that a run that blows up is reported, not hung)
  merged_dp      adapted from upstream experiments/agg_ex5.py (run(), logic unchanged; the merge key is a parameter)
  stage_counts   calls upstream cumulative_dp on prefix Problems (first t subunits) to count states stage by stage
  cumdp_guarded  calls upstream cumulative_dp in a child process with a wall-clock limit (kills it on timeout)
  trace          the cumulative state along a selection, subunit by subunit (partial sums of upstream P.load)
  miqp_cplex     z_AU(mu, rho) = min c'x + sum_i [mu_i r_i + rho/2 r_i^2], r = a x + s - b, s >= 0 integer on '<=' rows,
                 written as CPLEX LP format and solved by the CPLEX 22.2 CLI (the formula of our earlier Gurobi
                 check, rewritten for CPLEX). Reports CPLEX's best bound: that is the valid lower bound.
  cplex_milp     a highspy model -> MPS -> CPLEX CLI, cwd in a temp dir (so cplex.log never lands in a repo)
  with_rows      the same columns with E rows filtered / merged (formulation variants of run_e2_relax.py)
  guarded        run a function in a forked child with a wall-clock limit
  partial_point  partial-quadratic bound: quadratic penalty on a row subset S, the other rows priced linearly;
                 solved by upstream cumulative_dp. q_S <= z_AU (dropping rho/2 r_i^2 >= 0), so it is a valid LB.
  load_internal  optional hook: a local module for internal (unpublished) benchmarks; None in the public tree
"""
import math, multiprocessing as mp, os, re, shutil, subprocess, sys, tempfile, time
import xml.etree.ElementTree as ET
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent; EXP = HERE.parent; ROOT = EXP.parent
sys.path[:0] = [str(EXP), str(ROOT)]
sys.dont_write_bytecode = True
from sop_lib import core                                    # upstream sop.core
from sop.core import Column, Problem, row_term               # upstream

from milp import cplex_bin                                  # CPLEX CLI from $CPLEX_BIN or PATH; optional
SKIP = "skipped: CPLEX not found (set CPLEX_BIN)"


# ------------------------------------------------------------------ grouped two-level DP (upstream grouped_dp_ex5.py)
def grouped_dp(P, mu, rho, GROUPS, max_states=3_000_000):
    m = len(P.R)
    touch = {k: {i for j in P.by_k[k] for i in P.load[j]} for k in P.subunits}
    gtouch = [set().union(*[touch[k] for k in G]) for G in GROUPS]
    cross = sorted(i for i in range(m) if sum(i in t for t in gtouch) >= 2)
    term = lambda i, s: row_term(s, P.rhs[i], P.sense[i], mu[i], rho)[0]
    t0 = time.time()

    def menu(G):
        rows = sorted(set().union(*[touch[k] for k in G])); ix = {i: a for a, i in enumerate(rows)}
        st = {tuple([0.0] * len(rows)): 0.0}; built = 0
        for k in G:
            nxt = {}
            for s, c in st.items():
                for j in P.by_k[k]:
                    s2 = list(s)
                    for i, v in P.load[j].items(): s2[ix[i]] += v
                    s2 = tuple(s2); c2 = c + P.cols[j].cost
                    if c2 < nxt.get(s2, 1e18): nxt[s2] = c2
                if len(nxt) > max_states: return None, built + len(nxt)
            st = nxt; built += len(st)
        M = {}
        for s, c in st.items():
            c2 = c + sum(term(i, s[ix[i]]) for i in rows if i not in cross)
            u = tuple(s[ix[i]] if i in ix else 0.0 for i in cross)
            if c2 < M.get(u, 1e18): M[u] = c2
        return M, built

    F = {tuple([0.0] * len(cross)): 0.0}; inner = 0; outer = 0; sizes = []
    for G in GROUPS:
        M, b = menu(G); inner += b
        if M is None:
            return dict(q=None, complete=False, inner=inner, outer=outer, menus=sizes, cross=len(cross), secs=time.time() - t0,
                        note=f"menu of group {G[0]} passed {max_states:,} states")
        sizes.append(len(M)); nxt = {}
        for s, c in F.items():
            for u, cu in M.items():
                s2 = tuple(a + b2 for a, b2 in zip(s, u))
                if c + cu < nxt.get(s2, 1e18): nxt[s2] = c + cu
            if len(nxt) > max_states:
                return dict(q=None, complete=False, inner=inner, outer=outer + len(nxt), menus=sizes, cross=len(cross),
                            secs=time.time() - t0, note=f"outer DP passed {max_states:,} states")
        F = nxt; outer += len(F)
    q = min(c + sum(term(i, s[a]) for a, i in enumerate(cross)) for s, c in F.items())
    return dict(q=q, complete=True, inner=inner, outer=outer, menus=sizes, cross=len(cross), secs=time.time() - t0)


# ------------------------------------------------------------------ merged-state DP (upstream agg_ex5.py)
def merged_dp(P, mu, rho, key, max_cells=3_000_000):
    """q_hat <= q (a valid lower bound on z_AU); certificate if the back-tracked plan has r = 0 and cost = q_hat."""
    m = len(P.R); b = np.array(P.rhs, float); t0 = time.time()
    A = {j: np.array([P.load[j].get(i, 0.0) for i in range(m)]) for j in range(len(P.cols))}
    cbar = {j: P.cols[j].cost + mu @ A[j] for j in A}
    def h(i, x): return row_term(x, b[i], P.sense[i], mu[i], rho)[0] - mu[i] * (x - b[i])
    def hbox(i, lo, hi): return min(h(i, x) for x in range(int(round(lo)), int(round(hi)) + 1))
    def resid(s): return np.array([row_term(s[i], b[i], P.sense[i], mu[i], rho)[1] for i in range(m)])
    cells = {key(np.zeros(m)): (0.0, np.zeros(m), np.zeros(m), ())}; built = 0
    for k in P.subunits:
        nxt = {}
        for c, lo, hi, path in cells.values():
            for j in P.by_k[k]:
                lo2, hi2, c2 = lo + A[j], hi + A[j], c + cbar[j]; kk = key(lo2)
                if kk in nxt:
                    c0, l0, h0, p0 = nxt[kk]
                    nxt[kk] = (c2, np.minimum(l0, lo2), np.maximum(h0, hi2), path + (j,)) if c2 < c0 else (c0, np.minimum(l0, lo2), np.maximum(h0, hi2), p0)
                else: nxt[kk] = (c2, lo2, hi2, path + (j,))
            if len(nxt) > max_cells:
                return dict(q=None, complete=False, cells=built + len(nxt), secs=time.time() - t0)
        cells = nxt; built += len(cells)
    qh, path = min(((c + sum(hbox(i, lo[i], hi[i]) for i in range(m)) - mu @ b, path) for c, lo, hi, path in cells.values()),
                   key=lambda t: t[0])
    s = sum(A[j] for j in path); cost = sum(P.cols[j].cost for j in path)
    r = resid(s); feas = bool(np.all(np.abs(r) < 1e-9))
    return dict(q=qh, complete=True, cells=built, secs=time.time() - t0, plan_cost=cost, plan_zero_residual=feas,
                certificate=feas and abs(cost - qh) < 1e-6)


def merge_keys(P):
    R = [r[1] for r in P.R]; m = len(R)
    F = np.array([i for i in range(m) if R[i].startswith("f:")]); V = np.array([i for i in range(m) if not R[i].startswith("f:")])
    MIN = [i for i in range(m) if R[i].startswith("min:")]; CAP = [i for i in range(m) if not R[i].startswith(("f:", "min:"))]
    bucket = lambda w: (lambda s: tuple(np.floor(s / w).astype(int))) if w else (lambda s: ())
    return [("exact (every state)", bucket(1)), ("width 2", bucket(2)), ("width 4", bucket(4)),
            ("keep volume/capacity rows, merge forcing rows", (lambda s: tuple(s[V])) if len(V) else bucket(0)),
            ("sum by row kind (forcing, min-volume, each capacity row)",
             lambda s: (s[F].sum() if len(F) else 0.0, s[MIN].sum() if MIN else 0.0) + tuple(s[CAP])),
            ("merge all (one cell per stage)", bucket(0))]


# ------------------------------------------------------------------ upstream cumulative_dp, stage by stage / guarded
def prefix(P, t):
    ks = P.subunits[:t]; cols = [c for c in P.cols if c.k in ks]
    return Problem(P.name + f" [first {t} subunits]", cols, rows=P.rows, caps=P.caps, writing=P.writing)


def stage_counts(P, mu, rho, budget_s=120.0, max_states=2_000_000):
    """states after each stage of upstream cumulative_dp (the empty start counts 1), until the budget is used."""
    out = []; prev = 1; t0 = time.time()
    for t in range(1, len(P.subunits) + 1):
        Pt = prefix(P, t)
        est = (out[-1]["states"] if out else 1) * len(P.by_k[P.subunits[t - 1]])
        if est > max_states or time.time() - t0 > budget_s:
            out.append(dict(stage=t, subunit=P.subunits[t - 1], states=None, upper_estimate=est, note="not run (budget)"))
            break
        _, _, st = core.cumulative_dp(Pt, np.zeros(len(Pt.R)), 0.0)
        out.append(dict(stage=t, subunit=P.subunits[t - 1], states=st["states"] - prev, cumulative=st["states"]))
        prev = st["states"]
    return out


def _cumdp_child(P, mu, rho, q):
    t0 = time.time(); v, sel, st = core.cumulative_dp(P, mu, rho); q.put((v, sel, st, time.time() - t0))


def cumdp_guarded(P, mu, rho, timeout_s=600):
    ctx = mp.get_context("fork"); q = ctx.Queue(); p = ctx.Process(target=_cumdp_child, args=(P, mu, rho, q)); p.start()
    p.join(timeout_s)
    if p.is_alive():
        p.kill(); p.join(); return dict(q=None, complete=False, note=f"killed after {timeout_s}s (did not finish)")
    if q.empty(): return dict(q=None, complete=False, note=f"child exited with code {p.exitcode} (out of memory?)")
    v, sel, st, secs = q.get()
    return dict(q=v, sel=sel, complete=True, states=st["states"], secs=secs)


# ------------------------------------------------------------------ the state along a selection
def trace(P, sel):
    """sel: column indices, one per subunit; returns the cumulative state after each subunit, by row family."""
    byk = {P.cols[j].k: j for j in sel}; n = np.zeros(len(P.R)); out = []
    names = [r[1] for r in P.R]
    for k in P.subunits:
        j = byk[k]; delta = {names[i]: v for i, v in P.load[j].items() if v}
        for i, v in P.load[j].items(): n[i] += v
        nz = {names[i]: n[i] for i in range(len(n)) if abs(n[i]) > 1e-12}
        out.append(dict(subunit=k, column=P.cols[j].name, cost=P.cols[j].cost, delta=delta, state_nonzero=nz))
    return out


# ------------------------------------------------------------------ CPLEX CLI
def _run_cplex(model_path, work, time_limit, extra=()):
    cmd = [cplex_bin(), "-c", f"read {model_path}", f"set timelimit {time_limit}", "set threads 1",
           "set mip tolerances mipgap 0", "set mip tolerances absmipgap 1e-6", *extra, "optimize",
           f"write {work / 'm.sol'}", "quit"]
    t0 = time.time(); log = subprocess.run(cmd, capture_output=True, text=True, cwd=work).stdout; secs = time.time() - t0
    return log, secs


def _read_sol(work, log, ncols=None, names=None):
    if not (work / "m.sol").exists(): return None, None, None, None
    root = ET.parse(work / "m.sol").getroot(); head = root.find("header").attrib
    vals = {v.attrib["name"]: float(v.attrib["value"]) for v in root.find("variables")}
    status = head.get("solutionStatusString", "?"); obj = float(head["objectiveValue"])
    if "optimal" in status and "tolerance" not in status: bnd = obj
    else:
        mm = re.findall(r"best bound =\s*([-0-9.e+]+)", log); bnd = float(mm[-1]) if mm else float("nan")
    return status, obj, bnd, vals


def cplex_milp(h, time_limit=600):
    if not cplex_bin(): return dict(status=SKIP, obj=None, bound=None, secs=0.0, x=None)
    work = Path(tempfile.mkdtemp(prefix="e2cplex_")); h.writeModel(str(work / "m.mps"))
    log, secs = _run_cplex(work / "m.mps", work, time_limit)
    status, obj, bnd, vals = _read_sol(work, log)
    lp = h.getLp(); names = list(lp.col_names_) if lp.col_names_ else [f"c{j}" for j in range(lp.num_col_)]
    x = None
    if vals is not None:
        # MPS written by HiGHS keeps column order; names are c0.. when unnamed
        x = np.array([vals.get(nm, vals.get(f"c{j}", 0.0)) for j, nm in enumerate(names)])
    shutil.rmtree(work, ignore_errors=True)
    return dict(status=status or "no solution", obj=obj, bound=bnd, secs=secs, x=x)


def miqp_cplex(P, mu, rho_code, time_limit=600, nogoods=()):
    """the value of z_AU(mu, rho_code) (code convention: rho/2 r^2) by CPLEX MIQP."""
    if not cplex_bin():
        return dict(status=SKIP, value=None, bound=None, secs=0.0, sel=None, upstream_al_value=None, complete=False)
    work = Path(tempfile.mkdtemp(prefix="e2miqp_")); m = len(P.R)
    rows = {i: [] for i in range(m)}
    for j in range(len(P.cols)):
        for i, v in P.load[j].items(): rows[i].append((j, v))
    fmt = lambda v: repr(float(v))
    L = ["Minimize", " obj: " + " + ".join(f"{fmt(P.cols[j].cost)} x{j}" for j in range(len(P.cols)))
         + "".join(f" + {fmt(mu[i])} r{i}" for i in range(m) if mu[i] != 0)]
    if rho_code > 0:
        L[-1] += " + [ " + " + ".join(f"{fmt(rho_code)} r{i} ^2" for i in range(m)) + " ] / 2"
    L.append("Subject To")
    for t, k in enumerate(P.subunits):
        L.append(f" d{t}: " + " + ".join(f"x{j}" for j in P.by_k[k]) + " = 1")
    for i in range(m):
        terms = " ".join(f"{'-' if v > 0 else '+'} {fmt(abs(v))} x{j}" for j, v in rows[i])
        s = f" - s{i}" if P.sense[i] != "=" else ""
        L.append(f" g{i}: r{i} {terms}{s} = {fmt(-P.rhs[i])}")
    for t, sel in enumerate(nogoods):                     # exclude plans already found (one column per subunit)
        L.append(f" ng{t}: " + " + ".join(f"x{j}" for j in sel) + f" <= {len(sel) - 1}")
    L.append("Bounds")
    for i in range(m): L.append(f" -inf <= r{i} <= +inf")
    L.append("Binaries"); L.append(" " + " ".join(f"x{j}" for j in range(len(P.cols))))
    gens = [f"s{i}" for i in range(m) if P.sense[i] != "="]
    if gens: L.append("Generals"); L.append(" " + " ".join(gens))
    L.append("End")
    (work / "m.lp").write_text("\n".join(L) + "\n")
    log, secs = _run_cplex(work / "m.lp", work, time_limit)
    status, obj, bnd, vals = _read_sol(work, log)
    sel = [j for j in range(len(P.cols)) if vals and vals.get(f"x{j}", 0) > 0.5] if vals else None
    shutil.rmtree(work, ignore_errors=True)
    if sel is not None:
        check = core.al_value(P, sel, mu, rho_code)             # upstream evaluation of CPLEX's plan
    else: check = None
    return dict(status=status or "no solution", value=obj, bound=bnd, secs=secs, sel=sel, upstream_al_value=check,
                complete=bool(status) and "optimal" in status and "tolerance" not in status)


def with_rows(P, keep_row=lambda name: True, rename_row=lambda name: name, name_suffix=""):
    """the same columns, E rows filtered by keep_row and merged by rename_row (coefficients of merged rows are summed:
    an aggregated surrogate row). Only for E-row Problems (no caps)."""
    assert not P.caps
    rows = {}
    for r, (sense, b) in P.rows.items():
        if not keep_row(r): continue
        nr = rename_row(r)
        if nr in rows:
            assert rows[nr] == (sense, b) and b == 0, "only rows with rhs 0 and the same sense can be merged"
        rows[nr] = (sense, b)
    cols = []
    for c in P.cols:
        e = {}
        for r, v in c.e:
            if keep_row(r): e[rename_row(r)] = e.get(rename_row(r), 0) + v
        cols.append(Column(c.k, c.cost, h=c.h, e=tuple(e.items()), name=c.name))
    return Problem(P.name + name_suffix, cols, rows=rows, writing=P.writing, note=P.note, source=P.source)


def guarded(fn, args, timeout):
    """fn(*args) in a forked child; killed after `timeout` seconds."""
    ctx = mp.get_context("fork"); q = ctx.Queue()
    p = ctx.Process(target=lambda: q.put(fn(*args))); p.start(); p.join(timeout)
    if p.is_alive():
        p.kill(); p.join(); return dict(complete=False, note=f"killed after {timeout}s (did not finish)")
    if q.empty(): return dict(complete=False, note=f"child exited with code {p.exitcode} (out of memory?)")
    return q.get()


def partial_problem(P, mu, S):
    """rows in S kept; every other row priced linearly: cost += mu_i * load_ij; constant -sum mu_i b_i."""
    S = set(S); names = [r[1] for r in P.R]
    rows = {names[i]: (P.sense[i], P.rhs[i]) for i in sorted(S)}
    touch = {k: sum(1 for j in P.by_k[k] for i in P.load[j] if i in S) for k in P.subunits}
    order = sorted(P.subunits, key=lambda k: (touch[k] > 0, touch[k]))     # untouched subunits first: one state each
    cols = []
    for k in order:
        for j in P.by_k[k]:
            c = P.cols[j]
            extra = sum(mu[i] * v for i, v in P.load[j].items() if i not in S)
            cols.append(Column(c.k, c.cost + extra, e=tuple((names[i], v) for i, v in P.load[j].items() if i in S),
                               name=c.name))
    const = -sum(mu[i] * P.rhs[i] for i in range(len(P.R)) if i not in S)
    PS = Problem(P.name + f" [quadratic on {len(S)} rows]", cols, rows=rows, writing=P.writing)
    muS = np.array([mu[names.index(r)] for t, r in PS.R])
    return PS, muS, const


def partial_point(P, mu, rho_c, S, timeout):
    """the partial-quadratic bound q_S (valid LB on z_AU) by upstream cumulative_dp, guarded."""
    PS, muS, const = partial_problem(P, mu, S)
    def run(PS=PS, muS=muS):
        t0 = time.time(); q, sel, st = core.cumulative_dp(PS, muS, rho_c)
        return dict(complete=True, q=q, sel=[PS.cols[j].name for j in sel], states=st["states"], secs=time.time() - t0)
    r = guarded(run, (), timeout)
    if not r.get("complete"): return r
    r["q"] += const
    return r


def load_internal():
    """the optional local module for internal benchmarks (not part of the public repository); None if absent or
    if its data are not configured."""
    try:
        import internal_benchmarks as INT
    except ImportError:
        return None
    return INT if INT.available() else None
