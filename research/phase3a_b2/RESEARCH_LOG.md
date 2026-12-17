# Phase 3A research log · 16 December 2026

## Scope and source review

Work is isolated under `research/phase3a_b2/` on `research/phase3a-b2`, based on `validation/phase2-independent` at `b3208cc`, which contains `research/phase1-single-track` at `87bf602`. The Phase 1 instance, Phase 2 files, upstream code, and submodule pins are unchanged. All work is local.

Before implementing B2, I reviewed the [Phase 2 README](../../validation/phase2_independent/README.md), [derivations](../../validation/phase2_independent/DERIVATIONS.md), [discrepancies](../../validation/phase2_independent/DISCREPANCIES.md), source and tests, [solver and comparison logs](../../validation/phase2_independent/logs/), and [certificates](../../validation/phase2_independent/certificates/). I compared the 100 recorded sensitivity rows with the corresponding trace. The first whitespace-based parsing check failed on the output layout. Parsing the labeled fields resolved it and the values matched.

[Meet10](../phase1_single_track/README.md) stays B1. Its ordinary LP and optimal LR are 20 and its IP is 30. At the stated B1 prices the one-minute-grid paper coefficient gives $20+10\min(\rho,1)$. Complete cliques also give 30. A two-train construction cannot establish a residual clique gap under pairwise feasibility. B1's standing-train rule is a separate modeling choice. Phase 2 verified that station arrival headways at 10 minutes also retain the plain gap.

