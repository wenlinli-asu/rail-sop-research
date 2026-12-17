# B2 · Proofs and verification guide

[Teaching example](README.md) · [Standalone checker](verify.py) · [Certificates](certificates/) · [Research log](RESEARCH_LOG.md)

## 1. Operating rules, variables and objective

[Zhou and Zhong, Transportation Research Part B 41 (2007), 320–341](https://doi.org/10.1016/j.trb.2006.05.003), equations (1)–(7), provide the physical model. B2 specializes that model to identical running times and a finite planning horizon. The planned departure is a lower bound. Delaying at the origin costs as much as delaying en route. The objective in (1) sums completion times. Subtracting a fixed free-flow completion sum leaves every optimizer and every absolute bound difference unchanged. Percent gaps here use **total delay**, so they depend on that choice of origin.

Except where minutes are indicated, use one ten-minute slot as the unit of time and cost. Train order is E1, E2, W1, W2, readiness $r=(0,2,1,3)$, horizon $T=12$. The eastbound route is AX, XY, YB. Westbound trains traverse the reverse route. Write $a_i,b_i,c_i$ for the three starts in route order and $m_{ij}$ for the start of section $j$ by train $i$. Each traversal lasts one slot. Hence $b_i=m_{i,XY}$. Each arrival at station $u$ has time $e_{iu}=m_{ij}+1$ for the section ending there.

$$
\begin{aligned}
\min d &= \sum_i [(c_i+1)-(r_i+3)] = \sum_i c_i - 14,\\
r_i &\le a_i,\quad a_i+1\le b_i,\quad b_i+1\le c_i,\quad c_i+1\le 12,\\
|m_{ij}-m_{kj}| &\ge 2 &&(i\ne k,\ j\in\{AX,XY,YB\}),\\
|e_{iu}-e_{ku}| &\ge 1 &&(i\ne k,\ u\in\{X,Y\}).
\end{aligned}
$$

The minimum dwell is zero and the maximum is nonbinding within the horizon. The section condition includes one slot **after** exit in both directions. Arrivals at a common terminal are already separated by the final section. There are no added departure, train-order, track-count or waiting restrictions. The delivered integer timetable has $d=10$, equivalent to 100 minutes of delay or 280 minutes summed completion. The [instance](instance.json) gives inputs in minutes.

A column $j$ is a legal triple for its train $i(j)$ before coupling. It claims the two slots $t,t+1$ on each section it starts at $t$, and one slot at each intermediate arrival, including an immediate through movement. These half-open windows include protection beyond the planning horizon. Let $H_{uj}$ indicate each such resource and time row $u$, $D_{ij}$ be train membership, $d_j=c_i-r_i-2$, and $x_j$ select a path. There are 57 nonempty physical rows with unit right-hand side. No terminal, redundant holding or clique rows enter the augmented objective. This row choice matters because duplicating even a redundant constraint can change a penalty.

$$
\min d^\top x,\qquad Dx=\mathbf 1,\quad Hx\le\mathbf 1,\quad x\in\{0,1\}^{589}.
$$

There are $\binom{12-r_i}{3}$ strict triples per train, giving 220, 120, 165 and 84. Every section and station disjunction is exactly a prohibition on intersecting windows. This proves equivalence for binary selections. The ordinary path LP uses $x\ge0$ in place of integrality. Its clique strengthening adds $Mx\le\mathbf1$ for all cliques of the conflict graph defined below.

## 2. A two-case proof of the integer optimum

The following argument uses only XY, YB, the arrival headway at Y and individual routes. It also explains why a single well-chosen branching decision can be powerful.

* If E1 does **not** enter XY at slot 1, all XY starts are at least 2. Four uses spaced two apart sum to at least $2+4+6+8=20$. Every last start follows XY by at least one slot, giving $\sum c_i\ge24$.
* If E1 **does** enter XY at slot 1, it arrives at Y at slot 2. W1 cannot start YB at 1, since that also gives arrival 2. No other YB use can start before 2. The four YB starts again sum to at least 20. YB is last for the eastbound pair and first for the westbound pair. The latter must add at least two slots each to reach their final starts. Again $\sum c_i\ge24$.

Subtract 14 to obtain $d\ge10$. The following two witnesses attain equality, in train order.

| E1 enters XY at slot 1 | E1 | E2 | W1 | W2 |
|---|---|---|---|---|
| No | (0,6,7) | (7,8,9) | (1,2,3) | (3,4,5) |
| Yes | (0,1,6) | (2,7,8) | (2,3,4) | (4,5,6) |

**A linear certificate in each child.** Split on the sum of E1 columns entering XY at 1, which is binary for a timetable. Fixing that sum to 1 saturates the Y arrival row at 2 even fractionally. In either child, let $t$ denote the entry on the section selected in the proof. For every surviving column $t\ge2$ and

$$
t+6H_{(j,3)}+4H_{(j,5)}+2H_{(j,7)}\ge8
$$

where $j$ is XY or YB and the column index is suppressed. This follows by checking starts 2 through 7, after which the time alone suffices. Sum with path weights. There is unit mass per train and unit capacity per priced slot, so total expected start time is at least $4(8)-6-4-2=20$. The same accounting gives $d\ge10$ in each ordinary child LP. [verify.py](verify.py) checks all surviving columns. This is a disjunctive proof on the coarse grid. The grid argument below transfers the integer optimum to finer grids without claiming that the very same binary split suffices there.

## 3. Independent numerical ground truth

[ground.py](ground.py) does not use the path master or its incidence array.

1. Enumerate strict triples directly. For each pair compare physical starts on corresponding sections and, for opposing trains, compare arrivals at each shared station. Same-direction arrivals already have the required spacing from their preceding sections. Intersect compatible sets for the remaining trains. This excludes only a conflicting pair and counts every surviving tuple once out of $220\cdot120\cdot165\cdot84=365{,}904{,}000$. Partition by the 24 strict XY orders for the [order tree](orders.png).
2. The full joint-state DP at boundary $t$ records the number of completed sections per train $k\in\{0,1,2,3\}^4$ and the mask $B$ of sections used at $t-1$. For every subset $S$ of released unfinished trains $U$, dispatch exactly $S$. Reject repeated sections, sections in $B$ and repeated destinations. Runs and arrival windows last one slot, so no other history affects the next move. The new mask $B'$ contains exactly the sections used by $S$. The transition minimizes $F_t(k,B)+|U|-|S|$ into $F_{t+1}(k+\mathbf1_S,B')$. Each charged slot is one unit of delay. Start at zero and end with all four counts equal to three. Prune only if a train lacks enough remaining slots even with no waiting. Carry all-prefix counts separately from minimum-cost counts, adding the latter on ties. This is a bijection with physical schedules on the coarse grid.
3. The unchanged [Phase 2 compact formulation](../../validation/phase2_independent/milp.py) uses binary starts $y_{ikt}$, one per train and leg. With cumulative starts $Y_{ikt}$ and run $R$ in grid steps, enforce $Y_{i,k+1,t}\le Y_{i,k,t-R}$ and sum starts over the relevant resource windows. Four standing places per station make the builder's waiting rows redundant. Only the final leg bears the delay cost. The [10-minute](logs/milp_10min.log) and [1-minute](logs/milp_1min.log) native HiGHS logs give final primal and solver dual bounds of 10 slots and 100 minutes respectively. These are solver reports. The two-case argument certifies optimality independently of numerical tolerances.

