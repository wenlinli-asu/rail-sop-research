"""Replay run certificates with Python integers and no project or solver imports."""

from itertools import combinations
from collections import Counter
from pathlib import Path
import json
import csv
import re

assert __debug__
U = 10**8
sizes = (2, 4, 6, 8, 12, 16)
methods = set("bp strong clique wheel sop combined weak_sop split milp joint".split())


def physical(i, a, b, c):
    assert i <= a < b < c < T
    sections = [a, b, c] if i % 2 == 0 else [c, b, a]
    rows = {s * (T + 1) + t + u for s, t in enumerate(sections) for u in range(2)}
    rows.update(
        s * (T + 1) + t + 1 for s, t in zip([3, 4] if i % 2 == 0 else [4, 3], [a, b])
    )
    return rows


def check_plan(plan):
    assert len(plan) == n
    used = Counter()
    for i, p in enumerate(plan):
        used.update(physical(i, *p))
    assert max(used.values()) == 1
    assert sum(c - i - 2 for i, (a, b, c) in enumerate(plan)) == ip


def section(first, p):
    # Collapse the two charges of each simultaneous pair onto its starting period.
    states = {(0, 0): 0}
    for t in range(first, T):
        nxt = {}
        for (k, l), v in states.items():
            for x in range(n - k + 1):
                y = v + t * x + 2 * p * x * (l + x - 1)
                if y < nxt.get((k + x, x), 10**12):
                    nxt[k + x, x] = y
        states = nxt
    return min(v for (k, _), v in states.items() if k == n)


def clash(a, b):
    return a != b and (
        paths[a][0] == paths[b][0] or not paths[a][-1].isdisjoint(paths[b][-1])
    )


def tree(d):
    # Check every generated row, including those that ended with zero price.
    rhs = [1] * (5 * (T + 1))
    rows = {}
    for kind, q, h in d["cuts"]:
        assert len(set(q)) == len(q) and all(0 <= j < len(paths) for j in q)
        row = dict.fromkeys(q, 1)
        if kind == "clique":
            assert all(clash(i, j) for i, j in combinations(q, 2))
            b = 1
        else:
            b = len(q) // 2
            assert (
                len(q) == 2 * b + 1
                and b >= 2
                and all(clash(q[i - 1], j) for i, j in enumerate(q))
            )
            if kind == "wheel":
                assert all(clash(h, j) for j in q)
                row[h] = b
            else:
                assert kind == "hole" and h is None
        rows[len(rhs)] = row
        rhs.append(b)
    proof = {}
    for rec in d["dual"]:
        branch = tuple(map(tuple, rec["domain"]))
        price = dict(rec["prices"])
        assert all(0 <= j < len(rhs) and v >= 0 for j, v in price.items())
        extra = Counter()
        for j, v in price.items():
            if j in rows:
                for a, mult in rows[j].items():
                    extra[a] += v * mult
        best = [10**22] * n
        for j, (i, triple, c, claims) in enumerate(paths):
            if any(
                k == i and (triple[leg] == t) != bool(side)
                for k, leg, t, side in branch
            ):
                continue
            score = U * c + sum(price.get(k, 0) for k in claims) + extra[j]
            best[i] = min(best[i], score)
        assert (
            best == rec["pi"]
            and sum(best) - sum(rhs[j] * v for j, v in price.items()) == rec["lb"]
        )
        proof[branch] = rec["lb"]
    root = proof[()]
    if "aug" in d:
        a = d["aug"]
        p = a["p"]
        assert p in (1, n - 1)
        if d["method"] == "exact_sop":
            # At n=4 audit.py proves this exact endpoint. For n=2 the relaxation attains the incumbent.
            assert n in (2, 4) and p == 1 and a["lb"] == ip
            if n == 2:
                assert min(section(1, p) + 2 * p, section(2, p)) - ip == ip
            else:
                s = json.load(open("../phase3a_b2/certificates/sop.json"))[
                    "breakpoints"
                ][-1]
                assert set(s["mu"]) == {"1"} and s["value"] == "10"
        else:
            late, early = section(2, p), section(1, p)
            assert (
                a["detail"] == [late, early]
                and a["lb"] == min(late, early + 2 * p) - ip
            )
        root = max(root, a["lb"] * U)
    if "split" in d:
        assert d["split"] == [ip, ip]
        root = max(root, ip * U)
    assert round(d["root"] * U) == root
    domains = [()]
    for i, node in enumerate(d["tree"]):
        if i:
            parent = node["parent"]
            domains.append(
                domains[parent] + (tuple(d["tree"][parent]["split"] + [node["side"]]),)
            )
        key = domains[i]
        cert = max([root] + [proof[key[:j]] for j in range(1, len(key) + 1)])
        assert node["lb"] <= cert
        if node["status"] == "branched":
            assert sorted(j["side"] for j in d["tree"] if j["parent"] == i) == [0, 1]
        else:
            assert node["status"] in ("fathomed", "bound") and node["lb"] > (ip - 1) * U
    assert len(d["rmp"]) == d["rounds"] and d["pricing"] == n * d["rounds"]
    assert d["nodes"] == sum(v["status"] != "bound" for v in d["tree"])


