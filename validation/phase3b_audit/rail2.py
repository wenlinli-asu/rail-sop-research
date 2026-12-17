"""Independent implementation for arbitrary directions, releases and grids. Imports nothing from Phase 3B.
Times are fine slots of 10/k minutes: run = k, section claim = 2k slots, arrival claim = k slots. Cost = completion - release - 3k.
Rows: sections AX, XY, YB and arrivals at X, Y, capacity 1 each. No standing limit (Zhou and Zhong 2007, constraints (5) and (6))."""
import heapq, itertools, time
from dataclasses import dataclass
from fractions import Fraction as F
import highspy, numpy as np, scipy.sparse as sp

U = 10**8; INF = 10**17


@dataclass(frozen=True)
class Case:
    dirs: tuple                        # 1 = eastbound
    rel: tuple
    T: int                             # last completion
    k: int = 1
    @property
    def n(self): return len(self.rel)


def regular(n, k=1): return Case(tuple((i + 1) % 2 for i in range(n)), tuple(i * k for i in range(n)), (2 * n + 4) * k, k)
def leg_section(d, leg): return leg if d else 2 - leg                  # 0 AX, 1 XY, 2 YB
def leg_arrival(d, leg): return (3 + leg if d else 4 - leg) if leg < 2 else None      # 3 X, 4 Y


def claims(I, d, p):
    out = []
    for leg, s in enumerate(p):
        out += [(leg_section(d, leg), t) for t in range(s, s + 2 * I.k)]
        a = leg_arrival(d, leg)
        if a is not None: out += [(a, t) for t in range(s + I.k, s + 2 * I.k)]
    return out


def paths(I, i):
    k, e = I.k, I.T - I.k
    return [(a, b, c) for a in range(I.rel[i], e + 1) for b in range(a + k, e + 1) for c in range(b + k, e + 1)]


def cost(I, i, p): return p[2] + I.k - I.rel[i] - 3 * I.k


def plan_cost(I, plan):
    """cost of a feasible plan; raises if it breaks any rule"""
    used = set()
    for i, p in enumerate(plan):
        assert I.rel[i] <= p[0] and p[0] + I.k <= p[1] and p[1] + I.k <= p[2] and p[2] + I.k <= I.T
        c = claims(I, I.dirs[i], p); assert used.isdisjoint(c); used.update(c)
    return sum(cost(I, i, p) for i, p in enumerate(plan))


def greedy(I, order=None, horizon=True):
    """schedule trains one after another, each on its cheapest free path"""
    used = set(); plan = [None] * I.n
    for i in order or sorted(range(I.n), key=lambda i: (I.rel[i], i)):
        best = min((p for p in paths(I, i) if used.isdisjoint(claims(I, I.dirs[i], p))), key=lambda p: (p[2], p), default=None)
        if best is None: return None
        plan[i] = best; used.update(claims(I, I.dirs[i], best))
    return plan


