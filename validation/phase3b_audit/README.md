# Independent audit of Phase 3B

Object: `research/phase3b` at `d6213c6`. Audit branch: `validation/phase3b-audit`. Nothing under `research/` was changed. The [protocol](PROTOCOL.md) was fixed before the first run, and every declared case is reported.

**Verdict.** The mathematics is correct and the recorded results reproduce. I found no implementation error that changes a result. The computational part is narrower than the 62 runs suggest: it measures proof time on one family whose optimum is known in advance, starting from that optimum. On this family the relaxed SOP bound is a hand-derived linear branching argument in another form, and it takes the same time. No advantage for SOP is shown, and Phase 3B does not claim one.

Values are delay in minutes unless marked as slots. One slot is ten minutes.

## 1. Mathematical correctness

| Result | Status | Independent evidence |
|---|---|---|
| Exact SOP DP on B2 | certified | Equals full enumeration of 365,904,000 path selections on 38 of 38 price vectors, 25 of them with some price below the penalty ([log](logs/bounds.txt)) |
| B2 values 80, 95, 100 at p = 0, 1/2, 1 | certified | Enumeration for p = 1/2 and 1. LP value and witness A for p = 0 |
| Envelope min(80 + 30p, 90 + 10p, 100) | certified | Values above, concavity, and witnesses A, B, C recomputed: costs 8, 8, 10 slots, pair sums 2, 4, 0, average row load at most 1 ([log](logs/model.txt)) |
| Relaxed SOP DP is a true lower bound | certified for the regular family only | Proof checked. Relaxed ≤ exact ≤ IP at every integer p from 0 to 2n for n = 2, 4, 6 |
| LP 5n², IP 5n(n+1), convoy optimal | certified | All inequalities rechecked on every path for even n up to 40. IP also solved from scratch for n ≤ 16 |
| Clique bound 275/3 on B2, unchanged by odd holes and single-hub wheels | certified | Exact rational primal and dual over all 589 paths, own cycle search, and an own separation that stops at 91.6667 |
| Same LP, clique, IP and SOP values on aligned finer grids | certified | Projection proof checked on all 46,963 fine paths at 5 and 2 minutes, with no failure ([log](logs/traces.txt)) |

Points the brief asked about:

* **State aggregation.** Counts per direction lose nothing at the root, because released trains in one direction are interchangeable and cost the same per waiting slot. This fails after branching on a named train. Phase 3B uses the count DP only at the root, so it is valid there.
* **Omitted resources.** The relaxed DP keeps one section and drops the other rows. Every dropped term is nonnegative at μ = p, so dropping them can only lower the value.
* **Integer slack.** s = 0 or 1 is enough when μ ≥ 0. With s ≥ 2 the residual is already positive, and raising it costs more.
* **Units.** The code argument is 2p for paper coefficient p. Both are used consistently.
* **Pruning.** Partial costs are cut only at a known feasible value, so the result is min(value, cap), still a valid bound.
* **Bound or heuristic?** It is a minimum over all selections, infeasible ones included. At p = 1 on B2, 12 of the 36 minimisers are infeasible, so the value is a bound and its minimiser is not a timetable.

Two limits matter:

1. **The relaxed DP is specific to this family.** It hard-codes the release pattern and the argument about E1 and W1. Called for four trains it always returns 100. With releases 0, 0, 20, 20 the true optimum is 80, so using it there would give a false bound. Phase 3B never does this.
2. **Its strength comes from the case split.** Without the split on E1's first entry, its value at p = n − 1 is n(n−1)/2 slots. For n ≥ 4 that is below the plain LP: 60 against 80 on B2, 1,200 against 1,280 for 16 trains. The penalty p = n − 1 is sufficient but not minimal. In the sizes tested, n/2 is the smallest integer that works.

## 2. Branch-and-price

