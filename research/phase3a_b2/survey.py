"""All screening configurations. Units are minutes in the CSV and slots in the original console logs."""

import csv
from fractions import Fraction
from graph import build, master, enum
from master import certificate
import numpy as np


def designs():
    # Group offsets around simultaneous starts and one protected block between leaders.
    for e, w in [(2, 1), (0, 0), (0, 1), (1, 1), (1, 0), (1, 2), (2, 0), (2, 2), (2, 3), (3, 1)]:
        yield (0, e, w), 9, 1, 1, 1
    # Strengthen station headway, then shorten clearance relative to run.
    for r, h, g, T in [(1, 1, 2, 10), (2, 1, 2, 15), (2, 1, 1, 15)]:
        for e, w in [(r + h, r), (0, r), (r, r), (r + h + 1, r), (r + h, 0), (2 * r, r + 1)]:
            yield (0, e, w), T, r, h, g
    for T in (11, 12, 13, 14):
        yield (0, 2, 1, 3), T, 1, 1, 1


def four(data):
    paths, rows, H, D, adj = data
    first, second, west, last = [np.flatnonzero(d) for d in D]
    c = np.array([p[-1] for p in paths])
    best, count = np.inf, 0
    for a in first:
        for b in second[~adj[a, second]]:
            allowed = ~(adj[a] | adj[b])
            k = west[allowed[west]]
            m = last[allowed[last]]
            x, y = np.where(~adj[np.ix_(k, m)])
            if len(x):
                count += len(x)
                best = min(best, c[a] + c[b] + (c[k[x]] + c[m[y]]).min())
    return int(best), count


if __name__ == "__main__":
    with open("survey.csv", "w") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow("case E1 E2 W1 W2 horizon step run h g paths feasible LP clique IP residual cuts".split())
        for i, (release, T, r, h, g) in enumerate(designs(), 1):
            step = 10 // r
            data = build(dict(zip(["E1", "E2", "W1", "W2"], release)), T, r, h, g)
            z, n = enum(data) if len(release) == 3 else four(data)
            base, sol, cuts, hist = master(data)
            a = certificate(data, base)
            b = certificate(data, sol, cuts)
            lp, cq = [step * Fraction(s["value"]) for s in (a, b)]
            assert lp <= cq <= step * z
            row = [
                i,
                *[t * step for t in release],
                *([""] if len(release) == 3 else []),
                T * step,
                step,
                10,
                h * step,
                g * step,
                len(data[0]),
                n,
                lp,
                cq,
                step * z,
                step * z - cq,
                len(cuts),
            ]
            out.writerow(row)
            print(*row, flush=True)
