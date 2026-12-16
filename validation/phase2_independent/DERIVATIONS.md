# Derivations

Notation: E starts AX, XY, YB at (x, a, z); W starts YB, XY, AX at (y, b, t). Run 10, post-exit clearance 10, so two starts on one section differ by at least 20. W is ready at 10. Delay of E is z − 20, delay of W is t − 30. Always a ≥ 10, y ≥ 10, z ≥ a + 10, b ≥ y + 10, t ≥ b + 10.

## 1. LP = 20

*Upper bound.* Half weight on E (0,10,20), (20,30,40) and W (10,20,30), (30,40,50). Every resource-minute carries at most 1 and the cost is 20.

*Lower bound.* Price 10 on XY@29 and on YB@29. E pays both unless z ≥ 30 (delay ≥ 10, saves one) or a ≥ 30 (so z ≥ 40, delay ≥ 20, saves both). Its minimum is 20. The same holds for W with b ≥ 30 and y ≥ 30. The bound is 20 + 20 − 20 = 20. The horizon is not used, so LP = 20 for every T ≥ 60.

## 2. Phase 1's integer proof

Each step was checked by hand and the conclusion by enumeration for every release 0 ≤ d ≤ 10. Two remarks:

* "W cannot start YB after E clears it" uses T = 60 (y ≤ 30). For longer horizons that order needs y ≥ z + 20 ≥ 40, so W alone loses at least 30. The optimum stays 30. At T ≥ 70 the schedule E (0,10,20), W (40,50,60) attains it with no intermediate meet.
* The inequality e + w + V ≥ 10 behind the augmented bound is correct, including the claim that no term is counted twice.

## 3. How far the multipliers matter

**For every LP-optimal μ: min(30, 20 + ρ) ≤ q(ρ; μ) ≤ min(30, 20 + 10ρ).**

*Upper bound.* The fractional optimum of §1 has no waiting, so all waiting rows at Y are slack in an LP optimum. By complementary slackness every LP-optimal μ is zero on them. Take E (0,10,30), W (10,30,40), of cost 20. It breaks exactly the ten rows Y@20 to Y@29, by one unit each. Slack fills every other row, so its augmented cost is 20 + 10ρ. A feasible optimum costs 30.

*Lower bound.* An infeasible selection has linear part at least L(μ) = 20 and ‖r‖² ≥ 1. A feasible selection costs at least 30 when r = 0; otherwise r has an entry of size at least 1 and its linear part is at least 20.

Phase 1's prices attain the upper bound. The worst prices found attain the lower bound, so the threshold over LP-optimal prices runs from 1 to 10. The value 10 is the generic threshold (z_IP − L)/δ² with δ = 1.

*Unbounded price set.* With T = 60 every XY start lies in [10, 40]. For m = 20, …, 29 every path therefore covers exactly one of the minutes m and m + 20. Adding the same amount to both prices changes no bound.

*Time step.* On a grid of Δ minutes the same violation occupies 10/Δ slots, so q ≤ 20 + (10/Δ)ρ and the threshold is at least Δ.

## 4. Cliques close every two-train gap

Join two paths if they cannot both be used. All E paths are pairwise joined, and so are all W paths. The complement of this graph is therefore bipartite. Bipartite graphs are perfect, and so are their complements. For a perfect graph, the clique inequalities with x ≥ 0 describe the convex hull of the stable sets (Chvátal, 1975). Requiring one path per train selects a face of that polytope, whose vertices are integral. The LP with all clique inequalities thus equals the IP.

This needs feasibility to be a pairwise property, which always holds for two trains. Separation is a minimum cut in the bipartite graph of *compatible* pairs. With three or more trains the complement is no longer bipartite and the argument fails.

*Asymmetric section cliques.* On one section, E starts in [p, q] and W starts in [q − 19, p + 19] conflict pairwise. The minute rows are only the members with q − p = 19. Adding all of them gives 70/3.

## 5. Gap in the Zhou and Zhong model

No track limit; arrivals of the two trains at a station differ by at least g. **For 0 ≤ g ≤ 20, IP = 20 + min(g, 10) and LP = 20.**

*IP, lower bound.* If W uses XY first, a ≥ b + 20 ≥ 40 and E loses at least 30. If E uses YB first, y ≥ z + 20 ≥ 40 and W loses at least 30. Otherwise b ≥ a + 20 and z ≥ y + 20. E then loses z − 20 ≥ y, and W loses at least b − 20 ≥ a. The total is at least a + y. Arrivals at Y are a + 10 and y + 10, so |a − y| ≥ g, and both are at least 10. Hence a + y ≥ 20 + g.

*Attained* for g ≤ 10 by E (0, 10, 30+g), W (10+g, 30, 40). For 10 < g ≤ 20 use E (0, 40, 50), W (10, 20, 30), of cost 30, whose arrivals at Y are 30 apart and at X are 20 apart.

*LP.* The fractional solution of §1 still works: the arrivals at Y are at 20 and 40 for both trains, and at X at 10, 30 for E and 30, 50 for W. Their windows of length g ≤ 20 carry at most 1. The dual bound is unchanged.
