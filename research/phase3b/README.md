# Phase 3B · What does the stronger bound buy?

[Six-page B2 teaching example](output/pdf/phase3b.pdf) · [Recorded search trees and trajectories](figures/search.html) · [All 62 results](results.csv) · [Proofs and certificate guide](CERTIFICATES.md) · [Research log](RESEARCH_LOG.md) · [Protocol](PROTOCOL.md)

**The complete clique gap survives every ordinary odd hole and single-hub odd wheel on B2. Its exact value is 8⅓ minutes.** There are two inexpensive ways to finish the integer proof. Round the strengthened LP up on the ten-minute lattice, or split on E1 entering the middle section at its first opportunity. Even ordinary child LPs then give 100. SOP also reaches 100. The computations establish no general runtime advantage over the linear split.

[Meet10, B1](../phase1_single_track/README.md) remains the two-train analytical example. [B2](../phase3a_b2/README.md) remains the four-train comparison example. The size series follows B2's arrival rules. Its two-train member has a different waiting rule and horizon from B1. The branch contains no integrated model.

## 1. From the original VRP to train paths

The methodological reference is the pinned upstream [BPLab route engine](../../upstream/second-order-pricing/experiments/bplab_lib/bplab/vrp.py) and [ex2_vrptw4 data](../../upstream/second-order-pricing/data/instances/ex2_vrptw4/). Upstream credits the four-customer example to Desrosiers et al., Illustration 5.1. [vrp.py](vrp.py) runs the original engine unchanged, cross-checks route sequences and costs using the [separate upstream application](../../upstream/second-order-pricing/sop/apps/vrptw4.py), and independently enumerates covers. [Rational root and child certificates](certificates/vrp_nodes.json) · [Raw results](logs/vrp.txt) · [All six upstream rule traces](certificates/vrp.json).

* **Route pricing.** Depth-first search lists elementary depot-to-sink routes, propagating time with waiting, checking each time window and load at most five. The 18 routes include the empty one. One pricing call scans all routes that satisfy the node's arc restrictions. It minimizes $c_r-\sum_{i\in r}\pi_i$.
* **Restricted master.** Minimize route cost with nonnegative route weights and exact unit coverage of each of four customers. The initial pool is empty, with a cost-1000 identity artificial for each customer. The vehicle cap of four is redundant for nonempty exact covers. Given free customer prices, the bound $\sum_i\pi_i+4\min(0,\min_r\bar c_r)$ follows by summing reduced costs over at most four routes. After complete pricing and zero artificials the master certifies the LP. A positive artificial for a finite big-M model is insufficient by itself to prove general infeasibility.
* **Tree.** Best estimated bound first with insertion-order ties. The `first_arc` rule branches on the lexicographically first fractional aggregate arc. The zero child forbids it. In the one child every route touching either customer endpoint must use it. A shared route pool is filtered per node. The first integral cover establishes the incumbent. The integer ceiling prunes. The `strong` rule computes both child LPs by column generation for candidate arcs. The `st3` estimator uses proximal Lagrangian price steps, distinct from the integer-slack augmented minimum used here.
* **Result.** Half each of o–1–3–2–d, o–1–3–4–d and o–2–4–d costs 65.5. Prices $(13.5,17.5,6,28.5)$ satisfy all route inequalities and sum to 65.5. The first arc split is $x_{24}=0$ or 1. The two children give 74 and 75. Routes o–1–4–d and o–3–2–d cost 44 and 30. Direct partition enumeration confirms 74.

| Upstream rule | Processed | Dropped before solving | Pricing calls | IP |
|---|---:|---:|---:|---:|
| first_arc | 3 | 0 | 14 | 74 |
| first | 3 | 0 | 24 | 74 |
| st3 | 3 | 0 | 44 | 74 |
| strong | 2 | 1 | 26 | 74 |
| layer_st3 | 7 | 1 | 98 | 74 |
| layer_exact | 2 | 2 | 30 | 74 |