* **Pricing is a full scan of a stored path pool, not dynamic programming.** All single-train paths are listed first (589 for B2, 60,060 for 16 trains). This is exact and is disclosed. Building the pool is inside the solve time: 0.14 ms for B2 and 14 ms of 425 ms for 16 trains. My DP pricing gave identical minima on 300 price vectors. It is slower up to 12 trains and faster at 16 (0.59 against 1.11 ms per round), so scanning does not distort these timings. It would limit longer horizons.
* **Bounds.** All 102 stored node bounds were recomputed over the full branch domains with separate code. All 4,696 stored cuts are valid, all 76 pruned leaves are justified, and every tree is complete.
* **Master and branching.** Artificial columns cannot fathom a node. Branching on (train, leg, slot) covers every case. A node is pruned only when its bound exceeds the incumbent minus one slot.
* **Incumbents.** There is no primal heuristic. Each run starts from the convoy, which is already optimal.
* **Same problem.** Path rows, compact MILP and labelled DP accept the same timetables, not just the same optimum: 526 feasible plans for n = 2 and 390,898 for n = 4 by two methods each, and 450 of 450 sampled plans agree in the MILP.

## 3. Reproduction and fairness

All 62 cells were rerun with unchanged code: 1,014 fresh processes in random order. Bounds, statuses and counts match in all 62. The one exception is the 16-train MILP node count, which depends on the time limit (76 against 74). My medians are 0.56 to 1.40 times the recorded single runs.

**B2**

| Method | Raw root | Root after rounding | Domains solved | Pricing calls | Median ms (quartiles) | Recorded ms |
|---|---:|---:|---:|---:|---:|---:|
| Branch-and-price | 80 | 80 | 3 | 56 | 26.1 (24.9–27.1) | 20.5 |
| Strong branching | 80 | 80 | 3 (1 + 2 probes) | 56 | 26.1 (25.0–27.4) | 22.1 |
| Clique cuts | 91.67 | **100** | 1 | 124 | 145.9 (143.0–149.0) | 130.7 |
| Cliques, holes, wheels | 91.67 | **100** | 1 | 148 | 184.1 (179.6–189.5) | 171.9 |
| Exact SOP, p = 1 | 100 | 100 | 1 | 28 | 14.9 (14.3–15.8) | 12.7 |
| Relaxed SOP, p = 1 | 80 (DP alone 60) | 80 | 3 | 56 | 26.8 (25.4–27.8) | 20.7 |
| Relaxed SOP, p = 3 | 100 | 100 | 1 | 28 | 13.4 (12.8–14.1) | 10.8 |
| Cuts and relaxed SOP | 100 | 100 | 1 | 148 | 183.6 (179.4–193.9) | 171.5 |
| Linear split | 100 | 100 | 1 + 8 conditional scans | 28 | 13.4 (12.8–14.3) | 10.2 |
| Compact MILP | 80 | 80 | 1 node | – | 29.5 (28.9–30.3) | 30.5 |
| Labelled DP | – | – | – | – | 0.9 (0.8–0.9) | 1.0 |

**All sizes, median ms.** Seven repetitions for n = 12 and 16 (MILP five and one), 21 otherwise. Quartiles for every cell are in [timing_summary.csv](logs/timing_summary.csv).

| Trains | B&P | Strong | Relaxed SOP | Linear split | Clique | MILP | Labelled DP |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | 12.0 | 12.5 | 7.3 | 7.3 | 13.0 | 9.8 | 0.1 |
| 4 | 26.1 | 26.1 | 13.4 | 13.4 | 145.9 | 29.5 | 0.9 |
| 6 | 46.6 | 46.1 | 36.7 | 36.9 | 78.1 | 582.9 | 22.9 |
| 8 | 63.9 | 62.8 | 53.5 | 53.2 | 111.8 | 310.5 | 654.3 |
| 12 | 162.9 | 162.1 | 136.1 | 136.9 | 261.8 | 3,878 | 1,178 (state limit) |
| 16 | 520.3 | 508.5 | 424.7 | 408.3 | 657.9 | 12,006 (time limit) | 1,264 (state limit) |

How to read these:

