# B2 · Four trains leave a gap after every path clique

**Phase 3A · [Four-page teaching example](output/pdf/B2.pdf) · [Derivations](DERIVATIONS.md) · [Research log](RESEARCH_LOG.md) · [32 configurations](survey.csv) · [Certificates](certificates/)**

On a three-section single track, two eastbound and two westbound trains alternate their ready times. The plain path LP costs **80 minutes of delay**. Even with **all** clique inequalities the LP costs only **$275/3$ minutes**. The integer optimum is **100 minutes**. The remaining $25/3$ minutes are 8⅓% of the integer delay. This case distinguishes the strength of exact second-order pricing from that of complete path cliques. Its comparative computational effectiveness remains open.

## B1 and B2 answer different questions

[Meet10, now B1](../phase1_single_track/README.md), remains the two-train analytical example. [Independent validation](../../validation/phase2_independent/README.md) gives 20 for its LP and optimal LR, 30 for its IP and complete clique LP, and $20+10\min(\rho,1)$ for the particular B1 prices on a one-minute grid. With two trains and pairwise conflicts, the compatibility graph is bipartite. Its complement is perfect, so complete cliques suffice. See [Phase 2 derivations, section 4](../../validation/phase2_independent/DERIVATIONS.md). The Phase 2 [discrepancies](../../validation/phase2_independent/DISCREPANCIES.md) qualify the B1 interpretation, especially the waiting rule and multiplier dependence.