Enumeration and DP both find 390,898 feasible schedules and 24 optimal ones, with seven possible optimal XY orders. [integer.json](certificates/integer.json) includes all 24, the DP layer sizes, both MILP schedules and both solver best bounds. The standalone checker tests all saved schedules directly and cross-checks recorded counts. Rerun `ground.py` to recompute counts.

## 4. Exact LP and complete clique separation

Two distinct vertices are adjacent if they belong to the same train or share any physical row. A feasible timetable selects a stable set with exactly one vertex per train. Same-train edges matter even for disjoint physical times. A clique row has right-hand side one.

A lower certificate uses train prices $\pi$ free in sign and nonnegative physical and clique prices $\mu,\nu$. For every column require

$$
\pi_{i(j)}\le d_j+H_{\cdot j}^{\top}\mu+M_{\cdot j}^{\top}\nu.
$$

Summing with any feasible weights proves the bound $\sum_i\pi_i-\sum_u\mu_u-\sum_C\nu_C$. With $\nu=0$, the largest permissible train prices are the independent minima of the priced columns. This is exactly separable LR on the physical rows. LP duality and the certificates establish equality between its maximum and the full path LP.

* **Ordinary LP.** Give weight $1/2$ to each ID in $(0,90),(220,284),(340,470),(505,579)$. The train prices are $(6,4,6,4)$. Both XY and YB have prices $(3,2,1)$ at slots $(2,4,6)$, zero elsewhere. The primal and dual values are both $20-12=8$.
* **Complete clique LP.** The [18-column table](README.md) and [master.json](certificates/master.json) give the entire primal support. The train prices are $(11/2,127/18,7,11/2)$. The file gives ten positive physical prices and all 18 positively priced clique memberships with exact fractions. The dual value is $451/18-53/6-127/18=55/6$, equal to the weighted cost.