# ---------------------------------------------------------------- compact model in "started by t" variables (sparse rows)
def compact(I, relax=False, limit=60, start=None, log=None, tol=1e-6):
    highspy.Highs.resetGlobalScheduler(True); t0 = time.perf_counter(); h = highspy.Highs(); h.setOptionValue("output_flag", False); h.setOptionValue("threads", 1); inf = highspy.kHighsInf
    v = {}; k = I.k; obj0 = 0.0
    for i in range(I.n):
        for leg in range(3):
            lo, hi = I.rel[i] + leg * k, I.T - (3 - leg) * k
            for t in range(lo, hi): v[i, leg, t] = len(v)
    y = lambda i, leg, t: (None, 0) if t < I.rel[i] + leg * k else (None, 1) if t >= I.T - (3 - leg) * k else (v[i, leg, t], 0)
    c = np.zeros(len(v))
    for i in range(I.n):
        lo, hi = I.rel[i] + 2 * k, I.T - k; obj0 += hi + k - I.rel[i] - 3 * k       # last start = hi - sum of y over [lo, hi)
        for t in range(lo, hi): c[v[i, 2, t]] -= 1
    for j in range(len(v)):
        h.addVar(0, 1); h.changeColCost(j, c[j])
        if not relax: h.changeColIntegrality(j, highspy.HighsVarType.kInteger)
    h.changeObjectiveOffset(obj0)
    def row(terms, rhs):                                   # sum coef * y <= rhs
        d = {}
        for (j, const), a in terms:
            rhs -= a * const
            if j is not None: d[j] = d.get(j, 0) + a
        d = {j: a for j, a in d.items() if a}
        if d: h.addRow(-inf, rhs, len(d), list(d), [float(a) for a in d.values()])
        else: assert rhs >= 0
    for i in range(I.n):
        for leg in range(3):
            for t in range(I.rel[i], I.T): row([(y(i, leg, t), 1), (y(i, leg, t + 1), -1)], 0)
            if leg < 2:
                for t in range(I.rel[i], I.T + 1): row([(y(i, leg + 1, t), 1), (y(i, leg, t - k), -1)], 0)
    for t in range(I.T + k):
        for s in range(3): row([q for i in range(I.n) for leg in [leg_section(I.dirs[i], s)] for q in ((y(i, leg, t), 1), (y(i, leg, t - 2 * k), -1))], 1)
        for s in (3, 4): row([q for i in range(I.n) for leg in range(2) if leg_arrival(I.dirs[i], leg) == s for q in ((y(i, leg, t - k), 1), (y(i, leg, t - 2 * k), -1))], 1)
    if start is not None:
        full = np.zeros(len(v))
        for (i, leg, t), j in v.items(): full[j] = start[i][leg] <= t
        h.setSolution(len(v), np.arange(len(v), dtype=np.int32), full)
    h.setOptionValue("mip_rel_gap", 0.0); h.setOptionValue("mip_abs_gap", 0.0); h.setOptionValue("time_limit", float(limit)); h.setOptionValue("mip_feasibility_tolerance", tol)
    if log: h.setOptionValue("output_flag", True); h.setOptionValue("log_to_console", False); h.setOptionValue("log_file", log)
    build = time.perf_counter() - t0; h.run(); st = h.modelStatusToString(h.getModelStatus()); f = h.getInfo()
    r = dict(status=st, z=None, bound=None, nodes=getattr(f, "mip_node_count", None), build_s=build, s=time.perf_counter() - t0, size=(h.getNumRow(), h.getNumCol()))
    if st in ("Optimal", "Time limit reached") and not (st != "Optimal" and relax):
        r["z"] = f.objective_function_value; r["bound"] = f.objective_function_value if relax else f.mip_dual_bound
        if not relax and np.isfinite(r["z"]) and abs(r["z"]) < 1e15:
            x = h.getSolution().col_value; w = lambda i, l, t: y(i, l, t)[1] if y(i, l, t)[0] is None else round(x[y(i, l, t)[0]])
            r["plan"] = [tuple(next(t for t in range(I.rel[i], I.T + 1) if w(i, l, t)) for l in range(3)) for i in range(I.n)]
    return r


# ---------------------------------------------------------------- labelled hard-capacity DP, counting feasible plans
def hard_dp(I, cap=None, count=False, guard=400000):
    """k = 1 only. Minimum delay and, if asked, the number of feasible plans. State: legs started per train, sections entered last slot."""
    assert I.k == 1; S = {((0,) * I.n, 0): (0, 1)}; peak = 1
    for t in range(I.T):
        N = {}
        for (q, prev), (v, m) in S.items():
            el = [i for i in range(I.n) if q[i] < 3 and I.rel[i] <= t]
            opts = [[i for i in el if leg_section(I.dirs[i], q[i]) == s] if not prev >> s & 1 else [] for s in range(3)]
            for mv in itertools.product(*[[None] + o for o in opts]):
                go = [i for i in mv if i is not None]; arr = [leg_arrival(I.dirs[i], q[i]) for i in go]; arr = [a for a in arr if a is not None]
                if len(set(arr)) < len(arr): continue
                z = v + len(el) - len(go)
                if cap is not None and z >= cap: continue
                a = list(q)
                for i in go: a[i] += 1
                if any(t + 1 + 3 - x > I.T for x in a if x < 3) or any(x == 3 for x in a) and False: continue
                key = (tuple(a), sum(1 << s for s in range(3) if mv[s] is not None)); o = N.get(key)
                N[key] = (z, m) if o is None else (min(z, o[0]), o[1] + m)
        S = N; peak = max(peak, len(S))
        if len(S) > guard: return dict(z=None, status="guard", peak=peak)
        if not S: return dict(z=cap, status="none below cap", count=0, peak=peak)
    return dict(z=min(v for v, _ in S.values()), count=sum(m for _, m in S.values()), status="optimal", peak=peak)