with open("results.csv") as stream:
    data = list(csv.DictReader(stream))
assert len(data) == 62
spec = json.load(open("instances.json"))
assert spec["eastbound"] == list("AXYB") and spec["unit"] == "minutes"
assert all(spec[k] == 10 for k in ("run", "arrival_gap", "clearance", "step"))
for n, case in zip(sizes, spec["cases"], strict=True):
    assert case["trains"] == n and case["horizon"] == 10 * (2 * n + 4)
    assert case["ready"] == {
        f"{'E' if i%2==0 else 'W'}{i//2+1}": 10 * i for i in range(n)
    }
    T = 2 * n + 4
    ip = n * (n + 1) // 2
    paths = []
    half = Counter()
    for i in range(n):
        for t in (i, n + i):
            half.update(physical(i, t, t + 1, t + 2))
        for a, b, c in combinations(range(i, T), 3):
            claims = physical(i, a, b, c)
            paths.append((i, (a, b, c), c - i - 2, claims))
            y = c if i % 2 == 0 else a
            # Ordinary LP dual. The prices at even slots 2k are n-k.
            assert c + sum(max(0, n - (x + 1) // 2) for x in [b, y]) >= 2 * n + i % 2
            for early, t in ((False, b), (True, y)):
                if i == 0 and (b == 1) != early:
                    continue
                if early and i == 1 and a == 1:
                    continue
                assert t >= 2 and t + max(0, 2 * n - 2 * (t // 2)) >= 2 * n
    assert max(half.values()) <= 2
    assert sum(2 * n + i % 2 - i - 2 for i in range(n)) - n * (n - 1) == n * n // 2
    assert 2 * n * n - n * (n - 1) + n - sum(i + 2 for i in range(n)) == ip
    batch = [r for r in data if int(r["n"]) == n]
    assert {r["method"] for r in batch} == methods | (
        {"exact_sop"} if n <= 4 else set()
    )
    for r in batch:
        d = json.load(open(r["trace"]))
        assert d["n"] == n and d["method"] == r["method"] and d["horizon"] == T
        check_plan(d["plan"])
        assert d["wall_s"] >= d["elapsed"] >= d["cut_s"] + d["sop_s"]
        for k in (
            "nodes",
            "probes",
            "pricing",
            "rounds",
            "conditional_scans",
            "separation",
            "odd_calls",
        ):
            assert int(r[k]) == d[k]
        assert len(d["cuts"]) == int(r["cuts"])
        assert d["conditional_scans"] == (2 * n if d["method"] == "split" else 0)
        assert abs(float(r["gap_pct"]) - 100 * (ip - d["lb"]) / ip) < 1e-6
        assert d["ub"] == ip and 0 <= d["root"] <= ip + 1e-7 and 0 <= d["lb"] <= ip
        assert (
            abs(float(r["lb_min"]) - d["lb"] * 10) < 1e-6
            and float(r["ub_min"]) == 10 * ip
        )
        assert (
            abs(float(r["root_min"]) - d["root"] * 10) < 1e-6
            and r["status"] == d["status"]
        )
        t0 = z0 = 0
        for t, z, ub in d["trajectory"]:
            assert t >= t0 and z0 <= z <= ip == ub
            t0, z0 = t, z
        assert z0 == d["lb"] and (d["status"] != "optimal" or d["lb"] == ip)
        if d["method"] == "milp":
            check_plan(d["solver_plan"])
            text = Path("logs", Path(r["trace"]).stem + ".log").read_text()
            assert ("Time limit reached" in text) == (d["status"] == "timeout")
            assert "Assessing feasibility" in text and text.count("Solving report") == 1
            for name, k in [
                ("Dual bound", "solver_bound"),
                ("Primal bound", "solver_primal"),
                ("Nodes", "nodes"),
            ]:
                match = re.search(r"^  " + name + r"\s+(\S+)", text, re.M)
                assert abs(float(match[1]) - d[k]) < 1e-5
            assert abs(d["lb"] - d["solver_bound"]) < 1e-6
        elif d["method"] == "joint":
            assert d["layers"][-1][2] == d["lb"]
        else:
            assert len(paths) == d["paths"]
            tree(d)
    print(
        n,
        "trains",
        len(batch),
        "runs checked. Independent LP / IP (min)",
        5 * n * n,
        10 * ip,
        flush=True,
    )