**Why no omitted clique can improve this value.** For nonnegative $x$, let $S$ be its positive support. Every clique $C$ has mass $x(C\cap S)$, and $C\cap S$ is a clique of the induced graph contained in some maximal support clique. Conversely every support clique is valid globally. Thus maximum support clique weight at most one proves feasibility for **all** path cliques, including ones that were never generated.

[graph.py](graph.py) enumerates maximal support cliques with NetworkX at each solve. For a violated one, it extends the clique over train groups in every group order. All compatible vertices in a group can be added together because that group is a clique. Skipped vertices remain incompatible as the clique grows, so each extension is maximal. This need not generate every global maximal clique. The [trace](logs/master.txt) has LP values approximately $8,8.25,8.95,9.16667$ and 421 distinct added maximal cliques. These intermediate values are solver diagnostics. [master.py](master.py) verifies maximality of each cut, reconstructs rational prices and weights, checks every reduced cost and tests all 66 maximal cliques on the final support. [verify.py](verify.py) independently generates the columns and recursively enumerates **every** clique on that support in rational arithmetic. It also checks every pair of vertices in every positively priced cut and all 589 dual inequalities. A restricted dual lower certificate and a complete primal upper certificate meet at $55/6$.

**Horizon check.** For a longer coarse horizon, extend the old primal with zeros and retain its old valid clique rows by path identity. Every newly admitted column has completion at least 13, so minimum new delays in train order are $(10,8,9,7)$, exceeding both sets of train prices. Extending all other prices by zero is dual feasible. Hence both LPs remain unchanged. Section 2 is independent of the deadline, so the integer optimum remains unchanged too. The shorter 110-minute case has its own direct check in [survey.csv](survey.csv).

## 5. Why the cliques miss the gap

The obstruction uses three train groups within a four-train fractional timetable. IDs give the column numbers in the [table](README.md). Read $Y@2$ as the arrival row at minute 20. The five edges of a chordless rim have these witnesses.

| Edge | Reason for conflict |
|---|---|
| 10–0 | Both belong to E1 |
| 0–364 | Both claim Y@2 and YB@2 |
| 364–231 | Both claim XY@5 |
| 231–220 | Both belong to E2 |
| 220–10 | Both claim XY@3 and YB@4 |