# ---------------------------------------------------------------- exact SOP DP for any releases (k = 1)
def sop_exact(I, mu, p, cap=10**9, limit=60):
    """min over all selections and integer slacks of cost + mu'r + p|r|^2; returns min(cap, value). mu: {(row, t): Fraction}."""
    assert I.k == 1; t0 = time.perf_counter(); p = F(p); ne = sum(I.dirs); nw = I.n - ne; den = p.denominator
    for x in mu.values(): den = den * F(x).denominator // np.gcd(den, F(x).denominator)
    den = int(den); P = int(p * den); tab = {}; base = 0
    for s in range(5):
        for t in range(I.T + 1):
            m = int(F(mu.get((s, t), 0)) * den); f = [min(m * (l + q - 1) + P * (l + q - 1) ** 2 for q in (0, 1)) for l in range(I.n + 1)]
            base += f[0]; tab[s, t] = [x - f[0] for x in f]
    relE = sorted(r for r, d in zip(I.rel, I.dirs) if d); relW = sorted(r for r, d in zip(I.rel, I.dirs) if not d); best = cap * den
    S = {(0,) * 9: base}; peak = 1
    for t in range(I.T):
        N = {}; dE = sum(r <= t for r in relE); dW = sum(r <= t for r in relW); A, B, C = tab[0, t], tab[1, t], tab[2, t]; X, Y = tab[3, t + 1], tab[4, t + 1]
        for (a, b, c, d, e, f, l, h, r), v in S.items():
            fr = (dE - a, a - b, b - c, dW - d, d - e, e - f); w = sum(fr)
            for i, j, g, u, q, z in itertools.product(*(range(x + 1) for x in fr)):
                x1, x2, x3 = i + z, j + q, g + u; val = v + (w - x1 - x2 - x3) * den + A[l + x1] + B[h + x2] + C[r + x3] + X[i + q] + Y[j + u]
                if val >= best: continue
                s = (a + i, b + j, c + g, d + u, e + q, f + z, x1, x2, x3)
                if t >= I.T - 3 and s[0] < ne and t >= I.T - 3 or t >= I.T - 2 and s[1] < ne or t >= I.T - 1 and s[2] < ne: continue
                if t >= I.T - 3 and s[3] < nw or t >= I.T - 2 and s[4] < nw or t >= I.T - 1 and s[5] < nw: continue
                if val < N.get(s, best): N[s] = val
        S = N; peak = max(peak, len(S))
        if time.perf_counter() - t0 > limit: return None, dict(peak=peak, s=time.perf_counter() - t0)
    for s, v in S.items(): best = min(best, v + sum(tab[q, I.T][s[6 + q]] for q in range(3)))
    return F(best, den), dict(peak=peak, s=time.perf_counter() - t0)


