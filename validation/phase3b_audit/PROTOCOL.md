# Audit protocol, fixed before any audit run (16 December 2026)

Object: `research/phase3b` at `d6213c6`. Slots are ten minutes. All declared cases are reported, whatever they show.

1. **Bounds.** Enumerate all joint B2 selections (about 3.7·10⁸) in C. Compare with the Phase 3B exact DP on the documented prices and on 30 random price vectors (seed 1), including prices below the penalty. Compare the relaxed DP with the exact minimum for n = 2, 4, 6 at every penalty 0 to 2n.
2. **Same problem.** Compare the feasible sets of the path rows, the compact MILP and the labelled DP, not only their optima.
3. **Branch-and-price.** Write a separate implementation for arbitrary releases and grids, with pricing by dynamic programming. Compare values, and count every LP-solved domain the same way for all methods.
4. **Timing.** Phase 3B code unchanged, in a copy, one fresh process per run, random order (seed 2). 21 repetitions for n = 2, 4, 6, 8 and 7 for n = 12, 16; MILP 5 repetitions for n = 12 and 1 for n = 16. Report median and quartiles. Time path construction separately.
5. **Incumbents** for n = 4, 6, 8, 12: (a) the original convoy, (b) the same with the last train one slot late, (c) westbound convoy first, (d) greedy dispatch in release order, (e) none.
6. **Irregular releases,** horizon max release + n + 5 (this reproduces the regular cases). Alternating E, W unless stated. n = 4: 0000, 0022, 0145, and E,E,W,W at 0123. n = 6: 000000, 002244, 014589, and E,E,E,W,W,W at 012345. Plus four random sorted vectors for each n, uniform on 0..n (seed 3).
7. **Grids.** B2 at 10, 5 and 2 minutes.

SOP settings for items 5 to 7, fixed here: uniform prices μ = p = 1, and LP-optimal prices plus one with p = 1. No other prices are tried.
