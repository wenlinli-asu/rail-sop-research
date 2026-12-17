"""Path pricing, root cuts and best-bound search for the fixed Phase 3B series."""

from itertools import combinations, permutations, islice
from heapq import heappush, heappop
import warnings
import numpy as np
from scipy.optimize import linprog, OptimizeWarning
from scipy.sparse import csc_matrix
import networkx as nx
from dynamic import aggregate, exact_aug

# SciPy forwards this HiGHS option and warns that it is solver-specific.
warnings.filterwarnings(
    "ignore",
    message="Unrecognized options detected: .*threads.*",
    category=OptimizeWarning,
)
EPS = 1e-8
UNIT = 10**8


def seed(n):
    return [
        [a, a + 1, a + 2] for i in range(n) for a in [i if i % 2 == 0 else n + 1 + i]
    ]


def validate(plan, n, T):
    rows = set()
    for i, (a, b, c) in enumerate(plan):
        assert i <= a < b < c < T
        claims = {
            (s, t + h)
            for s, t in enumerate((a, b, c) if i % 2 == 0 else (c, b, a))
            for h in (0, 1)
        }
        claims.update(
            [(3, a + 1), (4, b + 1)] if i % 2 == 0 else [(4, a + 1), (3, b + 1)]
        )
        assert rows.isdisjoint(claims)
        rows.update(claims)
    assert len(plan) == n
    return sum(p[2] - i - 2 for i, p in enumerate(plan))