* **SOP and the linear split take the same time,** within 4% at every size. Both are 1.2 to 1.9 times faster than plain branch-and-price, because they skip two child domains.
* **Plain and strong branching do the same work.** The "1 node" of strong branching is three solved domains, with the same 56 calls.
* **Most of the SOP time is not SOP.** The relaxed DP takes 0.1 ms on B2. The rest is column generation that this bound does not need. The same holds for the split.
* **Clique cuts are charged for passes they do not need.** On B2 the bound already rounds to 100 after pass 4 of 5.
* **For n > 4 the clique column is not a clique bound.** Separation is capped and gains nothing. My uncapped separation at n = 6 reaches at least 183.8, which rounds to 190, against 180 in the table.
* **The MILP is a weak baseline.** It uses dense rows and redundant station limits. A sparse version with the same start and tolerance proves 16 trains at the root in 2.8 s, where theirs needs 12.6 s and 112 nodes (one run each, [log](logs/fairness.txt)).

## 4. Benchmark limitations

The claim holds: the optimum is known in closed form and every initial convoy attains it. Simple dispatch in release order also finds an optimal plan at n = 4, 6, 8 and 12, so the family does not test finding good timetables.

**Other starting plans** (n = 4, 6, 8, 12; Phase 3B search code). Every run reached the correct optimum. With the three non-optimal starts (last train one slot late, westbound first, none), relaxed SOP used as many nodes as plain branch-and-price in 10 of 12 cases and one fewer in 2. Its bound equals the optimum, so it prunes only once an optimal plan is known. Trees grew to 27 nodes at n = 12. Cuts sometimes enlarged the tree ([log](logs/robust_incumbents.txt)).

**Irregular releases** (16 predefined cases). Nine have no gap at all. The other seven, with the regular n = 6 case for comparison:

| Releases (slots) | LP | Clique, raw → rounded | Exact SOP, μ = p = 1 | SOP, LP prices + 1 | IP | Domains, B&P → with SOP |
|---|---:|---:|---:|---:|---:|---:|
| 0,1,4,5 | 40 | 80 | 80 | 70 | 80 | 19 → 1 |
| 1,1,4,4 | 60 | 80 | 80 | 80 | 80 | 7 → 1 |
| 2,3,4,4 | 90 | 101.7 → 110 | 110 | 100 | 110 | 3 → 1 |
| 0,0,3,4 | 50 | 70 | 70 | 60 | 70 | 5 → 1 |
| 0,1,4,5,8,9 | 60 | ≥ 120* | 130 | 120 | 130 | 37 → 1 |
| 0,1,3,4,5,6 | 140 | ≥ 162.4* → 170 | 170 | 160 | 170 | 12 → 12 |
| 0,1,4,5,6,6 | 110 | ≥ 154.6* → 160 | 160 | 136 | 180 | 43 → 47 |
| 0,1,2,3,4,5 (regular) | 180 | ≥ 183.8* → 190 | 190 | 190 | 210 | 3 → 3 |

\* Stopped at a 60-second limit, so the full clique bound may be higher.

So behaviour does change. Gaps can be much larger than in the regular family. Exact SOP at unit prices closes six of these seven. Rounded clique bounds close all four at n = 4 and at least one of three at n = 6. Against that, SOP closes neither the regular n = 6 case nor 0,1,4,5,6,6, where it makes the tree larger. On E,E,E,W,W,W it falls below the LP (190 against 210). Plain branch-and-price solves every case in under 0.2 s. Sixteen small cases do not support a general ranking.

**Finer grids on B2**

| Grid | LP | Clique, raw → rounded | Exact SOP, p = 1 | IP | Domains, B&P from convoy / westbound first |
|---|---:|---:|---:|---:|---:|
| 10 min | 80 | 91.67 → **100** | 100 | 100 | 3 / 3 |
| 5 min | 80 | 91.67 → 95 | 100 | 100 | 5 / 9 |
| 2 min | 80 | 91.67 → 92 | 100 | 100 | 11 / 11 |