The hub 340 (W1's undelayed path) meets each of 10, 0, 364, 231 and 220 by XY@2, Y@2, common train, X@3 and XY@3 respectively. The other rim pairs are compatible. Let $R$ denote the rim. If the hub runs, no rim path can run. Otherwise an independent subset of a five-cycle has size at most two. Therefore

$$
\sum_{j\in R}x_j+2x_{340}\le 2.
$$

The clique optimum shown has $3/2+2/3=13/6$. In a lottery of feasible timetables with the same hub probability $1/3$, expected rim mass could be at most $2(1-1/3)=4/3$. The separate cliques fail to enforce this conditional limit. There is also an unweighted rank-two obstruction on $\{0,10,27,85,220,231,340,364\}$ with mass $13/6$. The checker verifies that every triple in it contains a conflict.

On the **18 positive columns** the graph has 94 induced five-cycles, no longer induced odd holes, five induced seven-antiholes and three violated five-rim wheel inequalities. Five-antiholes coincide with five-holes and are counted there. All odd-hole inequalities hold even on the full graph for this point because every weight is at most $1/3$ and $k/3\le\lfloor k/2\rfloor$ for odd $k\ge5$. All seven-antiholes in the support pass the rank-two test. These counts concern this support. A violation certifies that the point lies outside the integer hull. It does not determine the reoptimized value after wheel or rank cuts. The two-case argument above gives a different linear disjunction that already suffices.

## 6. Exact second-order pricing

The source is [Branch and Second-Order Pricing for Closing the Gap in Transportation Networks, V8.10](../../upstream/second-order-pricing/paper/SOP_V8.10_Manuscript.pdf), equations (2.5) and (4.1), at [upstream revision 72a2e4a](https://github.com/asu-trans-ai-lab/second-order-pricing/tree/72a2e4aec62296e89e86d61ab672b80cf78c7d96). Keep one **binary** choice per train. Relax only the 57 physical rows. Let $n=Hx$, $s\in\mathbb Z_+^{57}$ and $r'=n+s-\mathbf1$. Write $p\ge0$ for the paper's coefficient with cost in ten-minute units on the ten-minute grid. The source [core.py](../../upstream/second-order-pricing/sop/core.py) uses half the coefficient passed to it, so pass `rho=2*p`.

$$
q(\mu,p)=\min_{Dx=\mathbf1,\ x\text{ binary},\ s\in\mathbb Z_+^{57}}
\{d^\top x+\mu^\top r'+p\|r'\|_2^2\},\qquad \mu\ge0 .
$$

Any feasible timetable admits slack $s=\mathbf1-n$, giving cost $d^\top x$ and proving $q\le z_{\rm IP}$. At zero penalty this is ordinary LR. For fixed $\mu$ the minimum is nondecreasing in $p$. Jointly it is concave in $(\mu,p)$ as a pointwise minimum of affine functions. A trial augmented objective gives an **upper** estimate of this minimum. No such trial certifies a lower bound on the timetable.

### 6.1 Exact minimization

For a single row of price $u$ the minimizing slack gives

$$
f(0)=\min(0,p-u),\qquad f(n)=u(n-1)+p(n-1)^2\quad(1\le n\le4).
$$

At zero load one may leave the row empty at residual $-1$ or fill it at residual 0. At positive load slack zero suffices. Dropping the negative-residual option would change the result. First differences of $f$ are nonnegative and nondecreasing. In particular the first two are $\max(0,u-p)$ and $u+p$.

[audit_sop.py](audit_sop.py) uses a common denominator and integer arithmetic. After selecting E1 and E2, write their row load as $n$ and the two remaining binary incidences as $y,z$. Exactly

$$
f(n+y+z)=f(n)+\Delta f(n)(y+z)+\Delta^2f(n)yz.
$$

The last coefficient is nonnegative. Ignoring it gives a safe lower estimate of completion cost. Replacing each first difference by its value at zero gives a cheaper preliminary estimate. Prefixes are pruned only when these bounds cannot improve the incumbent. For surviving pairs the full expression is evaluated. The script checks every scalar table against upstream `row_term` and the minimizing selections against `al_value`. The integer calculations certify the result independently of these floating comparisons.

The separate standard-library verifier reverses the train order. It starts with $\sum f(0)$ and prices every path once at its initial increment $f(1)-f(0)$. Reusing an occupied row can only add to this. The sum of the cheapest remaining base costs therefore bounds any continuation. It verifies attainment and excludes every strictly cheaper tuple by recursive search. [sop.json](certificates/sop.json) records prices, argmins, breakpoints and fixed-price traces. The numerical cutting planes in [penalty.py](penalty.py) and [face.py](face.py) discover prices. Their stopping tolerances play no role in these certificates.

### 6.2 Optimal joint choice of prices and penalty

Raising a price $u<p$ to $p$ leaves $f(0)=f(1)=0$ and can only increase the other entries. Hence when **maximizing over prices** it suffices to set $\mu=\lambda+p\mathbf1$ with $\lambda\ge0$. Substitution gives the exact identity

$$
q(\lambda+p\mathbf1,p)=
\min_{x\text{ one per train}}\big\{d^\top x+\lambda^\top(n-\mathbf1)+pV(n)\big\},
\qquad V(n)=\sum_u n_u(n_u-1).
$$

The pair count emerges from upstream's integer slack and this price substitution. The identity is **restricted to these prices**. For arbitrary fixed $\mu$ use the original row function.

Three tuples certify the upper envelope. The load excess is one on each listed row. The first two tuples are infeasible.

| Tuple | IDs in train order | $d$ | Overloaded rows | $V$ |
|---|---|---:|---|---:|
| A | 0, 220, 470, 579 | 8 | YB@5 | 2 |
| B | 34, 320, 340, 505 | 8 | AX@6, XY@5 | 4 |
| C | 40, 330, 340, 505 | 10 | None | 0 |

For both pairs (A,B) and (A,C), average load is at most one on **every** row, checked directly in [verify.py](verify.py). The minimum over tuples is at most either average, whose $\lambda$ term is nonpositive. Tuple C by itself is feasible. Thus $\max_\mu q(\mu,p)\le\min(8+3p,9+p,10)$. Average infeasible tuples serve only to cap what any multiplier can achieve.

Matching lower certificates follow. Entries in this table are $\lambda$, so **add $p$ to every row** to get the actual $\mu$.

| $p$ | Nonzero $\lambda$ | Exact $q$ | One minimizing tuple |
|---|---|---:|---|
| 0 | Ordinary LP prices in section 4 | 8 | 0, 220, 340, 505 |
| 1/2 | XY@4 = 1/2, YB@2 = 3/2, YB@4 = 1, YB@5 = 1/2 | 19/2 | 0, 220, 364, 569 |
| 1 | None | 10 | 0, 220, 364, 569 |

Linearly interpolate the displayed prices between consecutive breakpoints. Joint concavity puts their values at least on the chord, exactly the upper envelope there. For $p>1$ hold $\mu=\mathbf1$ fixed and use monotonicity and the feasible ceiling. In minutes the optimum over multipliers is therefore

$$
Q^*(p)=10\max_{\mu\ge0}q(\mu,p)=\min\{80+30p,90+10p,100\}.
$$

It first matches the complete clique LP at $p=7/18$ and reaches the integer optimum at 1. At the latter value A also costs 10 with $\mu=\mathbf1$, despite its overload. For $p>1$ at those same fixed prices every nonzero residual costs strictly more than at 1, so all minimizers are feasible. Equality of a bound and the IP at the threshold is insufficient for timetable recovery.


### 6.3 Holding the LP-optimal prices fixed

Let $u^A$ be the ordinary LP vector in section 4. For a second vector $u^B$, use the following prices, zero on every unlisted row. Each entry is a fixed $\mu$, with no $p$ shift.

| Row | Slot 2 | 3 | 4 | 5 | 6 | 7 |
|---|---:|---:|---:|---:|---:|---:|
| XY and YB, each | 2 | 5/4 | 1 | 1 | 1/2 | 1/2 |
| Arrival Y | 5/4 | 0 | 1/4 | 0 | 0 | 0 |

Both give $q(\mu,0)=8$ by exact minimization. With $u^A$, fill unused rows in A from section 6.2. The only overload is unpriced and the resulting affine cost is $8+p$. With $u^B$, use paths $(0,220,449,569)$ of base cost 6. They overload YB@4 and YB@5 by one each, with price one each, giving $8+2p$. These are upper witnesses for every $p$. Exact values at $(u^A,2)$ and $(u^B,1)$ are 10. Concavity on the intervals, followed by monotonicity, proves

$$
q(u^A,p)=\min(8+p,10),\qquad q(u^B,p)=\min(8+2p,10).
$$

Every LP-optimal price vector has a threshold in $[1,2]$, with both endpoints attained. The lower endpoint follows from the unrestricted envelope. For the upper endpoint, the linear part of **every** selection and slack is at least 8. Nonzero integer residuals have squared norm at least one. Zero residual forces feasibility and a cost of at least 10. Thus $p=2$ suffices for any such vector.

[face.py](face.py) searches the LP-optimal face by imposing the ordinary dual inequalities, dual value 8, and cuts $d^\top x+\mu^\top r'+p\|r'\|^2\ge10$ from concrete selections and slacks. It minimizes $p$. The exhibited vector and the unrestricted upper witnesses certify the optimum of that search.

**Sensitivity in minutes.** Each entry uses a joint minimum over all selections and slacks. The last row optimizes prices separately at each penalty.

| Fixed prices or optimization | 0 | 1/4 | 1/2 | 3/4 | 1 | 2 | First exact $p$ |
|---|---:|---:|---:|---:|---:|---:|---:|
| $u^A$ | 80 | 82.5 | 85 | 87.5 | 90 | 100 | 2 |
| $u^B$ | 80 | 85 | 90 | 95 | 100 | 100 | 1 |
| Zero | 0 | 25 | 50 | 65 | 80 | 100 | 2 |
| Uniform 1 | −250 | −137.5 | −45 | 27.5 | 100 | 100 | 1 |
| Best over all $\mu$ | 80 | 87.5 | 95 | 97.5 | 100 | 100 | 1 |

For fixed prices the threshold trace starts at zero. At each $p$ below attainment an exact minimizer with slack gives a line of positive slope $b=\|r'\|^2$. Every penalty in $[p,p+(10-q)/b)$ leaves this same choice below 10. Iterate until equality. This explains the threshold traces for the two additional controls. At zero penalty the uniform prices charge 32 total claims against 57 units of capacity, giving a credit of 25 slots on a zero-delay selection. A negative lower bound is valid and weak.

## 7. Grid normalization and exact transfer

Take a refinement into $k$ equal steps per ten-minute interval, of width $\Delta=10/k$ minutes. This includes 10, 5, 2 and 1 minute grids. Keep every physical duration fixed. For each phase $\ell\in\{0,\ldots,k-1\}$ simultaneously map **every** start $s$ in fine steps to

$$
R_\ell(s)=\left\lceil\frac{s-\ell}{k}\right\rceil .
$$

The map is monotone, commutes with addition of multiples of $k$ in the sense $R_\ell(s+ak)=R_\ell(s)+a$, and fixes grid-aligned times in coarse units. All individual and selected pairwise difference constraints are therefore preserved from fine to coarse, including the deadline. Average rounded time is $s/k$ by writing $s=ak+b$ with $0\le b<k$. The same holds for delay in coarse units.

* **Integer and LP.** Every fine feasible timetable rounds to a coarse one at each phase. More generally, for a window of length $Lk$ starting at $s$, coarse row $t$ after rounding is occupied precisely when fine row $kt+\ell$ was occupied. This follows directly from $s\le kt+\ell<s+Lk$. Project each fractional path at a given phase and add weights of coincident columns. Every capacity holds by sampling. For a coarse clique the preimage is a fine clique, since two compatible fine paths from different trains would remain compatible after common rounding. Multiple preimages of one path are in the same train group. Hence the clique LP projects too. Averaging objectives gives a coarse lower bound on each fine optimum. Conversely lift coarse starts to multiples of $k$, repeating each row across $k$ steps. Any fine clique on those lifted columns is a coarse clique by exact preservation of aligned conflicts. Zero weight on other fine columns completes the reverse inequality.
* **SOP.** Work initially in coarse cost units on both grids. Repeat each coarse multiplier divided by $k$ on its $k$ fine rows, and set the fine penalty to $p/k$. For any fine joint choice and integer slacks, sample each slack on the same phase as its row. Its fine augmented objective is exactly the average of $k$ coarse augmented objectives, hence at least the coarse minimum. Lifting a minimizing coarse choice and repeating slacks attains equality. For arbitrary nonnegative fine prices, restricting the fine minimum to these lifted choices gives at most the coarse minimum with prices **summed** across each group of $k$. Thus maximizing over all fine prices yields precisely the same envelope.

Finally change cost units to minutes. Multiply the entire augmented expression by 10. A coarse slot price $\mu$ becomes $\Delta\mu$ per fine row in minutes. The paper coefficient is $\rho_{\rm paper}=\Delta p$ and the upstream code argument is $2\Delta p$ for a minute objective. To obtain the best exact threshold $p=1$ the paper coefficients on 10, 5, 2 and 1 minute grids are respectively 10, 5, 2 and 1. Holding raw coefficients fixed while subdividing rows generally changes the effective penalty. The proof assumes aligned data, matched windows including their tails, and the stated physical row set. It does not transfer counts of optimal schedules or guarantee the same multipliers from a numerical LP solve.
