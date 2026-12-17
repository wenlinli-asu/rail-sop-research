# Bound audit and independent proofs

Units are ten-minute slots unless explicitly labeled minutes. [Phase 3A](../phase3a_b2/DERIVATIONS.md) uses E1, E2, W1, W2 for column IDs. Timed runs renumber paths in release order E1, W1, E2, W2, ... and sort triples lexicographically inside a train. Never mix IDs between these two files. Delay equals completion time minus readiness and three free running slots. Add 180 minutes for the B2 sum-of-completions objective of [Zhou and Zhong (2007), equations (1)–(7)](https://doi.org/10.1016/j.trb.2006.05.003).

## 1. The LP certificate

A vertex is a train and a legal ordered triple of starts. Two vertices conflict if they use the same train or the same physical row. A start at $t$ occupies its undirected section at $t,t+1$. Each arrival at X or Y occupies its arrival slot. Rows of $D$ select trains and rows of $H$ these resources. All have RHS one. If $M$ contains valid cuts with right sides $b$, the full LP and its dual are

$$
\min\{d^\top x:Dx=1,\ Hx\le1,\ Mx\le b,\ x\ge0\},
$$

$$
\max\{\mathbf1^\top\pi-\mathbf1^\top\mu-b^\top\nu:
D^\top\pi\le d+H^\top\mu+M^\top\nu,\ \mu,\nu\ge0,\ \pi\text{ free}\}.
$$

Here $d_j=c_i-i-2$ when the last start is $c_i$ and the release is $i$. Multiplying the column inequalities by feasible $x$ proves every dual bound. The original [B2 master certificate](../phase3a_b2/certificates/master.json) gives 18 positive columns, four free prices, ten positive physical prices and 18 positive clique prices. Their exact objective is $451/18-53/6-127/18=55/6$. The [new certificate](certificates/strength.json) supplies separate primal and dual records for each strengthening below. Each includes the complete support as (ID, weight), train prices, physical triples (resource, slot, price) and positively priced cuts (RHS, IDs, hub, price). Only cliques need positive prices in these duals.

[The checker](audit.py) independently tests all 589 dual inequalities and sums all prices with rational arithmetic. It checks clique membership by pairs and exhaustively extends every clique of the positive support. Every full clique intersects the positive support in a clique of identical mass. This makes the test complete without listing all cliques globally.

| Continuous master, always with all cliques | Positive columns in the saved primal | Delay in minutes |
|---|---:|---:|
| Original | 18 | 275/3 |
| One documented wheel | 18 | 275/3 |
| That wheel and all odd holes | 18 | 275/3 |
| All odd holes and all single-hub odd wheels | 19 | 275/3 |
| Documented wheel and documented eight-path rank inequality | 19 | 275/3 |

The rank case is a separate check of those two inequalities. No closure under arbitrary rank or multi-hub cuts is claimed. See the [uncapped reoptimization log](logs/strength.txt). Adding the one wheel excludes the original point of mass $13/6>2$. Continuing from this model added three more wheels. At the final 19-column support the generator checked 121 chordless odd holes and 149 rim–hub pairs, counting rims of length at least five. These are counts for the final support only.

### Why odd-wheel separation is complete

For a rim of length $2k+1$ and common neighbor $h$, at most $k$ mutually compatible rim paths fit if $h$ is absent, and none if present. Thus $x(R)\le k(1-x_h)$. For an odd-hole row set $x_h=0$. Each adjacent pair sums to at most $1-x_h$ by a clique. If one rim vertex has zero weight, delete it and match the remaining path into $k$ edges. Summing those clique constraints excludes a violation. A zero-weight hub reduces to an ordinary odd cycle. All possible violations therefore have a positive rim and either no hub or a positive hub.

[strength.py](strength.py) generates violated induced cycles and wheels after clique separation. The independent check uses a different test. Restrict to the support, or to the positive neighbors of a fixed positive hub. Put $a=1-x_h$ and edge lengths $a-x_i-x_j\ge0$. An odd cycle violates its inequality exactly when its length is below $a$. Duplicate each vertex into even and odd copies, crossing parity along each edge. An odd closed walk is a path from a vertex to its other copy. Exact shortest paths find no such path shorter than $a$. This also excludes non-induced simple odd cycles. The zero-mass argument extends the result to the full graph. No convergence tolerance or assumption about unseen cliques enters this conclusion.

Two practical linear controls **do** close B2 on the stated grid. Rounding $55/6$ up to an integer gives ten slots. Independently, fixing a single middle entry gives two LP bounds of ten (section 4). Neither operation raises the continuous all-wheel optimum itself.

## 2. The augmented certificate

Use [the upstream V8.10 paper](../../upstream/second-order-pricing/paper/SOP_V8.10_Manuscript.pdf), equations (2.5) and (4.1), and [its implementation](../../upstream/second-order-pricing/sop/core.py). Keep $Dx=1$ binary. Only the physical inequalities enter the following augmented minimum. Even the combined run prices cuts in its LP and then takes a maximum with the physical-row SOP bound, avoiding double counting.

$$
q(\mu,p)=\min_{x,s}\{d^\top x+\mu^\top r+p\,r^\top r\},
\qquad r=Hx+s-\mathbf1,\quad s\in\mathbb Z_+^m,\quad \mu\ge0,\quad p\ge0.
$$

Any feasible selection can set $r=0$, proving $q\le z_{\rm IP}$. A single trial selection has the reverse relation to the minimum and cannot certify the bound. At row load $l=0$ the slack optimum is either zero or one, yielding $\min(0,p-\mu_u)$. At $l\ge1$ slack zero minimizes, giving $\mu_u(l-1)+p(l-1)^2$. Thus row costs are nondecreasing with load. Negative prices at $p=0$ would be unbounded below in slack. For positive $p$ the envelope would be unchanged even if negative multipliers were allowed. Replacing any price below $p$ by $p$ attains zero at zero load and weakly increases the minimum at positive load, since slack zero was always available. We actually use the upstream nonnegative domain.

Consequently for optimization we can write $\mu=\lambda+p\mathbf1$, $\lambda\ge0$. The exact row minimum becomes $\lambda_u(l-1)+p\,l(l-1)$. This substitution depends on the integer-slack rule and on these prices. It cannot replace the general fixed-price formula. The [B2 augmented certificate](../phase3a_b2/certificates/sop.json) supplies the following two sides of the optimized bound.

* **Upper witnesses on what any prices can achieve.** In Phase 3A IDs let A=(0,220,470,579), B=(34,320,340,505), C=(40,330,340,505). Their (cost, sum of $l(l-1)$) pairs are (8,2), (8,4) and (10,0). The equally weighted pairs AB and AC have average load at most one on every row. The minimum over joint choices is at most each average. Its price term in that average is nonpositive. Together with feasible C these yield the ceiling $\min(8+3p,9+p,10)$. No averaging of feasible timetables is assumed.
* **Matching lower witnesses.** At $p=0$ use the LP prices in section 4. At $p=1/2$ add to the uniform half price the increments XY@4 of 1/2, YB@2 of 3/2, YB@4 of 1 and YB@5 of 1/2. At $p=1$ use all ones. An independent temporal DP gives exactly $8,19/2,10$. The earlier [checker](../phase3a_b2/verify.py) uses a different reverse-train search. Both are run by [audit.py](audit.py). The dual-price ceiling and these attainable values are the two certificates for the max-min problem. There is no claim that the max-min is the ordinary LP dual.
* **All penalties.** The minimum is jointly concave in $(\mu,p)$ as a minimum of affine functions for fixed binary choices and slacks. Interpolate the witness prices on successive intervals, giving the chords as lower bounds. They meet the upper lines exactly. Hold prices at one above $p=1$ and use monotonicity. In minutes the optimal bound is $\min(80+30p,90+10p,100)$. It exceeds the clique and wheel LP above $7/18$. Infeasible A ties the feasible optimum at one. Never infer feasibility from the value alone.

**Independent temporal DP.** At each slot keep the six cumulative leg counts, three per direction, and previous starts per physical section. A move selects any number of available trains for each leg from those already at its origin. In each direction, exchangeability after release is exact because the wait cost of all released unfinished trains is additive and there are no train-specific constraints afterwards. Every count transition lifts to a labelled transition by picking that many available labels. The counts cannot be used unmodified after individual branching. A row is charged once when all its contributions are known. Section load is current plus previous starts, station load is the sum entering that station simultaneously. Include trailing protection. Precharge $f(0)$ even on unused rows and then pay $f(l)-f(0)\ge0$, plus one for each released unfinished train that waits. A partial cost at or above the feasible cap cannot improve the minimum. This handles infeasible joint selections, including multiple simultaneous starts. The separate hard-capacity DP in [dynamic.py](dynamic.py) retains the progress of each labelled train and the last used section mask and rejects violations. Cost-to-date in each fully processed layer bounds all completions from that layer. At a guard stop only completed layers enter the reported lower bound.

## 3. Grid and multiplier units

The measured series uses a ten-minute grid. The following exact transfer concerns aligned refinements of B2, with all windows including their protection tails and unchanged physical rows. Split ten minutes into $k$ equal steps of width $\Delta=10/k$ minutes. For each common phase $j=0,\ldots,k-1$ map start $s$ in fine steps to $\lceil(s-j)/k\rceil$. This monotone map commutes with coarse translations. It preserves feasible timing differences and averages to $s/k$. A rounded window occupies coarse slot $t$ precisely when the fine window occupies $kt+j$. [audit.py](audit.py) checks these identities for 10, 5, 2 and 1 minute grids.

Projection preserves LP feasibility by row sampling. Preimages of clique vertices that conflict still conflict, since compatible fine paths would round compatibly. Lifting aligned times repeats rows. Thus ordinary LP, clique LP and IP transfer. Lifting the all-wheel primal gives the same upper value on finer grids because its positive subgraph is unchanged, and any violating rim would need positive support. The transferred clique lower bound supplies equality. The special fixed-ID inequalities refer to the coarse IDs.

For SOP in coarse objective units, repeat each price divided by $k$ and use $p/k$ on fine rows. A fine choice with slacks has exactly the average augmented cost of its rounded choices with sampled slacks. Lifting any coarse minimizer and repeating slacks gives equality. Conversely any fine multipliers sum by row block to coarse prices on aligned lifted choices. Restricting to those choices upper bounds the fine minimum, so the optimized envelopes agree. With costs in minutes the per-row multiplier is $\Delta\mu_u$, the paper coefficient is $\Delta p$ and the code argument is $2\Delta p$. The numeric threshold of one in normalized units therefore means code arguments 20 and 2 for ten- and one-minute rows with minute costs. Integer ceilings, path counts, raw multiplier vectors, individual split decisions, timings and tree sizes are grid specific.


## 4. Family-wide certificates, independent of every solve

Let $n$ be even, label trains by $i=0,\ldots,n-1$ with east on even labels, and let $(a_i,b_i,c_i)$ denote increasing entry slots. Here $b_i$ is XY for every train and $y_i=c_i$ eastbound or $y_i=a_i$ westbound is YB. Throughout $T=2n+4$. Define $K=n(n+1)/2$.

**Ordinary LP.** Split each train equally between free running from $i$ and free running from $i+n$. In a given direction on each section, the union of the early and late departures is spaced two slots apart. At station arrivals the spacing within that direction is also two. Each direction therefore loads a row by at most one half. The total LP cost is $n^2/2$.

For a matching dual give each of XY and YB price $n-j$ at slots $2j$, $1\le j<n$, zero elsewhere. Let $u(t)$ sum both protected-slot prices for a start at $t$ on one of these sections. Then $t+2u(t)\ge2n-1$ for $t\ge1$. Eastbound $2c_i\ge b_i+y_i+1$, westbound $2c_i\ge b_i+y_i+3$. Addition and integrality give $c_i+u(b_i)+u(y_i)\ge2n+(i\bmod2)$. Thus choose $\pi_i=2n+(i\bmod2)-i-2$. Subtracting $n(n-1)$ in row prices from the train-price sum proves the claimed objective. The compact LP has the same value. The cumulative precedence inequalities imply ordered starts for the three marginals at every common quantile (successor quantile at least one slot after predecessor). Coupling each train by that quantile decomposes its marginals into legal paths with identical expected claims. The reverse projection sums path weights. Standing rows have redundant capacity $n$.

**Primal IP.** Run each eastbound train from $i$ and each westbound from $n+1+i$ without intermediate waits. The last eastbound enters YB at $n$ and the first westbound at $n+2$. The other sections have larger separation across convoys. The last eastbound arrives at Y at $n$ and the first westbound at $n+3$. At X the separation is larger. Completion is at most $2n+3$. The $n/2$ westbound trains each lose $n+1$ slots. This dispatch gives $K$ without consulting an optimizer.

**Lower bound with a single split.** If E1 does not enter XY at 1, all XY entries are at least 2. If it does, its Y arrival at 2 prevents W1 entering YB at 1. Every YB entry is then at least 2. In either case, starts on the designated section sum to at least $2+4+\cdots+2n=n(n+1)$. Converting to last starts adds at least $n$ in total, either one for everybody on XY or two for the westbound half on YB. Subtract $\sum_i(i+2)$ to get $K$. For each child LP use slot prices $2(n-j)$ at $2j+1$ for $1\le j<n$ on its section. Each start $t\ge2$ plus its price is at least $2n$. Subtract $n(n-1)$ over the resource prices. The same sum bound follows even fractionally. [check_runs.py](check_runs.py) checks both dual constructions on every individual path. This proof, which also works with arbitrary later horizons for the lower bound, explains the small tree sizes. The series measures certification with a strong feasible dispatch. It does not measure discovery of a good incumbent.

## 5. A computational SOP relaxation, with and without a sufficient penalty

Choose $\mu_u=p$ on every physical row. The minimized residual term is $p\,l(l-1)$, the penalty on ordered pairs sharing each row. Define $S_f(p)$ as the cost of placing $n$ anonymous starts in slots $f,\ldots,T-1$ on one section, minimizing the sum of those start times plus its row penalties. There is no upper limit on simultaneous starts. With $k$ dispatched so far and $v$ starts in the previous slot, choose $x=0,\ldots,n-k$, adding

$$
tx+p(v+x)(v+x-1)
$$

and moving to $(k+x,x)$. Start at $(0,0)$ and at the end require $k=n$ and add $pv(v-1)$ for the trailing row. There are $O(Tn^3)$ operations and $O(n^2)$ layer memory. The independent checker charges pairs of simultaneous starts twice at their start and neighboring starts once at the second start.

This computation must bound **infeasible** choices too. If either XY or YB has no start at 1, use that section with $f=2$. Otherwise, use XY with $f=1$. In that second case E1 and W1 both arrive at Y at 2, costing at least $2p$ on a distinct station row. All omitted row penalties are nonnegative. In either case $\sum c_i$ exceeds the chosen section start sum by at least $n$, giving

$$
L_{\rm agg}=\min\{S_2(p),S_1(p)+2p\}-K
\ \le\ q(p\mathbf1,p)\ \le\ z_{\rm IP}.
$$

This relaxation has its own value, which may be strictly below the exact augmented minimum. For B2 at $p=1$ it gives 6 slots, versus exact 10. The timed weak variant keeps the stronger ordinary LP value of 8. The relaxed oracle does not exploit the full exact penalty threshold.

**Why choose $p=n-1$ without fitting to the outputs.** The largest single-section price above is $2(n-1)$. For any price $u$ between zero and that maximum and any integer load $l\ge0$, $p\,l(l-1)\ge u(l-1)$ when $p=n-1$. For $l=0,1$ this follows directly, and for $l\ge2$ divide by $l-1$. The same linear certificate therefore gives $S_2\ge n(n+1)$ even with overlaps. Shifting those prices one slot earlier gives $S_1\ge n^2$. Spaced starts attain both bounds. Since $2(n-1)\ge n$, the aggregate bound reaches $K$. This is a **sufficient** penalty derived from the split. The argument provides no general advantage over that split and no minimum-penalty claim for larger sizes. The experiment computes both DP tables and charges them to each aggregate call.

## 6. Certified pricing and stopping

At any branch, let $P_i$ contain the paths respecting all its movement decisions. A restricted master has one artificial of cost 10,000 per train and real columns from the pool. Prices of the capacity and cut rows are taken as the nonnegative negatives of their numerical marginals and rounded to integer multiples of $10^{-8}$. Recompute, for every train, the **exact minimum over the full branch domain**

$$
\hat\pi_i=\min_{j\in P_i}\{d_j+H_j^\top\hat\mu+M_j^\top\hat\nu\}.
$$

Use $\sum_i\hat\pi_i-\sum_u\hat\mu_u-b^\top\hat\nu$ as the certificate. It is dual feasible even during column generation. Empty domains are infeasible. Positive artificial mass alone cannot fathom a node. The implementation checks for overflow before scaled integer evaluation. The independent checker uses unbounded Python integers. The restricted objective, reduced cost of any one generated path, and unverified raw dual values never substitute for this expression. Store the best certificate per branch domain, including probes, and each RMP's objective, corrected bound and newly generated path IDs in the trace. Corrected prices can produce tiny differences from an exact LP optimum. In particular 91.6666664 minutes in the B2 trace is safely below $275/3$.

Inherit every valid parent lower bound in both children. The minimum over open domains bounds the whole problem, capped by the incumbent. At an integer delay incumbent $U$, a lower bound strictly greater than $U-1$ in slots suffices. The strong baseline charges all probes and caches child solves. It can prune both children while recording just one processed parent. A probe counts its pricing calls even when a child is never popped for a new solve.

The archived [trace checker](check_runs.py) verifies every generated cut by its vertex incidences, every retained dual by complete individual pricing, every binary partition and every pruned leaf. It also checks incumbents, terminal native HiGHS statuses via numerical bounds and counts, DP layer endpoints and monotonic trajectories against the independent family optimum. Native solver bounds are numerical reports. The logs do not expose exact dual vectors for the solver’s internal cuts. The analytical certificates above establish the benchmark optima independently, including when an individual method times out. No benchmark optimum is injected into a timed run.