For rail we retain the filtered pool, complete pricing over individual domains, best-bound ordering, branching on aggregate movements, and ceiling test. A labelled train has its own convexity equation. Section and station rows are packing inequalities. A one branch fixes a specific train's movement. The fleet correction becomes one independently priced minimum per train. These differences require a rail master and pricing routine. No customer or vehicle model is applied to the railway.

## 2. B2 in sequence

1. **Formulate.** Use the [2007 single-track formulation](https://doi.org/10.1016/j.trb.2006.05.003), planned departures 0/10/20/30 minutes in alternating directions, three ten-minute runs, ten-minute clearance after exit and ten-minute station arrival headways. A feasible column is a triple of increasing starts on A–X–Y–B or its reverse. Subtract the fixed free-flow arrivals from total completion. The shared east-first convoy costs 100. [Another optimum](../phase3a_b2/timetable.png) illustrates four meets.
2. **Generate.** The ordinary [root trace](traces/04_bp.json) grows from 4 real paths to 26 of the 589 available paths in seven master solves. The certified lower trajectory, retaining zero, is approximately 0, 0, 0, 30, 47.5, 62 and 80 minutes. A restricted master alone cannot certify this bound. Half immediate and half 40-minute-late free runs for each train cost 80.
3. **Strengthen.** Forbid any pairwise-incompatible collection from having total mass above one. The [rational primal and dual](certificates/strength.json) give exactly $275/3$. The [documented wheel](../phase3a_b2/structure.png) has five rim paths with total weight 3/2 and an adjacent hub of weight 1/3. At most two rim paths fit if the hub is absent. Thus rim mass plus twice hub weight may not exceed two, but equals 13/6. Cutting the point leaves another optimal point. The complete odd-cycle check and the separate eight-vertex rank test both preserve $275/3$.
4. **Apply SOP.** On the physical rows, optimizing prices at each normalized penalty $p$ gives $\min(80+30p,90+10p,100)$ minutes. The timed exact DP at uniform prices and $p=1$ proves 100. The timed single-section relaxation at the same prices guarantees only 60, so we keep the 80-minute LP. At $p=3$ the relaxed DP certifies 100 in 0.133 ms of bound evaluation. Its derivation uses the same corridor structure as the split. The optimized envelope is an independently checked mathematical benchmark. The timed runs do not use a precomputed optimum table.
5. **Branch.** In the [ordinary run](traces/04_bp.json) E1 either enters XY at minute 10 or it does not. In the first child the arrival at Y excludes W1 entering YB at 10. In the other child XY starts no earlier than 20. In either case the four starts on one section sum to at least 200. Add at least 40 to reach all final starts, then subtract 140 for their free-flow times. Both LPs prove at least 100. Strong branching prices both probes and fathoms both before ordinary child processing. Compare [actual search records](figures/search.html) with the earlier [analytical split](../phase3a_b2/split.png) and [enumeration tree](../phase3a_b2/orders.png).

### B2 measured results

Every run starts and ends with a feasible upper bound of 100 minutes. Every method proves it on this size. Times are milliseconds of solve time from the recorded run, rounded. The LP bound is shown before integer rounding and before strong probes. The DP entry is its initial zero bound. A pricing call scans one complete train domain.

| Method | Root, min | Processed nodes | Pricing calls | Cut ms | SOP ms | Solve ms |
|---|---:|---:|---:|---:|---:|---:|
| Traditional B&P | 80 | 3 | 56 | — | — | 20.51 |
| Strong branching | 80 | 1 + 2 probes | 56 | — | — | 22.13 |
| Clique | 91.67 | 1 | 124 | 38.77 | — | 130.66 |
| Odd holes and wheels with cliques | 91.67 | 1 | 148 | 43.83 | — | 171.90 |
| Exact SOP DP | 100 | 1 | 28 | — | 1.72 | 12.66 |
| Relaxed SOP at 1 | 80 | 3 | 56 | — | 0.14 | 20.74 |
| Relaxed SOP at 3 | 100 | 1 | 28 | — | 0.13 | 10.76 |
| Cuts plus relaxed SOP at 3 | 100 | 1 | 148 | 43.57 | 0.14 | 171.53 |
| Linear split | 100 | 1 | 28 + 8 conditional scans | — | — | 10.23 |
| Compact MILP | 80 | 1 | — | — | — | 30.48 |
| Hard joint DP | 0 | — | — | — | — | 1.01 |

The labelled DP was fastest here. Strong branching reports fewer processed nodes while using the same 56 pricing calls as ordinary search. The wheel pass consumed additional time without changing the bound. The combined run was dominated by its linear work. Cut times include separation and row creation. Reoptimizing the larger master and pricing its rows are charged to total time.

## 3. Scaling the same conflict

The [inputs](instances.json) are generated by the rule below and verified against the code by the independent checker. The [protocol](PROTOCOL.md) fixes size, horizon, initial dispatch, branching and limits. Train $i=0,\ldots,n-1$ is ready at minute $10i$. Even labels go east, odd west. The horizon is $10(2n+4)$ minutes. The [proof](CERTIFICATES.md) gives ordinary LP $5n^2$ minutes and IP $5n(n+1)$ minutes. All cases are feasible with a positive plain gap. The two-train control closes under cliques. All 62 results, including zero residuals and unfinished solves, are in [results.csv](results.csv).

| Trains | Horizon, min | Paths | LP, min | IP, min | B&P ms | Strong ms | Relaxed SOP ms | Split ms | MILP ms | Hard DP ms |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 2 | 80 | 91 | 20 | 30 | 15.96 | 8.99 | 5.81 | 5.60 | 17.46 | 0.08 |
| 4 | 120 | 589 | 80 | 100 | 20.51 | 22.13 | 10.76 | 10.23 | 30.48 | 1.01 |
| 6 | 160 | 2,050 | 180 | 210 | 38.19 | 36.42 | 29.56 | 34.91 | 565.19 | 22.36 |
| 8 | 200 | 5,270 | 320 | 360 | 54.27 | 53.63 | 43.77 | 45.07 | 302.63 | 663.95 |
| 12 | 280 | 21,371 | 720 | 780 | 142.52 | 149.31 | 118.60 | 115.51 | 3,698.41 | 1,165.24¹ |
| 16 | 360 | 60,060 | 1,280 | 1,360 | 458.69 | 453.56 | 379.04 | 371.16 | 12,003.44² | 1,308.40¹ |

¹ The labelled joint DP reached the 200,000-state layer guard. The last complete lower bound was 200 minutes for both sizes, yielding 74.36% and 85.29% gaps.
² HiGHS timed out at 74 processed nodes with [1,340, 1,360] minutes and a 1.47% gap. The analytical and B&P proofs establish 1,360 independently. See the [native log](logs/16_milp.log).

The measured aggregate SOP method sets $p=n-1$, a sufficient price-based choice. The split has the same root strength at every size. Traditional B&P always picks the useful split on its own. Adding cuts at six trains actually changed the first decision and increased the tree from three nodes to five. All observed primal gaps are zero because the east-first dispatch is already optimal. These regular releases scale path counts and solution costs but leave a trivial disjunction. No runtime ranking can be generalized from one run per cell, especially differences of fractions of a millisecond.

## 4. Algorithms and measurement

[rail.py](rail.py) lists individual triples once, then applies exact integer scans for pricing and maintains a restricted master across nodes. It never materializes a joint schedule product. This is finite-domain pricing in the style of the upstream tiny VRP. Precomputing all single-train paths limits scalability as the horizon grows. No joint enumeration is hidden in a timing prepass.

* `bp` branches on the movement closest to half, with lexicographic train, leg and time ties. `strong` includes the earliest fractional middle entry, tries up to four candidates, compares the sorted pair of capped child bounds lexicographically, and stops once both sides fathom. Both use smallest inherited certified bound then FIFO. Child LPs are cached. The feasibility tolerance for generation and separation is $10^{-8}$. All B&P fathoming uses scaled integer certificates.
* `clique` separates at the root. `wheel` adds odd holes and single-hub wheels. With up to four trains the timed separator lifts violated support cliques in all train orders and looks for odd structures after clique violations cease. With larger supports it examines at most 256 maximal support cliques per pass, adds up to 24 violated clique rows, and examines up to 512 chordless cycles per pass in the odd variants. All cuts remain valid for pricing as new paths arrive. Six passes are allowed regardless of early integer ceiling. Sizes above four have **bounded separation only**. Their reported bounds cannot measure an all-clique or all-wheel gap.
* `exact_sop` runs the unbranched temporal augmented DP at $p=1$ on the two smallest sizes. `weak_sop` and `sop` use the projected DP at $p=1$ and $p=n-1$ respectively. `combined` takes the stronger of the cut bound and the latter DP. `split` evaluates conditional linear prices on both sides of the earliest middle movement. All enhancements are root-only. The common B&P fallback remains available when an enhancement falls short.
* `milp` uses the unchanged [Phase 2 builder](../../validation/phase2_independent/milp.py) with nonbinding station holding limits and a complete binary warm start. A separate continuous solve is charged for the root measurement. Native selection and branching are solver controlled. MIP gaps are zero, integrality tolerance $10^{-8}$. `joint` uses a labelled time-layer DP with incumbent pruning. Inapplicable method-specific counts and times appear as zero in the CSV. HiGHS internal cuts, sub-MIPs and heuristics are included in solve time, with no invented separate timing.
* Each final run uses a fresh sequential process on the same Apple M1 Pro, macOS arm64. HiGHS uses one thread. `solve_s` includes path construction, all pricing and master work, separation, SOP evaluation, checks internal to the solve and the MILP log. `wall_s` also includes interpreter startup, imports, result serialization and process exit. `peak_MiB` is the process RSS high-water mark through the solve, including imports. Cooperative limits allow small timing overruns. The CSV gives percentage gap $(U-L)/U$, primal gap $(U-z^*)/z^*$ and dual gap $(z^*-L)/z^*$. All delay columns in the CSV use minutes.
* [JSON traces](traces/) store times in seconds and objectives in **slots**, except for scaled integer fields `tree.lb`, `dual.lb`, `dual.prices`, `dual.pi` and the fourth field of each `rmp` record, which use $10^8$ units per slot. RMP records give domain, real column count, restricted objective, certified price bound and added IDs. Domain entries are zero-based train, leg, time and membership bit. Trajectories contain elapsed time, best global lower bound and feasible upper bound. Native MILP events are sampled. The [offline viewer](figures/search.html) renders the actual B&P links and bounds. Native HiGHS does not supply a complete parent-child trace in these logs.

## 5. Reproduce or check

From the repository root, use Python 3.12.4. Recorded dependencies were NumPy 2.5.5, SciPy 1.18.1, highspy 1.16.1, NetworkX 3.7 and ReportLab 4.4.9 for the PDF. Use ordinary Python with assertions enabled. The two audit commands only need the standard library and the saved repository files.

```bash
cd research/phase3b
python -B audit.py
python -I -B check_runs.py
```

To regenerate, first initialize the original pinned SOP submodule from the repository root. A full replay overwrites generated files and timings in this directory. Run in a fresh checkout to preserve archived timings. The commands below are sequential.

```bash
git submodule update --init upstream/second-order-pricing
cd research/phase3b
python -B vrp.py > logs/vrp.txt
python -B strength.py > logs/strength.txt
python -B audit.py > logs/audit.txt
python -B bench.py > logs/series.txt
python -I -B check_runs.py > logs/checks.txt
python -B teaching.py
python -B explorer.py
```

[Audit output](logs/audit.txt) · [Run checks](logs/checks.txt) · [Native and computational logs](logs/) · [Assumptions, corrections and open questions](RESEARCH_LOG.md). All validations here were carried out within this project. External review is still outstanding.
