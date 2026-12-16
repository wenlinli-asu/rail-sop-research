# A meet at Y costs ten minutes more than the path LP predicts

**Phase 1 · 16 December 2026 · [Two-page teaching case](output/pdf/meet10.pdf) · [Inputs](cases.json) · [All results](comparison.csv) · [Research log](RESEARCH_LOG.md)**

Two identical trains meet on a three-section line. Each can independently find cheap paths, but the cheap choices cannot be operated together. With a single waiting place at Y, the optimum is **30 minutes of total arrival delay**. The complete path LP and the best separable Lagrangian bound are **20**. A second waiting place at Y removes the gap. A second place at X does nothing.

The question here is whether a precise gap exists and how the original second-order price detects it. This is a small analytical example. HiGHS already proves the integer optimum at its root after presolve. There is no demonstrated speed or search-tree advantage.

## 1. Which original problem?

The reproducible reference is the unmodified [T5 builder](../../upstream/second-order-pricing/sop/apps/single_track.py) in the repository's [pinned SOP source](https://github.com/asu-trans-ai-lab/second-order-pricing/tree/72a2e4aec62296e89e86d61ab672b80cf78c7d96). The replay begins with T5. The three sources make different modeling choices.

| Source | Time, movement and coupling | Objective |
|---|---|---|
| T5 `single_track.build()` | A–X–B. Five minutes per section plus one minute of protection. Departure delay in {0,2,…,12}, dwell at X in {0,2,…,8}. Two waiting places at X. No separate completion deadline. | Arrival delay, including origin hold |
| [Local E1 adapter](../../adapters/timetabling.py) | Fixed chain, headway after exit, unrestricted buffers between cells. The [E1 runners](../../experiments/E1_timetabling/) also use delay-limited pools. | Completion minus release |
| [Zhou and Zhong (2007)](https://doi.org/10.1016/j.trb.2006.05.003), pp. 323–325, (1)–(7), Fig. 2 | Ready times, fixed runs, minimum and maximum dwell, section clearance and a separate station arrival headway. The five-station sketch does not specify a full numerical instance. | Eq. (1) sums completion times. Releases are fixed constants. |

T5's source mentions Meng and Zhou. Their [N-track paper](https://experts.azregents.edu/en/publications/simultaneous-train-rerouting-and-rescheduling-on-an-n-track-netwo/) describes cumulative flows and rerouting. The numerical reference here comes directly from T5. No claim is made that T5 duplicates a data set in either journal article. The manuscript [V8.10](../../upstream/second-order-pricing/paper/SOP_V8.10_Manuscript.pdf), (2.5), (4.1)–(4.3), Table 2 and Propositions 1–3, supplies the pricing convention. See also the upstream [teaching chapters](../../upstream/second-order-pricing/docs/), in particular Chapter 2 on the two periodic formulations. The separate [RouteOpt implementation](https://github.com/asu-trans-ai-lab/sop-vrptw-routeopt/tree/e42766570334fdc5ab8f01b07dd4ceb573cdb11f) works with route lists and exact customer covers. Its assumptions are not imported into rail capacity rows.

### Common master and prices

Let $P_i$ contain the legal paths of train $i$. A section run of duration $\tau$ starting at $s$ incurs one unit on every integer minute of $[s,s+\tau+h)$ for clearance $h$, regardless of direction. In T5 a wait incurs one unit on the siding from arrival up to departure. Denote these incidences by $H_{rip}$ for row $r$, train $i$, path $p$, and let $u$ be capacities. For completion $C_{ip}$, release $r_i$ and free running time $f_i$, write $c_{ip}=C_{ip}-r_i-f_i$. The T5 master is

$$
\min \sum_{i,p} c_{ip}x_{ip}
\quad\text{s.t.}\quad
\sum_{p\in P_i}x_{ip}=1\ (\forall i),\qquad Hx\le u,\qquad x_{ip}\in\{0,1\}.
$$

These are the upstream D and H rows, with no E or G rows and no intrinsic quadratic cost. The full master LP takes $x\ge0$ with the same rows. For nonnegative prices $\mu$,

$$
L(\mu)=\sum_i\min_{p\in P_i}(c_{ip}+\mu^\top H_{:ip})-\mu^\top u
\ \le\ z_{\rm LP}\ \le\ z_{\rm IP}.
$$

Indeed a convex combination costs at least its minimum, and feasible usage earns no positive net charge. Maximizing this expression gives the LP dual by eliminating each train's free convexity price. Thus **optimal** LR equals the path LP by strong duality for a feasible finite master. An unfinished subgradient iteration need not attain it. Omitting a path can raise the minimum. No restricted-pool value is used as a full-pool certificate here.

### Why the earlier zero gaps occur

**T5 reproduction.** [First run](logs/first_reproduction.txt) and [structured replay](logs/solutions.jsonl) give 140 paths, 96 capacity rows and 22 minutes by both `dw_lp` and completed `exact`. The two start times are in route order.

| Train | Ready | First start | Second start | Dwell | Delay | Minimum priced cost |
|---|---:|---:|---:|---:|---:|---:|
| u1 A→B | 0 | 0 | 7 | 2 | 2 | 14 |
| u2 A→B | 3 | 13 | 20 | 2 | 12 | 12 |
| d1 B→A | 1 | 1 | 6 | 0 | 0 | 6 |
| d2 B→A | 6 | 14 | 19 | 0 | 8 | 14 |

AX starts in chronological order are 0, 6, 13, 19. XB starts are 1, 7, 14, 20. Each separation is at least six. The X waits are disjoint. On XB alone set prices at minutes $(6,9,10,12,16,18)$ to $(6,2,6,4,4,2)$. All four chosen paths minimize their priced costs over their 35 choices and all positive-price rows are saturated. Hence $14+12+6+14-24=22$ matches the feasible schedule. The executable checker tests all 140 individual inequalities. This is instance-specific complementary slackness, with no general integrality assumption.

**E1 `case04` and `case04o`.** Both have two trains ready at 0, three runs of 5 and clearance 3. The two free runs cost 30 in E1 units. In the same direction, every first start below 8 occupies cell 1 at minute 7. In opposite directions, every middle start below 13 occupies cell 2 at minute 12 because it cannot start before 5. In either case at most one unit of early mass fits. At least one unit must incur delay ≥8. Equivalently price the specified row at 8. The lower bound is $30+8=38$. Start tuples $(0,5,10),(8,13,18)$ attain it in the same direction and $(0,5,10),(0,13,18)$ attain it in opposite directions, in each train's route order. This proof holds even without a delay cutoff. The heterogeneous `case04g` and `case04og` already have positive gaps in the [archived E1 report](../../docs/milestone1_report.md). They are outside this new homogeneous design.

**Upstream periodic path example.** In [`periodic.py`](../../upstream/second-order-pricing/sop/apps/periodic.py), preferred departures are 0, 4, 1 on a cycle of ten. Price cyclic minutes 1 and 2 at one each. Minimizing cyclic deviation plus the prices of three occupied minutes gives 2, 0, 2, respectively, so the bound is $4-2=2$. Departures 8, 4, 1 attain 2 with disjoint reservations. Pairwise exclusions in its node formulation are weaker than a row for every train using a given minute. A zero value gap does not imply that every LP optimizer is integral.

## 2. One new instance, meet10

Use A–X–Y–B with three identical single-track sections. **XY is the middle bottleneck through its interaction with the Y approach.** Its physical capacity and speed are the same as on the outer sections. The earliest two entries on XY are 10 and 20, ten minutes closer than permitted. YB is shared by the west train leaving B and the east train approaching B.

* E is ready at A at 0 and visits AX, XY, YB. W is ready at B at 10 and visits YB, XY, AX. Departure is a decision. Both run ten minutes per section. A ten-minute **post-exit** clearance means 20 minutes between starts.
* Model every integer minute. For starts $(s_1,s_2,s_3)$ require $s_1\ge r_i$, $s_{j+1}\ge s_j+10$, $s_3+10\le60$. Keep protection beyond 60. All waits, including those at origin, are allowed within that budget.
* Each intermediate station has **one place for a stationary train**. A through movement consumes zero waiting minutes. No separate platform-entry or arrival-headway row is present. A waiting train stands clear of the section. These are the T5 resource semantics. One place means a siding can hold a train while another passes. This abstraction does not model all station throat movements.
* Compared with T5 we add one section and one station, set the requested timing, change releases and waiting capacities, and replace its finite even-minute menus by all waits within the horizon. The literal menus on the new corridor are tested separately. Compared with E1, the added finite waiting rows are essential. The E1 objective is obtained by adding 60 to every two-train delay objective. The absolute gap is invariant.

There are $\binom{33}{3}=5456$ E paths and $\binom{23}{3}=1771$ W paths by distributing slack over three waits and unused time. The model has 250 resource rows and two train rows. [The checked hand solution](witnesses.json) uses especially simple columns. Solver ties can produce a different optimum.

![The two half-path pairs and the feasible meet, with XY reservations](timetable.png)

### Four fractional paths suffice

| Train | Starts in route order | Arrival | Delay | Weight |
|---|---|---:|---:|---:|
| E | (0,10,20) | 30 | 0 | ½ |
| E | (20,30,40) | 50 | 20 | ½ |
| W | (10,20,30) | 40 | 0 | ½ |
| W | (30,40,50) | 60 | 20 | ½ |

Within a train the protected intervals of the alternatives are disjoint on each section. Each train therefore contributes at most ½ to any section-minute. There is no dwell. Total delay is 20.

For a lower certificate set $\mu_{XY,29}=\mu_{YB,29}=10$ with all other prices zero. In route order write $E=(x,a,z)$ and $W=(y,b,t)$. E pays both charges if $z<30$. Escaping one costs at least 10 in delay, and escaping both requires $a\ge30$, costing at least 20. W pays both if $b<30$, avoids one only with delay at least 10 and both only with $y\ge30$, costing at least 20. Both minima are 20. Thus $L(\mu)=40-20=20=z_{\rm LP}$. The solver's more dispersed optimum prices are recorded separately.

**Why no lottery over timetables can explain the split.** The four E/W pairings, ordered early/late on both axes, violate respectively XY, YB, XY and XY. Same-train alternatives are mutually exclusive. These four columns form a clique with fractional mass 2 and valid integer clique limit 1. No component row collects all four. The clique is evidence against those marginals, while the next proof covers *all* paths. A clique cut could remove this witness. Its effect on other optima has not been tested.

**Minimality.** Three sections are the minimum requested. One train gives a simplex over feasible paths and cannot exhibit a gap. Two opposing trains are therefore minimal. With two trains, if one uses just one path, each positive-weight path of the other must fit beside it on all integral capacity rows. Selecting its cheapest path cannot increase cost. So a strictly improving fractional solution needs at least two paths per train. This one attains that minimum. No minimality is asserted over all horizons, possible rail models or input encodings.

### Integer optimum by meet order

The following proof also handles a west release $d\in[0,10]$. Use $d=10$ for meet10. Let $D$ denote total arrival delay. Since $y\le30$ and $z\ge20$, W cannot start YB after E clears it. Thus $z\ge y+20$ in every legal timetable.

1. **W first on XY.** Then $a\ge b+20\ge d+30$. E alone loses at least $20+d$.
2. **E first on XY.** Then $b\ge a+20$. The Y waits are $[a+10,z)$ and $[y+10,b)$. If both are positive they overlap, since $a+10<b$ and $y+10<z$. One waiting place forces a through movement.
   * **E passes through Y.** Now $a+10=z\ge y+20$, hence $a\ge d+10$ and $b\ge d+30$. E loses at least $d$ and W at least 20.
   * **W passes through Y.** Now $y+10=b\ge a+20$, so $y\ge20$ and $z\ge40$. W loses at least $20-d$ and E at least 20. Their sum is at least $40-d\ge20+d$.

This proves $D\ge20+d$. At $d=10$ the integer certificate below achieves **30**. E waits 20 at Y. W is held ten at B, then passes E at Y at minute 30. Both finish at 50.

| Resource | E, starts (0,10,40) | W, starts (20,30,40) |
|---|---|---|
| AX protected | [0,20) | [40,60) |
| XY protected | [10,30) | [30,50) |
| YB protected | [40,60) | [20,40) |
| X wait | none | none |
| Y wait | [20,40) | none |

The delay gap is $30-20=10$ minutes, or $10/30$ of integer delay. Total travel time is 90 versus 80, so the same gap is $10/90$ of integer travel time. The optimal feasible schedule is an upper bound. The case proof gives its matching integer lower bound. [HiGHS](logs/meet10.log) separately reports primal and final best bound 30 after presolve. Its final best bound differs from the unstrengthened path LP value 20.

![Analytical decision tree, independent of the solver's search log](meet_order.png)

## 3. All designed comparisons

Each line changes only the stated parameter from meet10, except the separate upstream reference. The complete inputs are [here](cases.json). [CSV](comparison.csv) includes row and column counts and solver best bounds. Values are minutes of delay. Infeasibility has no assigned finite bound or gap.

| Configuration | Reason for the test | Full LP = optimal LR | IP | Difference |
|---|---|---:|---:|---:|
| T5 | Unchanged upstream reference | 22 | 22 | 0 |
| one_train | E alone | 0 | 0 | 0 |
| simultaneous | W ready at 0 | 20 | 20 | 0 |
| offset5 | W ready at 5 | 20 | 25 | 5 |
| **meet10** | **W ready at 10** | **20** | **30** | **10** |
| offset20 | W ready at 20 | 20 | 20 | 0 |
| extra_X | Two waiting places at X only | 20 | 30 | 10 |
| extra_Y | Two waiting places at Y only | 20 | 20 | 0 |
| fixed_starts | Both leave at readiness | 25 | 30 | 5 |
| T5_menu | Original 0–12 and 0–8 menus by twos, at each applicable stop | infeasible | infeasible | — |
| by50 | Finish by 50 | 30 | 30 | 0 |
| by49 | Finish by 49 | infeasible | infeasible | — |
| third_train | Add E2 ready at 20 | infeasible | infeasible | — |

**Why these controls matter**

* For every integer $0\le d\le10$, shift each train's nonstop path by either 0 or 20 with equal weights. This still gives LP delay 20. Price XY at 29 by $20-d$ and YB at $19+d$ by $d$. E avoids the YB charge only after losing $d$, and avoids XY only after losing 20. W avoids XY only after losing $20-d$, and avoids YB only after losing 20. Each priced minimum stays 20. E starts $(0,10+d,20+d)$, W starts $(d,30+d,40+d)$ give the matching IP value $20+d$ by the order proof. At $d=20$ the YB row at 39 alone priced at 20 and the integer table above give equality at 20. The delay difference varies with the release offset even at identical speeds.
* A second place at X leaves the lower proof intact. Two places at Y admit E $(0,10,30)$ and W $(10,30,40)$, both waiting there during $[20,30)$. They attain the LP bound 20. With two trains this also demonstrates why unrestricted E1 buffers remove this gap.
* With departures fixed, E $(0,20,30)$ and W $(10,40,50)$ attain 30. The same order proof still applies. The [full LP certificate](logs/solutions.jsonl) attains 25. With a deadline of 50 the optimum integer certificate still fits, but the last west fractional path is lost. A separate dual certificate gives 30, so removing that one path alone is not assumed to prove closure.
* By 49 every middle start belongs to $[10,29]$. Both trains cover minute 29. With three trains by 60 every possible middle reservation covers at least one of minutes 29 and 49. Three units of mass cannot fit in two units of capacity. Both arguments hold even for the LP.
* For T5_menu the W start on YB lies in $[10,22]$, forcing minute 29. E must start YB at or after 30, so with at most eight minutes of dwell it starts XY at or after 12 and no later than 30. It now forces XY minute 31. W must enter XY at or after 32, hence YB at or after 14. Repeat on YB at 33, XY at 35, YB at 37, XY at 39, YB at 41 and XY at 43. No W path remains. This argument removes only paths that cannot carry any positive mass.

For each feasible case [check.py](check.py) uses rational arithmetic on the recorded LP weights and prices. It reconstructs the individual paths independently from cumulative delays, verifies every train sum, weighted capacity and integer schedule, and computes the dual minima over every individual menu. A matching feasible LP value and dual value certify the LP. A matching integer schedule certifies zero gaps. The four remaining cases use the order lower bound above. For infeasible cases it verifies the stated row arguments. No enumeration of joint schedules or new DP is needed.

## 4. What the original second-order price detects

The following is a mathematical property of **this instance at the two specified prices**. It need not hold at other optimal duals, at another time resolution or on another set of rows. For the binary one-path selections $x\in X$ without hard capacity rows, introduce integer slacks $s\ge0$ and residuals $r=Hx+s-u$. With the V8.10 convention,

$$
q(\rho)=\min_{x\in X,\ s\in\mathbb Z_+^m}\left(c^\top x+\mu^\top r+\rho\|r\|_2^2\right),\qquad \rho\ge0.
$$

The upstream [`row_term`](../../upstream/second-order-pricing/sop/core.py) minimizes over the slack in **both** terms, using `rho_code = 2 * rho`. The best integer slack can leave a negative residual on an unused priced row. Replacing this calculation by squaring only positive violations changes the problem. For every selection the linear part is at least $L(\mu)$ because $\mu^\top s\ge0$. Any feasible selection can fill spare capacity by slack to make $r=0$. Thus $20\le q(\rho)\le30$. A heuristic choice supplies an upper estimate of this minimum only. For two trains using a common row, the expansion of its squared residual contains the product of their incidences with coefficient $2\rho$. This interaction is missing when each train optimizes independently at a fixed linear price.

### A closed form for meet10

**Claim.** $q(\rho)=20+10\min(\rho,1)$ in minutes of delay.

**Two witnesses bound the minimum from above.** The legal meet has zero residual at cost 30. The illegal shared wait from extra_Y costs 20, saturates both priced rows, and violates exactly ten unpriced Y minutes by one. Filling all unused rows by slack gives $20+10\rho$. The minimum is at most the smaller of these values. [`price_check.py`](price_check.py) checks both witness costs at the tie using unchanged upstream functions. It also checks each individual priced excess and the two-start overlap inequalities below. The proof of the opposite inequality follows.

**Lower bound for every selection.** Write $[P]$ for a zero-one indicator. Let $e,w$ be each train's priced cost above its independent minimum 20, before adding slack. The two prices imply

$$
e=z-20-10[z\ge30]-10[a\ge30],\qquad
w=t-30-10[b\ge30]-10[y\ge30].
$$

Both are nonnegative. The linear cost including the capacity constant and slack is $20+e+w+\mu^\top s$. Let $V$ count doubly used section or waiting minutes. Each such row contributes at least one to $\|r\|_2^2$ for every nonnegative integer slack. We show

$$
e+w+V\ge10.
$$

Consider the pairs $(\alpha,\beta)=(a,b)$ on XY and $(y,z)$ on YB. Their overlap is $v=(20-|\alpha-\beta|)_+$. In both pairs $10\le\alpha\le40$, $20\le\beta\le50$. The excess of the train owning $\alpha$ is at least $(\alpha-30)_+$, and that of the train owning $\beta$ is at least $(\beta-40)_+$, or at least $\beta-20$ if $\beta<30$. These inequalities follow from the two formulas and the running times.

* If $\beta<\alpha$, then $v\ge40-\alpha$. Adding the first excess reaches 10.
* If $\alpha\le\beta<30$, then $v\ge30-\beta$. Adding the second excess reaches 10.
* If $30\le\alpha\le\beta$, then $v\ge50-\beta$. Adding the second excess reaches 10.

If any case applies on either section, the result follows. Otherwise $a,y<30$ and $b,z\ge30$. Then $e=z-30$ and $w\ge b-30$. The XY overlap plus $w$ is at least $a-10$, and the YB overlap plus $e$ is at least $y-10$. The Y waits overlap for at least $20-\max(a,y)$ minutes because neither ends before 30. Summing gives at least $\min(a,y)\ge10$. No term is counted twice.

Therefore $e+w+\rho V\ge10\min(\rho,1)$, proving the claim for **all** binary path selections and integer slacks. At $\rho=1$ a legal and an illegal minimizer tie. For $\rho>1$ every minimizer has zero residual, since a nonzero residual strictly raises the objective from its value at 1. This is an exact analytical result. The generic unit-residual sufficient threshold from V8.10 would give 10 here. It is conservative. The exact threshold here follows from the ten-minute overlap inequality. It does not rely on a numerical parameter search.

## 5. Replay and scope

From the research checkout with Python 3.12 and the [repository dependencies](../../requirements.txt), use a normal, non-optimized interpreter so checks remain enabled.

```bash
git submodule update --init
cd research/phase1_single_track
python -B check.py
PYTHONHASHSEED=0 python -B run.py
python -B check.py
python -B price_check.py
python -B figures.py
```

The first check runs on the saved certificates with only the standard library. The runner regenerates `comparison.csv`, `logs/solutions.jsonl` and native HiGHS MIP logs here. The captured console transcript [replay.txt](logs/replay.txt) and first reproduction are historical records. Small numerical differences, solver ties and timing changes can occur across versions. The supplied checker verifies the recorded decimal prices and weights exactly. Other solver builds may require rational reconstruction if they print roundoff.

The new code reuses E1 schedule generation, the upstream `Column` and `Problem` representation, `dw_lp`, `lagrangian`, T5 `exact`, and the repository's existing path model. No original runner or upstream code was edited. Only individual train menus were generated for the new master. No independent Phase 2 MILP implementation, joint enumeration, joint-state DP, branching benchmark, VRP reproduction, or integrated experiment was attempted. The decision tree depicts the proof. The native solver trace is in the log. Existing search logs refer only to the models named there.
