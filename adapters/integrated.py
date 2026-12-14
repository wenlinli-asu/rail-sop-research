"""Adapter (new): small integrated blocking + train-service + timetable instances -> upstream sop.core Problem (DEGH).

Two benchmarks, both small enough for exact checks. Every parameter says where it comes from.

I1  Example 5 four-yard line with trains on cells (paper Section 7.1 line; blocking layer = upstream
    sop/apps/blocking4.build(1.0), its columns, rows and costs unchanged).
    D_K  car flows (6): a column is a block chain of blocking4 (same cost, same forcing / min-volume / handling /
         link loads). A chain that transfers cars between blocks is expanded into one column per departure slot of
         each of its block trains, and its cost adds the cars' wait at the transfer yards (Appendix B row (29) in
         column form): C_carhr * cars * wait, wait = ((dep' - arr - T_cls) mod T_day) + T_cls.
    D_Y  yards a, b, c: blocking4 yard columns (sets of outbound blocks, C2 inside), plus their served-row loads.
    D_T  one candidate block train per block (u, v): 'not run', or run daily from u at a slot sigma in SLOTS,
         straight through to v (no dwell at the yards it passes); cost H * C_trmile * miles (Z2 of Appendix B).
    E    none.
    G    blocking4 forcing f:k:b (flow -> yard) and minimum volume min:b, as in E2.
    H    blocking4 handle:b, link:bc; cell:<section>@t, the occupancy of a single-track section in hour t of the
         cyclic day (Appendix B row (26b), Q_sec = 1; E1's cell rule): a train holds a section from entry to exit.
    Cross-layer rows (new):
      sv:b         sum_{S ni b} y_S - sum_sigma z_{b,sigma} <= 0      every built block rides its train (rows (11)/(16))
      tf:k:b@sigma x_{k, itinerary with b at sigma} - z_{b,sigma} <= 0  a transferring flow uses the train it was timed on
      cell:g@t     sum of trains on section g in hour t <= 1            (train-train, layer 3)
      Train capacity (row (15)) is not written: with Q_car = 90 cars per daily train and at most 1,100 cars per 70 days
      on any block (15.7 cars per day) it cannot bind (the E2 adapter's rule: rows that cannot bind are not written).
    Parameters: H = 70 days, C_trmile = 5 $/train-mile, C_carhr = 3 $/car-hour, T_cls = 6 h, Q_car = 90 and the speed
    of 3 one-hour steps per 100 miles are the Lecture 3 GAMS values (data_lecture3_l23.gms); section running times
    on the blocking4 miles (80, 150, 120): 3, 5, 4 h. SLOTS = (0, 12): two departure slots per day, coarser than the
    paper's 4-h slots, chosen by us so that the exact joint minimization stays small (stated with every number).
    C_start = 0 and no work events: block trains pass yards without work (Lecture 3 has C_start = 0).

I2  Two blocks at one bottleneck (paper Section 7.2, Table 9; Appendix A code rail_report.wait_fluid).
    D    block A (16 trains), block B (12 trains): 'main' (through the section) or 'alt' (Delta = 3 h per train).
         section s: one column per number of trains N = 0..28, cost W(N) = N/2 * max(0, N/Cap - T), Cap = 2, T = 5.
    E    R2:s  16 y_A + 12 y_B - N = 0   (the request row: trains layer 2 sends = trains layer 3 times).
"""
from __future__ import annotations

import itertools, os, sys
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parent.parent
UP = ROOT / "upstream" / "second-order-pricing"
if str(UP) not in sys.path: sys.path.insert(0, str(UP))
from sop.core import Column, Problem          # upstream (read-only)
from sop.apps import blocking4 as B4           # upstream (read-only)

H, C_TRMILE, C_CARHR, T_CLS, T_DAY, Q_CAR = 70, 5, 3, 6, 24, 90
SLOTS = (0, 12)
SECTIONS = [("a", "b"), ("b", "c"), ("c", "d")]
RUN = {("a", "b"): 3, ("b", "c"): 5, ("c", "d"): 4}           # hours: 3 steps per 100 miles (Lecture 3), rounded up


def sections_of(b):
    ys = "abcd"; i, j = ys.index(b[0]), ys.index(b[1])
    return [(ys[t], ys[t + 1]) for t in range(i, j)]


def occupancy(b, sigma):
    """(section, hour mod 24) cells a train of block b departing at sigma holds; and its arrival time."""
    t = sigma; cells = []
    for g in sections_of(b):
        cells += [(g, h % T_DAY) for h in range(t, t + RUN[g])]
        t += RUN[g]
    return cells, t