# ---------------------------------------------------------------- branch-and-price with dynamic-programming pricing
class BP:
    """mode 'plain' or 'strong'. root_bound: a valid bound (e.g. from SOP) applied at the root. ub/plan: initial incumbent or None.
    Branching: start of one leg equal to t or not ('eq', Phase 3B's rule), or at most t or later ('le')."""
    def __init__(s, I, mode="plain", ub=None, plan=None, root_bound=None, rule="eq", limit=60, seed_paths=()):
        highspy.Highs.resetGlobalScheduler(True)             # one process mixes thread settings
        s.I, s.mode, s.rule, s.limit, s.t0 = I, mode, rule, limit, time.perf_counter(); s.L = I.T + I.k + 1
        s.ub = ub if ub is not None else None; s.plan = plan; s.rb = root_bound; s.domains = s.calls = s.popped = 0; s.pool = [set() for _ in range(I.n)]
        for i, p in enumerate(plan or []): s.pool[i].add(tuple(p))
        for pl in seed_paths:
            for i, p in enumerate(pl): s.pool[i].add(tuple(p))
        s.rowidx = {}; s.col = {}
        for i in range(I.n):
            if not s.pool[i]: s.pool[i].add((I.rel[i], I.rel[i] + I.k, I.rel[i] + 2 * I.k))

    def column(s, i, p):
        key = (I_d := s.I.dirs[i], p)
        if key not in s.col: s.col[key] = [r * s.L + t for r, t in claims(s.I, I_d, p)]
        return s.col[key]

    def allowed(s, branch):
        A = np.ones((s.I.n, 3, s.I.T), bool); k = s.I.k
        for i in range(s.I.n):
            for leg in range(3): A[i, leg, : s.I.rel[i] + leg * k] = False; A[i, leg, s.I.T - (3 - leg) * k + 1 :] = False
        for i, leg, t, yes in branch:
            m = np.zeros(s.I.T, bool)
            if s.rule == "eq": m[t] = True
            else: m[: t + 1] = True
            A[i, leg] &= m if yes else ~m
        return A

    def price(s, mu, A):
        """per train: exact minimum of cost + row prices over all paths allowed by A, and a path attaining it. O(T) per train."""
        I, k, out = s.I, s.I.k, []; M = mu.reshape(5, s.L); cs = np.concatenate([np.zeros((5, 1), np.int64), np.cumsum(M, 1)], 1)
        for i in range(I.n):
            d = I.dirs[i]; W = np.empty((3, I.T), np.int64); t = np.arange(I.T)
            for leg in range(3):
                q = leg_section(d, leg); W[leg] = cs[q, np.minimum(t + 2 * k, s.L)] - cs[q, t]; a = leg_arrival(d, leg)
                if a is not None: W[leg] += cs[a, np.minimum(t + 2 * k, s.L)] - cs[a, np.minimum(t + k, s.L)]
            W[2] += (t + k - I.rel[i] - 3 * k) * U; W[~A[i]] = INF
            f = W[0]; back = []
            for leg in (1, 2):
                pm = np.minimum.accumulate(f); chg = np.r_[True, pm[1:] < pm[:-1]]; arg = np.maximum.accumulate(np.where(chg, t, 0))
                g = np.full(I.T, INF); g[k:] = pm[:-k]; ar = np.zeros(I.T, int); ar[k:] = arg[:-k]; back.append(ar); f = np.minimum(W[leg] + g, INF)
            c = int(f.argmin()); s.calls += 1
            if f[c] >= INF: return None
            b = int(back[1][c]); out.append((int(f[c]), (int(back[0][b]), b, c)))
        return out

    def lp(s, branch):
        """column generation on one domain; returns (certified scaled bound, weights) or None if a train has no path."""
        s.domains += 1; A = s.allowed(branch); I = s.I; n = I.n; ok = lambda i, p: all(A[i, l, p[l]] for l in range(3))
        cols = [(i, p) for i in range(n) for p in sorted(s.pool[i]) if ok(i, p)]; best = -INF
        while True:
            if time.perf_counter() - s.t0 > s.limit: raise TimeoutError
            r, c, d = [], [], []
            for j, (i, p) in enumerate(cols):
                cl = s.column(i, p); r += [i] + [n + q for q in cl]; c += [j] * (1 + len(cl))
            m = len(cols); r += range(n); c += range(m, m + n); M = sp.csc_matrix((np.ones(len(r)), (r, c)), shape=(n + 5 * s.L, m + n))
            h = highspy.Highs(); h.setOptionValue("output_flag", False); h.setOptionValue("threads", 1); inf = highspy.kHighsInf; q = highspy.HighsLp()
            q.num_col_, q.num_row_ = m + n, n + 5 * s.L; q.col_cost_ = np.r_[[float(cost(I, i, p)) for i, p in cols], np.full(n, 1e5)]; q.col_lower_ = np.zeros(m + n); q.col_upper_ = np.full(m + n, inf)
            q.row_lower_ = np.r_[np.ones(n), np.full(5 * s.L, -inf)]; q.row_upper_ = np.ones(n + 5 * s.L); q.a_matrix_.format_ = highspy.MatrixFormat.kColwise; q.a_matrix_.start_ = M.indptr; q.a_matrix_.index_ = M.indices; q.a_matrix_.value_ = M.data
            h.passModel(q); h.run(); assert h.getModelStatus() == highspy.HighsModelStatus.kOptimal
            sol = h.getSolution(); y = np.array(sol.row_dual); mu = np.maximum(0, np.rint(-U * y[n:])).astype(np.int64); pr = s.price(mu, A)
            if pr is None: return None
            best = max(best, sum(v for v, _ in pr) - int(mu.sum())); new = [(i, p) for i, (v, p) in enumerate(pr) if v < (y[i] - 1e-7) * U and p not in s.pool[i]]
            if not new: break
            for i, p in new: s.pool[i].add(p); cols.append((i, p))
        x = sol.col_value; s.mu = mu; return best, {c: x[j] for j, c in enumerate(cols) if x[j] > 1e-7}, sum(x[m:]) > 1e-6

    def cands(s, w):
        u = {}
        for (i, p), v in w.items():
            for l in range(3): u[i, l, p[l]] = u.get((i, l, p[l]), 0) + v
        if s.rule == "eq": f = {a: v for a, v in u.items() if 1e-6 < v < 1 - 1e-6}
        else:
            f = {}
            for i in range(s.I.n):
                for l in range(3):
                    ts = sorted(t for (a, b, t) in u if a == i and b == l); z = 0
                    for t in ts[:-1]: z += u[i, l, t]; f[i, l, t] = z
        return sorted(f, key=lambda a: (round(abs(f[a] - .5), 6), a))

    def solve(s):
        top = lambda: INF if s.ub is None else (s.ub - 1) * U; cnt = itertools.count(); s.status = "optimal"; heap = [(0, next(cnt), (), None)]; s.root = s.root_eff = None; s.lb = 0; s.first = None
        try:
            while heap:
                b0, _, br, cached = heapq.heappop(heap)
                if b0 > top(): s.lb = s.ub * U; break
                s.lb = max(s.lb, b0); s.popped += 1; r = cached or s.lp(br)
                if r is None: continue
                b, w, art = max(b0, r[0]), r[1], r[2]
                if not br:
                    s.root = r[0] / U
                    if s.rb is not None: b = max(b, int(s.rb * U))
                    s.root_eff = b / U
                if b > top(): continue
                c = s.cands(w)
                if not c:
                    if art: continue                          # artificial cost 1e5 exceeds every plan: domain infeasible
                    pl = [None] * s.I.n
                    for i, p in w: pl[i] = p
                    z = plan_cost(s.I, pl)
                    if s.ub is None or z < s.ub: s.ub, s.plan, s.first = z, pl, s.domains
                    continue
                ch = c[0]; kids = [(b, None)] * 2
                if s.mode == "strong":
                    mid = min((a for a in c if a[1] == 1), key=lambda a: a[2], default=c[0]); score = (-1, -1)
                    for a in list(dict.fromkeys([mid] + c))[:4]:
                        tr = []
                        for side in (0, 1): q = s.lp(br + ((*a, side),)); tr.append((INF if q is None else max(b, q[0]), q))
                        sc = tuple(sorted(x for x, _ in tr))
                        if sc > score: ch, kids, score = a, tr, sc
                        if sc[0] > top(): break
                for side, (kb, q) in enumerate(kids):
                    if kb < INF: heapq.heappush(heap, (kb, next(cnt), br + ((*ch, side),), q))
        except TimeoutError: s.status = "timeout"
        if s.status == "optimal": s.lb = INF if s.ub is None else s.ub * U
        elif heap: s.lb = max(s.lb, min(b0, heap[0][0]))
        s.s = time.perf_counter() - s.t0; return s


