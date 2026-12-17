"""Part 1. Exact and relaxed augmented DPs against exhaustive enumeration. Usage: check_bounds.py ENUM4_BINARY"""
import random, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction as F
sys.path.insert(0, "../../research/phase3b"); sys.dont_write_bytecode = True
from dynamic import aggregate, exact_aug                              # the code under audit

NAMES = ("AX", "XY", "YB", "X", "Y"); T = 12; REG = [(1, 0), (0, 1), (1, 2), (0, 3)]
def enum(mu, p, trains=REG, T=T):
    s = f"{T} " + " ".join(f"{d} {r}" for d, r in trains) + f" {float(p)} " + " ".join(str(float(mu.get((n, t), 0))) for n in NAMES for t in range(T + 1))
    v = subprocess.run([sys.argv[1]], input=s, capture_output=True, text=True, check=True).stdout.split(); return float(v[0]), *map(int, v[1:])
allrows = [(n, t) for n in NAMES for t in range(T + 1)]
def full(u): return {r: F(u) for r in allrows}

if __name__ == "__main__":
    t0 = time.time(); half = full(F(1, 2))
    for r, v in ((("XY", 4), F(1, 2)), (("YB", 2), F(3, 2)), (("YB", 4), F(1)), (("YB", 5), F(1, 2))): half[r] += v
    jobs = [("uniform p=0.5+documented", half, F(1, 2))] + [(f"uniform p={p}", full(p), F(p)) for p in (F(1, 4), F(1, 2), F(3, 4), 1, F(5, 4), 2, 3)]
    rng = random.Random(1)
    for k in range(30):
        p = F(rng.randint(0, 12), 4); top = rng.choice((2, 4, 8))
        jobs.append((f"random {k} p={p}", {r: F(rng.randint(0, 4 * top), 4) if rng.random() < .6 else F(0) for r in allrows}, p))
    with ThreadPoolExecutor(6) as ex: res = list(ex.map(lambda j: enum(j[1], j[2]), jobs))
    bad = 0; below = 0
    for (name, mu, p), e in zip(jobs, res):
        q, _ = exact_aug(4, T, mu, p, 10); ok = abs(float(q) - min(10, e[0])) < 1e-8; bad += not ok; below += any(v < p for v in mu.values())
        print(f"{name:26s} enumeration {e[0]:9.4f}  DP {float(q):9.4f}  {'OK' if ok else 'MISMATCH'}   minimisers {e[3]} of which infeasible {e[4]}", flush=True)
    print(f"mismatches {bad} of {len(jobs)}; vectors with some price below p: {below}; selections {res[0][5]}, feasible {res[0][2]}, IP {res[0][1]}  [{time.time()-t0:.0f}s]")
    print("\nrelaxed DP against the exact minimum, uniform prices mu = p")
    for n in (2, 4, 6):
        Tn = 2 * n + 4; K = n * (n + 1) // 2; line = []
        for p in range(0, 2 * n + 1):
            a, _ = aggregate(n, Tn, p); t = time.time()
            q = exact_aug(n, Tn, {(s, t_): F(p) for s in NAMES for t_ in range(Tn + 1)}, F(p), K)[0]; dt = time.time() - t
            assert a <= q <= K, (n, p, a, q); line.append(f"p={p}: {a} <= {float(q):g}")
        print(f"  n={n} (LP {n*n/2:g}, IP {K}): " + "; ".join(line) + f"   last exact DP {dt:.2f}s", flush=True)
    print("smallest integer p at which the relaxed DP reaches the IP:", {n: next(p for p in range(0, 4 * n) if aggregate(n, 2 * n + 4, p)[0] == n * (n + 1) // 2) for n in (2, 4, 6, 8, 12, 16, 24)})
    print("its two parts at p=n-1, after subtracting K (no first-entry split = second part without the 2p charge):")
    for n in (2, 4, 6, 8, 12, 16):
        _, (late, early) = aggregate(n, 2 * n + 4, n - 1); K = n * (n + 1) // 2
        print(f"  n={n:2d}: no entry at slot 1 {late-K}, entry at slot 1 {early-K} (+2p = {early-K+2*(n-1)}); LP {n*n/2:g}, IP {K}")
    assert not bad