B2 uses the arrival headways of [Zhou and Zhong (2007)](https://doi.org/10.1016/j.trb.2006.05.003), pp. 323–325, equations (1)–(7). It has no station track-count or waiting-place restriction. The four-train design adds a second westbound train and more timetable slack to the first three-train control. Trains in the same direction are released one protected interval apart. The westbound pair is offset by half that interval. No cost weights or speed differences were introduced.

## Physical model and integer timetable

[Instance](instance.json) · A–X–Y–B · 120 minutes · all sections single track · ten minutes running and ten minutes clearance after exit, in either direction. Two arrivals at X or Y must be ten minutes apart, including through movements. Departure is no earlier than readiness. Intermediate dwell ranges from zero to the available horizon. The separate departure restrictions discussed in the paper's appendix are excluded from this base model. Section protection extends beyond the last usable start. The paper supplies the operating rules. The timetable inputs are new.

| Train | Route | Ready | Starts in route order | Arrival | Delay |
|---|---|---:|---|---:|---:|
| E1 | A→B | 0 | 0, 10, 60 | 70 | 40 |
| E2 | A→B | 20 | 20, 70, 80 | 90 | 40 |
| W1 | B→A | 10 | 20, 30, 40 | 50 | 10 |
| W2 | B→A | 30 | 40, 50, 60 | 70 | 10 |

E1 waits at Y from 20 to 60. E2 waits at X from 30 to 70. W1 and W2 pass each train on the way west. On each section the starts are exactly 20 minutes apart. Arrivals at X are 10, 30, 40 and 60, and arrivals at Y are 20, 30, 50 and 80. This schedule attains 100 and finishes 30 minutes before the deadline.

![Integer meets and all four fractional path mixtures](timetable.png)

## Exact comparison

| Quantity | Minutes of delay | How it was established |
|---|---:|---|
| Full path LP and best separable LR | 80 | Rational primal and dual on 589 paths |
| Complete path-clique LP | 91⅔ | Feasible for every clique, matching rational dual with 18 positive clique prices |
| Best augmented bound at normalized penalty ¼ | 87½ | Exact, falls short of cliques |
| Best augmented bound at normalized penalty ½ | 95 | Exact, exceeds cliques by 3⅓ |
| Best augmented bound at normalized penalty 1 | 100 | Exact, infeasible minimizers still tie |
| Feasible schedule above | 100 | Upper bound, checked from its starts |
| Enumeration and full joint-state DP | 100 | Both count 390,898 feasible schedules, 24 optimal |
| Compact MILP, 10-minute and 1-minute grids | 100 each | Incumbent and terminal solver best bound both 100 in minutes |

All schedule counts refer to the ten-minute grid. The compact one-minute solve has its own time-indexed decision variables. In the paper’s completion-time objective, add 180 minutes to every B2 delay value. The [grid equivalence proof](DERIVATIONS.md) covers the finer LPs and normalized SOP bounds without materializing their much larger path graphs.

**What remains fractional.** In the next table, `ID (starts) × weight` gives every positive column of the complete clique LP. Starts are minutes. All other weights are zero. IDs are zero-based in train order E1, E2, W1, W2, then lexicographic order of starts. The plain LP support and both duals are in [master.json](certificates/master.json) and [the readable solve trace](logs/master.txt).

| Train | Weight ⅓ each | Weight ⅙ each | Expected delay |
|---|---|---|---:|
| E1 | 0 (0,10,20) · 10 (0,20,30) | 27 (0,40,50) · 85 (10,60,70) | 16⅔ |
| E2 | 220 (20,30,40) | 231 (20,40,80) · 256 (30,40,50) · 314 (50,80,90) · 330 (70,80,90) | 25 |
| W1 | 340 (10,20,30) · 364 (10,50,60) | 470 (50,60,70) · 495 (70,80,90) | 26⅔ |
| W2 | 569 (60,70,80) | 505 (30,40,50) · 518 (30,60,70) · 554 (50,60,70) · 579 (70,80,90) | 23⅓ |

The obstruction is particularly small. Paths 10, 0, 364, 231 and 220 form a chordless five-cycle in that order. The fast westbound path 340 conflicts with the entire cycle. This **odd wheel** imposes

$$
x_{10}+x_0+x_{364}+x_{231}+x_{220}+2x_{340}\le2.
$$

Choosing 340 excludes every rim path. With 340 absent, at most two nonadjacent rim paths can run. The solution puts $3/2$ on the rim and $1/3$ on the hub, giving $13/6>2$. It satisfies all clique rows, even the triangles through the hub. This proves the marginals cannot be a lottery over legal schedules. The wheel excludes this point. Its effect on the entire optimal face has not been established.

![Odd wheel conflict and exact bound trajectories](structure.png)

## Second-order pricing

Use $p=\rho_{\rm paper}/\Delta$ when the objective is in minutes and a row covers $\Delta$ minutes. With the unchanged [upstream integer-slack convention](../../upstream/second-order-pricing/sop/core.py), the **best bound over all nonnegative physical-row multipliers** is

$$
Q^*(p)=\min\{80+30p,\ 90+10p,\ 100\}.
$$

The bound equals the clique LP at $p=7/18$ and exceeds it above that value. With two different fixed LP-optimal price vectors the curves are $\min(80+10p,100)$ and $\min(80+20p,100)$. They cross the clique bound at $7/6$ and $7/12$, respectively. The exact envelope comes from universal upper witnesses and matching joint minima. A feasible trial of the augmented subproblem gives an upper estimate of its minimum. Only a certified minimum or a proven lower estimate can support the timetable bound. [Derivation and price vectors](DERIVATIONS.md) · [Witnesses](certificates/sop.json) · [Validation output](logs/sop.txt).

The SOP study uses only physical rows. It does not include the clique cuts inside SOP. A separate odd-wheel or rank strengthening might reduce the remaining linear gap. The results do not establish an advantage over all linear cuts.

## One split proves the optimum

On the ten-minute grid, either E1 enters XY at minute 10 or it does not. If it does, it reaches Y at 20 and excludes a simultaneous W1 arrival. All four YB starts are then at or after 20. Otherwise all four XY starts are at or after 20. In either case the four starts on the selected section sum to at least 200. Reaching the last section adds at least 40 in total. Subtracting the four free-flow last starts, which sum to 140, gives **100**. The two children each admit a matching integer timetable. The [proof](DERIVATIONS.md) also works for their ordinary path LPs.

![Two-child mathematical bound tree on the ten-minute grid](split.png)

This small disjunction makes B2 a useful test of bound strength and a potentially easy branching problem. It gives no reason to assume a runtime advantage for augmented pricing.

## Independent checks and order tree

[Ground truth](ground.py) uses direct compatibility tests on ordered starts, a full joint dispatch DP and the [Phase 2 compact MILP](../../validation/phase2_independent/milp.py). See [all optima and all 24 middle orders](certificates/integer.json), [coarse solver log](logs/milp_10min.log), and [one-minute solver log](logs/milp_1min.log). The tree below groups the enumeration by precedence on XY. HiGHS reported one processed node in each solve. The one-minute solve also used a restart and sub-MIPs. No branch-and-price tree was run.

![Complete enumeration grouped by order of entering XY](orders.png)

## Reproduction

Run the standalone certificate checker first. It needs only the Python standard library. Solver and figure regeneration use Python 3.12.4, NumPy 2.5.5, SciPy 1.18.1, highspy 1.16.1, NetworkX 3.7 and Matplotlib 3.11.1. Use the [repository requirements](../../requirements.txt) plus NetworkX. Use a normal interpreter with assertions enabled. Run in this directory except for the initial submodule command.

```bash
git submodule update --init upstream/second-order-pricing
cd research/phase3a_b2
python -I -B verify.py
python -B survey.py
python -B master.py
python -B ground.py
python -B penalty.py
python -B face.py
python -B audit_sop.py
python -I -B verify.py
python -B figures.py
```

[`survey.py`](survey.py) regenerates the CSV. [`master.py`](master.py), [`ground.py`](ground.py) and [`audit_sop.py`](audit_sop.py) regenerate the certificates. The ground solver also replaces its two native logs. [`penalty.py`](penalty.py) and [`face.py`](face.py) reproduce numerical multiplier discovery. The analytical proofs and exact checks do not depend on solver convergence to the same dual. [`verify.py`](verify.py) rechecks the saved primal and dual evidence, schedules, graph obstructions and exact SOP minima by a separate search. Figures use the saved certificates. Console transcripts are kept under [logs](logs/).

Alternative LP bases can change path IDs in the support, multipliers and numbers of generated cuts across solver versions. Path numbering itself is deterministic for the same input. B1 and Phase 2 remain unchanged. No Phase 3B or integrated experiment is included.