def full_lp(I, cuts=()):
    """LP over every path (independent of column generation). cuts: list of ({(i, path): coef}, rhs). Returns value, weights, duals."""
    cols = [(i, p) for i in range(I.n) for p in paths(I, i)]; L = I.T + I.k + 1; r, c, v = [], [], []
    for j, (i, p) in enumerate(cols):
        cl = claims(I, I.dirs[i], p); r += [i] + [I.n + a * L + t for a, t in cl]; c += [j] * (1 + len(cl)); v += [1.0] * (1 + len(cl))
    ix = {q: j for j, q in enumerate(cols)}; m = I.n + 5 * L
    for g, (row, _) in enumerate(cuts):
        for q, a in row.items(): r.append(m + g); c.append(ix[q]); v.append(float(a))
    M = sp.csc_matrix((v, (r, c)), shape=(m + len(cuts), len(cols))); h = highspy.Highs(); h.setOptionValue("output_flag", False); inf = highspy.kHighsInf; q = highspy.HighsLp()
    q.num_col_, q.num_row_ = len(cols), m + len(cuts); q.col_cost_ = np.array([float(cost(I, i, p)) for i, p in cols]); q.col_lower_ = np.zeros(len(cols)); q.col_upper_ = np.full(len(cols), inf)
    q.row_lower_ = np.r_[np.ones(I.n), np.full(5 * L + len(cuts), -inf)]; q.row_upper_ = np.r_[np.ones(m), [float(b) for _, b in cuts]]
    q.a_matrix_.format_ = highspy.MatrixFormat.kColwise; q.a_matrix_.start_ = M.indptr; q.a_matrix_.index_ = M.indices; q.a_matrix_.value_ = M.data
    h.passModel(q); h.run()
    if h.getModelStatus() != highspy.HighsModelStatus.kOptimal: return None
    s = h.getSolution(); x = s.col_value; y = np.array(s.row_dual)
    return h.getInfo().objective_function_value, {cols[j]: x[j] for j in range(len(cols)) if x[j] > 1e-9}, {(a, t): max(0.0, -y[I.n + a * L + t]) for a in range(5) for t in range(L)}