For B2 I used [Zhou and Zhong (2007), equations (1)–(7)](https://doi.org/10.1016/j.trb.2006.05.003), including the distinction between exit clearance and spacing of station arrivals. The [upstream V8.10 manuscript](../../upstream/second-order-pricing/paper/SOP_V8.10_Manuscript.pdf) and [implementation](../../upstream/second-order-pricing/sop/core.py) fix the integer slack, sign and factor of two in the augmented objective. The original tiny single-track code uses a different path menu, as documented in Phase 1. No T5 menu restrictions were imposed on B2.

## Sequence of designs and failed hypotheses

Use the four stations A–X–Y–B and equal 10-minute running times throughout. E1 is ready at zero. First try two eastbound trains and one westbound train. Align or stagger releases relative to free runs and section protection to vary which train reaches the middle first. Then vary the relative importance of arrivals and section clearance, without changing the objective. If station headways alone are insufficient, place a second westbound train at the same protected interval as the eastbound pair.

[All 32 cases](survey.csv) record every tested configuration and its counts, with times and objective values in minutes. A blank W2 means three trains. `h` is post-exit clearance, `g` is minimum arrival spacing, `cuts` counts distinct maximal path cliques generated, and `residual` is IP minus complete clique LP. Values such as `85/3` are rational minutes. An ordinary LP may have the optimal objective and still return a fractional point violating a clique.

| Cases | Design and purpose | LP already equals IP | Additional cases closed by cliques | Residual gap |
|---|---|---:|---:|---:|
| 1–10 | Basic 10-minute clearance and arrivals, horizon 90, release offsets | 6 | 4 | 0 |
| 11–16 | Arrivals spaced 20 minutes, horizon 100 | 1 | 5 | 0 |
| 17–22 | Clearance 5, arrivals 10, horizon 75, step 5 | 1 | 5 | 0 |
| 23–28 | Clearance and arrivals 5, horizon 75, step 5 | 2 | 4 | 0 |
| 29–32 | Four trains, original 10-minute rules, horizons 110–140 | 0 | 0 | 4 |

The first control with readiness (0,20,10) has LP 40, clique LP 50 and IP 50. Three train groups permit odd holes in principle, but all 28 tested triples fail the residual-gap criterion. This is empirical evidence on these inputs, without a general three-train theorem or a claim of global minimality.

The first four-train design succeeds. Release E1, W1, E2, W2 in that order at ten-minute intervals, so the directional pairs are each separated by a full protected interval. This creates competing uses of the middle section and an early choice at Y between E1 and W1 arrivals. Both westbound trains must also pass both eastbound trains. The 110-minute horizon works. I selected 120 minutes (case 30) for a two-hour example with 30 unused minutes at the end of the displayed optimum. All four horizons yield $80,275/3,100$. The [horizon proof](DERIVATIONS.md) rules out a deadline artifact for all later coarse horizons.

Original console captures [first](logs/first.txt) and [station](logs/station.txt) use slots. The tuple lists E2 readiness, W1 readiness, horizon, run, clearance and arrival gap. It is followed by path count, ordinary LP, clique LP, IP, feasible count, optimum count, cuts and solve rounds. In [four](logs/four.txt) and [horizons](logs/horizons.txt), header rows give train count, E2, W1, W2, horizon, arrival gap, paths, feasible count, IP, LP, clique LP, cuts and rounds. The next line shows the fractional support and one integer optimum. The early probes used interactive drivers. [survey.py](survey.py) consolidates them into one replay with rational LP, exact support-clique and integer checks. Its [trace](logs/survey.txt) uses the CSV order.

## Certification and an important limitation

1. **Linear bounds.** Full-column ordinary and clique primal-dual certificates agree in rational arithmetic. Separating only maximal cliques of the positive support at each iteration covers all violations. All 421 extensions were checked for validity and maximality. The independent checker also enumerates every clique on the final support. See [master trace](logs/master.txt).
2. **Conflict structure.** Simple odd-hole cuts do not remove the displayed fractional point. A five-cycle with one common neighbor does expose a violation. Its weighted inequality and an eight-path rank-two inequality each fail by $1/6$. The [wheel diagram](structure.png) explains how the marginal probabilities conflict. Whether wheel cuts close the whole optimal face is unresolved.
3. **Integer optimum.** Direct enumeration, full dispatch DP and compact MILP agree. The separate count comparison is in [ground.txt](logs/ground.txt). The [10-minute](logs/milp_10min.log) and [minute](logs/milp_1min.log) HiGHS runs used one thread and zero absolute and relative MIP gap tolerances. Both report one processed node. Native reported times were 0.05 and 13.46 seconds on an Apple M1 Pro, macOS arm64. These are individual log readings, without any comparative timing claim. The minute solve restarted and used sub-MIPs. One reported node hides substantial root work.
4. **Simpler proof found during review.** Splitting only on E1's earliest XY entry forces either XY or YB to start no earlier than minute 20. A three-price certificate for that section gives 100 even in each child LP. The [two-child proof](split.png) and the [24 orders](orders.png) depict mathematical partitions. Neither depicts an executed branch-and-price run. This small split is a serious limitation if B2 is used to argue for a computational advantage.

## Augmented bounds and negative results

First I searched for a minimum sufficient penalty, with prices free to move, then for optimal prices at $1/2,1/4,3/4,1/8$. The numerical [threshold trace](logs/joint_initial.txt) and [fixed-penalty searches](logs/joint_points.txt) helped identify averaged upper witnesses. Intermediate restricted problems can overestimate a bound. Pricing values from these exploratory solves carry no certification on their own. Two exact selection searches and three rational breakpoints establish the complete [envelope](DERIVATIONS.md).

The LP prices returned by the solver reach 100 only at normalized penalty 2. Exploratory maximization of individual price coordinates on the LP-optimal face also produced vectors with threshold 2. Those preliminary basis probes did not identify the best face point. Instead, [face.py](face.py) minimized the penalty jointly with all prices restricted to that face, giving a vector reaching 100 at 1 ([trace](logs/face.txt)). Unrestricted optimization cannot do better at the threshold. The [fixed-price checks](logs/sop.txt) include zero and uniform controls. Optimizing multipliers at every penalty still falls short of cliques for $0\le p<7/18$. At $p=1$ the best bound reaches 100 and an infeasible tuple ties. A selected augmented minimizer must be checked for feasibility.

The one-minute MILP independently checks the integer optimum after refinement. The fine-grid LP, complete clique and normalized augmented conclusions follow by common-phase rounding and lifting. No fine-grid graph enumeration is claimed. The paper coefficient in minutes is $p$ times the row width in minutes. The code coefficient is twice that. This relationship depends on the specified resource rows.

## Replay and stopping point

Use the [reproduction commands](README.md) and [standalone transcript](logs/verify.txt). A fresh-directory replay regenerated the CSV, three JSON certificates, mathematical traces and teaching figures. Native solver timing is machine-dependent. The checker uses only the Python standard library and verifies exact rational bounds against the hand-proved IP. This is independent implementation evidence within one study, without an external replication claim.

B2 satisfies the requested strict clique gap. Whether an algorithm pays back the cost of the augmented minimization remains open. There was no traditional or enhanced branch-and-price experiment, tiny VRP replay, comparative benchmark, blocking integration, or remote publication in this phase.