def wait(arr, dep):
    return ((dep - arr - T_CLS) % T_DAY) + T_CLS


def bname(b): return f"{b[0]}{b[1]}"


def build_i1(slots=SLOTS, trains=True):
    """trains=False returns upstream blocking4.build(1.0) itself (the layer-1 problem)."""
    base = B4.build(1.0)
    if not trains: return base, dict(slots=())
    blocks = B4.blocks(); dem = {f"{k[0]}{k[1]}": v for k, v in B4.DEMAND.items()}
    rows = dict(base.rows); cols = []
    cell_users = {}
    for b in blocks:
        for s in slots:
            for c in occupancy(b, s)[0]: cell_users.setdefault(c, set()).add(b)
    cell_rows = {c for c, us in cell_users.items() if len(us) >= 2}
    for c in sorted(cell_rows): rows[f"cell:{bname(c[0])}@{c[1]:02d}"] = ("<=", 1)
    for b in blocks: rows[f"sv:{bname(b)}"] = ("<=", 0)
    tf_rows = set()
    for c in base.cols:
        k = c.k
        if str(k).startswith("yard"):
            S = [] if c.name.endswith(":none") else [(x[0], x[1]) for x in c.name.split(":")[1].split("+")]
            cols.append(Column(k, c.cost, e=tuple(c.e) + tuple((f"sv:{bname(b)}", 1) for b in S), name=c.name))
            continue
        od, chain = c.name.split(":")
        if chain == "unserved" or "+" not in chain:
            cols.append(Column(k, c.cost, e=tuple(c.e), name=c.name)); continue
        ch = [(x[0], x[1]) for x in chain.split("+")]; cars = dem[od]
        for sig in itertools.product(slots, repeat=len(ch)):
            w = 0; e = list(c.e)
            for i in range(len(ch) - 1):
                arr = occupancy(ch[i], sig[i])[1]; w += wait(arr, sig[i + 1])
            for b, s in zip(ch, sig):
                r = f"tf:{od}:{bname(b)}@{s:02d}"; tf_rows.add(r); e.append((r, 1))
            cols.append(Column(k, c.cost + C_CARHR * cars * w, e=tuple(e),
                               name=f"{c.name}@" + ",".join(f"{s:02d}" for s in sig)))
    for r in sorted(tf_rows): rows[r] = ("<=", 0)
    for b in blocks:
        k = f"train {bname(b)}"
        cols.append(Column(k, 0.0, e=(), name=f"{k}:not run"))
        for s in slots:
            cells, arr = occupancy(b, s)
            e = [(f"sv:{bname(b)}", -1)]
            e += [(f"cell:{bname(g)}@{h:02d}", 1) for g, h in cells if (g, h) in cell_rows]
            e += [(r, -1) for r in tf_rows if r.split(":")[2] == f"{bname(b)}@{s:02d}"]
            cols.append(Column(k, H * C_TRMILE * B4.miles(b), e=tuple(e), name=f"{k}:dep {s:02d} arr {arr:02d}"))
    P = Problem("I1: Example 5 line, blocks on block trains, cells (two slots per day)", cols, rows=rows, writing="path",
                source="adapters/integrated.py: upstream blocking4 x1 + block trains + cells (Appendix B rows in column form)")
    return P, dict(slots=slots, cell_rows=len(cell_rows), tf_rows=len(tf_rows))


# ---------------------------------------------------------------- I2
CAP, T_WIN, N_A, N_B, DELTA = 2.0, 5.0, 16, 12, 3.0


def W(N):
    return 0.5 * N * max(0.0, N / CAP - T_WIN)


def build_i2():
    cols = [Column("block A", 0.0, e=(("R2:s", N_A),), name="A:main"), Column("block A", DELTA * N_A, name="A:alt"),
            Column("block B", 0.0, e=(("R2:s", N_B),), name="B:main"), Column("block B", DELTA * N_B, name="B:alt")]
    cols += [Column("section s", W(N), e=(("R2:s", -N),), name=f"s:N={N}") for N in range(N_A + N_B + 1)]
    return Problem("I2: two blocks at one bottleneck (paper Section 7.2)", cols, rows={"R2:s": ("=", 0)}, writing="path",
                   source="paper Section 7.2 / Table 9; W(N) of Appendix A rail_report.wait_fluid"), {}
