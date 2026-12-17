"""Part 4. Repeats the unmodified Phase 3B benchmark in a COPY of the checkout: run_timing.py COPY_ROOT OUT_CSV"""
import csv, json, random, subprocess, sys, time
from pathlib import Path
root, out = Path(sys.argv[1]) / "research" / "phase3b", sys.argv[2]
M = "bp strong clique wheel sop combined split weak_sop milp joint".split(); jobs = []
for n in (2, 4, 6, 8, 12, 16):
    for m in M + (["exact_sop"] if n <= 4 else []):
        reps = 21 if n <= 8 else 7
        if m == "milp" and n > 8: reps = 5 if n == 12 else 1
        jobs += [(n, m, r) for r in range(reps)]
random.Random(2).shuffle(jobs)
with open(out, "w") as f:
    w = csv.writer(f, lineterminator="\n"); w.writerow("n method rep status root lb ub nodes probes pricing rounds cuts cut_s sop_s solve_s wall_s".split())
    for n, m, r in jobs:
        t = time.perf_counter(); subprocess.run([sys.executable, "-B", "bench.py", str(n), m], cwd=root, check=True, capture_output=True); wall = time.perf_counter() - t
        d = json.loads((root / "traces" / f"{n:02}_{m}.json").read_text())
        w.writerow([n, m, r, d["status"], d["root"], d["lb"], d["ub"], d["nodes"], d["probes"], d["pricing"], d["rounds"], len(d["cuts"]), d["cut_s"], d["sop_s"], d["elapsed"], wall]); f.flush()
print("done", len(jobs))
