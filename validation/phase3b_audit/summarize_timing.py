import csv, statistics as st
from collections import defaultdict
g = defaultdict(list); p3 = {(r["n"], r["method"]): r for r in csv.DictReader(open("../../research/phase3b/results.csv"))}
for r in csv.DictReader(open("logs/timing_raw.csv")): g[int(r["n"]), r["method"]].append(r)
w = csv.writer(open("logs/timing_summary.csv", "w"), lineterminator="\n"); w.writerow("n method reps median_ms q1_ms q3_ms min_ms max_ms wall_median_ms phase3b_ms nodes probes pricing counts_match_phase3b".split())
for (n, m), v in sorted(g.items()):
    s = sorted(1e3 * float(r["solve_s"]) for r in v); q = st.quantiles(s, n=4) if len(s) > 1 else [s[0]] * 3; o = p3[str(n), m]
    det = all(r[a] == o[a] for r in v for a in (("nodes", "probes", "pricing", "rounds", "cuts") if m != "milp" or n < 16 else ()) ) and all(r["status"] == o["status"] and (m == "milp" or abs(10 * float(r["root"]) - float(o["root_min"])) < 1e-5) for r in v)
    row = [n, m, len(v), *(round(x, 3) for x in (st.median(s), q[0], q[2], s[0], s[-1])), round(1e3 * st.median(float(r["wall_s"]) for r in v)), round(1e3 * float(o["solve_s"]), 3), v[0]["nodes"], v[0]["probes"], v[0]["pricing"], det]; w.writerow(row); print(*row)