The finer clique values follow from the projection proof. A direct run at 5 minutes had reached 89.7 at its time limit. Automatic rounding therefore closes B2 only on the ten-minute grid, as Phase 3B says. Exact SOP keeps its value, but I computed it there with a soft-constraint MILP that took longer than the original problem (8.8 s against 1.5 s at 2 minutes), so this is a statement about the bound, not speed.

## 5. Final assessment

**Implementation errors.** None affects a result. One minor defect: `check_runs.py` crashes on traces made by running `bench.py n method` directly, because only the full series writes `wall_s`.

**Supported claims**

* The B2 gap survives all cliques, odd holes and single-hub wheels at 275/3.
* Exact SOP closes B2 from p = 1. The optimised bound passes the clique and wheel value above p = 7/18.
* One split on E1's first entry gives the integer optimum at every even size.
* The runs show no general speed advantage for SOP.

**Claims that need qualification**

| Claim | Qualification |
|---|---|
| Relaxed SOP reaches the IP at every size | Regular family only. It relies on the same hand-derived split as the linear method |
| One node with SOP | Needs an optimal starting plan. Otherwise the tree is usually that of plain B&P |
| Strong branching needs one node | Three solved domains, as in plain B&P |
| Clique results for n > 4 | Capped separation, not clique bounds |
| MILP slow or unfinished at 16 trains | True of this formulation and 12-second limit only |
| Recorded milliseconds | Single runs. Use the medians here |
| Scaling study | Tests proof effort on one solved pattern, not difficulty or plan quality |

**Is the timetabling study complete enough for the integrated case?** Yes for the model and a small certified example; no for computational claims. The formulation, bounds, units and certificates are sound enough to build on. Case A+B can start as a B2-sized formulation and certificate exercise. It should not inherit a statement that SOP is faster or scales better. Before any such claim, the timetabling study needs:

1. a relaxed SOP bound that works for arbitrary releases without a hand-written split;
2. instances where the starting plan is not optimal and plain branch-and-price has real work to do;
3. equal treatment of baselines: stop cuts once rounding proves the optimum, skip unneeded column generation, use the sparse MILP, and count solved domains.

Case A+B was not started.

## Audit notes

* **My own errors, all fixed before the reported runs.** The first enumeration program reused a loop variable and disagreed on all 38 vectors. My branch-and-price first failed because HiGHS shares one thread pool per process. My first MILP comparison used a looser tolerance than Phase 3B. One log was truncated and regenerated. About 60 timing runs were discarded and restarted because of slow imports.
* **Protocol deviations.** Releases 0,0,0,0,0,0 were infeasible in the declared horizon (LP, MILP and DP agree) and were repeated with four more slots. SOP on finer grids used a MILP instead of the DP. No clique separation was run at 2 minutes. The sparse MILP, trace replay and projection check were added.
* **Not independent.** The audit uses the same solver (HiGHS) and computer as Phase 3B, and covers its timed code and proofs. The VRP reference was replayed only, with identical output. Times in the incumbent, irregular and grid logs come from runs in parallel and are indicative.

**Files.** [rail2.py](rail2.py) is the separate implementation and imports nothing from Phase 3B. [enum4.c](enum4.c) and [check_bounds.py](check_bounds.py) cover the bounds, [check_model.py](check_model.py) the model and family proofs, [check_traces.py](check_traces.py) the stored certificates, [fairness.py](fairness.py) the cost breakdown, [robustness.py](robustness.py) and [sop_grid.py](sop_grid.py) Part 4, and [run_timing.py](run_timing.py) and [summarize_timing.py](summarize_timing.py) the repetitions. Outputs are in [logs](logs/).

```bash
cd validation/phase3b_audit
cc -O3 -o /tmp/enum4 enum4.c && python -B check_bounds.py /tmp/enum4
python -B check_model.py && python -B check_traces.py && python -B fairness.py && python -B sop_grid.py
python -B robustness.py A && python -B robustness.py B && python -B robustness.py C
python -B run_timing.py COPY_OF_CHECKOUT logs/timing_raw.csv && python -B summarize_timing.py
```