class Search:
    def __init__(self, n, T, method, run):
        self.n, self.T, self.method, self.run = n, T, method, run
        # Materialize only individual train domains. A restricted master uses their generated subset.
        self.slices = []
        self.pool = set()
        tables = []
        offset = 0
        for i, p in enumerate(run.plan):
            tab = np.array(list(combinations(range(i, T), 3)), dtype=np.int64)
            self.slices.append(slice(offset, offset + len(tab)))
            self.pool.add(offset + int(np.flatnonzero((tab == p).all(1))[0]))
            tables.append(tab)
            offset += len(tab)
        self.start = np.vstack(tables)
        self.train = np.repeat(np.arange(n), [len(x) for x in tables])
        self.cost = self.start[:, 2] - 2 - self.train
        east = self.train % 2 == 0
        a, b, c = self.start.T
        l = np.where(east, a, c)
        r = np.where(east, c, a)
        L = T + 1
        self.resource = np.column_stack(
            [
                l,
                l + 1,
                b + L,
                b + L + 1,
                r + 2 * L,
                r + 2 * L + 1,
                np.where(east, a, b) + 1 + 3 * L,
                np.where(east, b, a) + 1 + 4 * L,
            ]
        )
        self.R = 5 * L
        self.rhs = [1] * self.R
        self.cuts = []
        self.seen = set()
        self.maps = []
        self.small = n <= 4
        if self.small and method in ("clique", "wheel", "combined"):
            h = np.zeros((len(a), self.R), np.uint8)
            h[np.arange(len(a))[:, None], self.resource] = 1
            self.adj = (h @ h.T > 0) | (self.train[:, None] == self.train)
            np.fill_diagonal(self.adj, False)
        run.data["paths"] = offset

    def domain(self, branch):
        valid = np.ones(len(self.cost), bool)
        for i, k, t, yes in branch:
            s = self.slices[i]
            valid[s] &= (self.start[s, k] == t) == yes
        return valid

    def price(self, mu):
        # Integer prices scaled by UNIT. Every path is scanned, including columns outside the RMP.
        val = self.cost * UNIT
        val += mu[self.resource].sum(axis=1)
        for j in np.flatnonzero(mu[self.R :]):
            ids, mult = self.maps[j]
            val[ids] += mu[self.R + j] * mult
        return val

    def cg(self, branch):
        valid = self.domain(branch)
        run = self.run
        ids = [j for j in sorted(self.pool) if valid[j]]
        n = self.n
        rhs = np.array(self.rhs)
        for sl in self.slices:
            if not valid[sl].any():
                return None
        while True:
            run.check()
            a = np.zeros((n + len(rhs), len(ids) + n))
            a[self.train[ids], np.arange(len(ids))] = 1
            a[n + self.resource[ids], np.arange(len(ids))[:, None]] = 1
            for j, cut in enumerate(self.cuts):
                a[n + self.R + j, : len(ids)] = [cut.get(i, 0) for i in ids]
            a[:n, len(ids) :] = np.eye(n)
            c = np.r_[self.cost[ids], np.full(n, 10000)]
            sol = linprog(
                c,
                csc_matrix(a[n:]),
                rhs,
                csc_matrix(a[:n]),
                np.ones(n),
                method="highs-ds",
                options={
                    "threads": 1,
                    "dual_feasibility_tolerance": EPS,
                    "primal_feasibility_tolerance": EPS,
                },
            )
            assert sol.success, sol.message
            run.data["rounds"] += 1
            mu = np.maximum(0, np.rint(-UNIT * sol.ineqlin.marginals)).astype(np.int64)
            assert (8 + sum(int(b) for b in rhs[self.R :])) * int(
                mu.max()
            ) + self.T * UNIT < 2**62
            value = self.price(mu)
            value[~valid] = 2**62
            new = []
            pi = []
            run.data["pricing"] += n
            for i, s in enumerate(self.slices):
                j = int(value[s].argmin()) + s.start
                pi.append(int(value[j]))
                if (
                    value[j] / UNIT < sol.eqlin.marginals[i] - EPS
                    and j not in self.pool
                ):
                    new.append(j)
            bound = sum(pi) - sum(int(u) * int(v) for u, v in zip(mu, rhs))
            cert = dict(
                prices=[[int(j), int(mu[j])] for j in np.flatnonzero(mu)],
                pi=pi,
                lb=bound,
            )
            run.priced(branch, cert)
            run.data["rmp"].append([branch, len(ids), sol.fun, bound, new])
            if not new:
                # Positive artificial usage is never itself a proof of infeasibility.
                if sol.x[len(ids) :].sum() > EPS and bound <= (run.ub - 1) * UNIT:
                    raise RuntimeError("unresolved artificial")
                return bound, {j: float(x) for j, x in zip(ids, sol.x) if x > EPS}, cert
            self.pool.update(new)
            ids.extend(new)

    def add(self, q, kind, hub=None):
        q = list(map(int, q))
        rhs = 1 if kind == "clique" else len(q) // 2
        row = dict.fromkeys(q, 1)
        if hub is not None:
            row[int(hub)] = rhs
        key = tuple(sorted(row.items()))
        if key in self.seen:
            return
        self.seen.add(key)
        self.cuts.append(row)
        self.rhs.append(rhs)
        self.maps.append((np.array(list(row)), np.array(list(row.values()))))
        self.run.data["cuts"].append([kind, q, None if hub is None else int(hub)])

    def separate(self, w):
        before = len(self.cuts)
        self.run.data["separation"] += 1
        graph = nx.Graph()
        graph.add_nodes_from(w)
        claims = {j: set(self.resource[j]) for j in w}
        for i, j in combinations(w, 2):
            if self.train[i] == self.train[j] or claims[i] & claims[j]:
                graph.add_edge(i, j)
        mass = lambda q: sum(w[j] for j in q)
        groups = [np.arange(s.start, s.stop) for s in self.slices]
        for q in islice(nx.find_cliques(graph), None if self.small else 256):
            if mass(q) <= 1 + EPS:
                continue
            if self.small:
                for order in permutations(groups):
                    sel = list(q)
                    mask = self.adj[q].all(0)
                    for g in order:
                        more = g[mask[g]]
                        if len(more):
                            sel.extend(more)
                            mask &= self.adj[more].all(0)
                    self.add(sel, "clique")
            else:
                self.add(q, "clique")
                if len(self.cuts) - before >= 24:
                    break
        if self.method in ("wheel", "combined") and (
            not self.small or len(self.cuts) == before
        ):
            self.run.data["odd_calls"] += 1
            for q in islice(nx.chordless_cycles(graph), None if self.small else 512):
                k = len(q) // 2
                if k < 2 or len(q) % 2 == 0:
                    continue
                if mass(q) > k + EPS:
                    self.add(q, "hole")
                for h in graph[q[0]]:
                    if all(j in graph[h] for j in q) and mass(q) + k * w[h] > k + EPS:
                        self.add(q, "wheel", h)
        return len(self.cuts) > before

    def enhance(self, bound, w):
        run = self.run
        if self.method in ("wheel", "clique", "combined"):
            for _ in range(6):
                with run.timer("cut_s"):
                    changed = self.separate(w)
                if not changed:
                    break
                new, w, cert = self.cg([])
                bound = max(bound, new)
                run.data["root_stages"].append(["cuts", bound / UNIT])
        if self.method in ("sop", "combined", "exact_sop", "weak_sop"):
            with run.timer("sop_s"):
                p = 1 if self.method in ("exact_sop", "weak_sop") else self.n - 1
                if self.method == "exact_sop":
                    names = ("AX", "XY", "YB", "X", "Y")
                    price = {(s, t): p for s in names for t in range(self.T + 1)}
                    q, detail = exact_aug(self.n, self.T, price, p, run.ub, run.check)
                    assert q.denominator == 1
                    q = int(q)
                else:
                    q, detail = aggregate(self.n, self.T, p)
                run.data["aug"] = dict(p=p, lb=q, detail=detail)
                bound = max(bound, q * UNIT)
                run.data["root_stages"].append(["aug", bound / UNIT])
        if self.method == "split":
            # Conditional section prices in the two sides of E1's first middle entry.
            costs = []
            for early in (False, True):
                accept = (self.train != 0) | ((self.start[:, 1] == 1) == early)
                if early:
                    accept &= ~((self.train == 1) & (self.start[:, 0] == 1))
                t = self.resource[:, 4 if early else 2] % (self.T + 1)
                assert t[accept].min() >= 2
                values = self.cost + np.maximum(0, 2 * self.n - 2 * (t // 2))
                costs.append(
                    sum(int(values[s][accept[s]].min()) for s in self.slices)
                    - self.n * (self.n - 1)
                )
            run.data["conditional_scans"] = 2 * self.n
            run.data["split"] = costs
            bound = max(bound, min(costs) * UNIT)
            run.data["root_stages"].append(["split", bound / UNIT])
        return bound, w

    def candidates(self, w):
        usage = {}
        for j, v in w.items():
            for k, t in enumerate(self.start[j]):
                key = int(self.train[j]), k, int(t)
                usage[key] = usage.get(key, 0) + v
        return sorted(
            (a for a, v in usage.items() if EPS < v < 1 - EPS),
            key=lambda a: (round(abs(usage[a] - 0.5), 8), a),
        )

    def solve(self):
        run = self.run
        queue = [(0, 0, [], None)]
        serial = 0
        while queue:
            run.check()
            prior, idx, branch, cached = heappop(queue)
            run.active = prior
            run.current = branch
            run.other = queue[0][0] if queue else run.ub * UNIT
            node = run.data["tree"][idx]
            if prior > (run.ub - 1) * UNIT:
                node["status"] = "bound"
                continue
            run.data["nodes"] += 1
            node["status"] = "processing"
            result = cached or self.cg(branch)
            if result is None:
                node["status"] = "empty"
                continue
            raw, w, cert = result
            bound = max(prior, raw)
            if idx == 0:
                run.data["root_stages"].append(["cg", bound / UNIT])
                bound, w = self.enhance(bound, w)
                run.data["root"] = bound / UNIT
            node["lb"] = bound
            run.update(bound)
            if bound > (run.ub - 1) * UNIT:
                node["status"] = "fathomed"
                continue
            candidates = self.candidates(w)
            if not candidates:
                plan = [self.start[j].tolist() for j in sorted(w)]
                val = validate(plan, self.n, self.T)
                assert bound > (val - 1) * UNIT
                run.ub, run.plan = min((run.ub, run.plan), (val, plan))
                node["status"] = "integer"
                continue
            choice = candidates[0]
            out = [(bound, None)] * 2
            if self.method == "strong":
                earliest = min(
                    (a for a in candidates if a[1] == 1),
                    key=lambda a: a[2],
                    default=choice,
                )
                score = (-1, -1)
                for a in list(dict.fromkeys([earliest] + candidates))[:4]:
                    trial = []
                    for side in (0, 1):
                        run.data["probes"] += 1
                        child = self.cg(branch + [[*a, side]])
                        trial.append(
                            (max(bound, child[0]) if child else run.ub * UNIT, child)
                        )
                    pair = tuple(sorted(min(key, run.ub * UNIT) for key, _ in trial))
                    if pair > score:
                        choice, out, score = a, trial, pair
                    if score[0] > (run.ub - 1) * UNIT:
                        break
            node.update(status="branched", split=choice)
            for side, (key, child) in enumerate(out):
                serial += 1
                path = branch + [[*choice, side]]
                heappush(queue, (key, serial, path, child))
                run.data["tree"].append(
                    dict(parent=idx, side=side, lb=key, status="queued")
                )
            run.update(queue[0][0])
        run.finish()
