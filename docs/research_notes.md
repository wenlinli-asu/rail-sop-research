# Research notes: next directions (no kernel changes yet)

These notes record open questions raised by Milestones 1–3. Nothing here is implemented, and the upstream kernel (`sop/core.py`) is unchanged. Every item needs its correctness argument written and checked before any experiment.

## 1. Active linking-row state: a frontier-based cumulative DP

**Observation (E2, E3).** Upstream `cumulative_dp` keeps the full vector of coupled-row loads n ∈ ℝ^m in its state until the last stage, and only then adds Σ_i row_term(n_i). So two partial plans that differ only on a row whose subunits are all placed are never merged, even though nothing later can change that row.
- In blocking, every forcing row joins one flow and one yard. This is why the Example 5 DP keeps all 23,040 plans, and why larger networks do not finish.
- The grouped two-level DP already does a limited version of the idea: rows used inside one group are charged when the group's menu is built (E3 §6.2: 46 of 71 rows on I1).

**Idea.** Fix an order of the subunits k₁, …, k_K. For each row i, let last(i) = max{t : subunit k_t has a column with a_ij ≠ 0}, the last stage that can change row i.
- The *frontier* after stage t is F_t = {i : first(i) ≤ t < last(i)}, the rows that are touched and still open.
- At stage t = last(i), add row_term(n_i, b_i, sense_i, μ_i, ρ) to the partial cost and drop coordinate i from the state.
- The state after stage t is then n restricted to F_t, and partial plans that agree on F_t merge: keep the cheaper one.

**Correctness statement to prove.** For a fixed order, the frontier DP returns exactly z_AU(μ, ρ) = min_x [c'x + Σ_i φ_i(n_i(x))], where φ_i(n) = min_{s ∈ S_i} μ_i r + (ρ_code/2) r², with r = n + s − b_i and S_i = {0} for '=' rows or ℤ_{≥0} for '≤' rows.

**Proof obligations:**
1. **Separability given the final load.** The penalty is a sum over rows, and each term depends only on that row's final load n_i. In particular the slack minimization is done row by row: s_i appears in row i only, so min over s of Σ_i is Σ_i of min over s_i. This needs checking against upstream `row_term`, which takes exactly (n_i, b_i, sense_i, μ_i, ρ). The caps of `Problem` (H rows inside columns, if any) must also be checked: they are feasibility filters, not penalty terms.
2. **Finality.** After stage last(i), n_i is final for every completion of the partial plan, because later subunits have a_ij = 0 for all their columns. So charging φ_i(n_i) at last(i) gives the same total for every completion.
3. **Principle of optimality on the reduced state.** Two partial plans with the same frontier state (n_i, i ∈ F_t) have identical sets of feasible completions and identical future costs. Rows outside F_t are either already charged or not yet touched (load 0 in both). So keeping the cheaper one is exact. This needs a short induction over the stages.
4. **Ties and back-tracking.** The selection returned must still be a minimizer, and the certificates (LB = UB, and r = 0 of every minimizer) must be computed on the full residual of the returned plan, not on the frontier state.
5. **Order dependence.** The value does not depend on the order; the state count does. The maximum frontier width, max_t |F_t|, plays the role of a "linking-row pathwidth" of the subunit–row incidence graph. Choosing an order is a graph-layout problem. Report the order used and why, as in E3.

**Expected effect (to be measured, not claimed).**
- In a flow-before-yard order, a forcing row f:k:b opens at flow k and closes at the yard that builds b.
- Ordering each yard right after the flows whose blocks it builds (the "by yard" order) closes most forcing rows soon after they open.
- The minimum-volume and capacity rows close only after all their users are placed, so they stay in the frontier longer.

**Validation plan.**
1. Write the proof (items 1–5) and have it checked before coding.
2. Implement the frontier DP as a **new function in this repository**, calling upstream `row_term` and `Problem` unchanged. The upstream `cumulative_dp` is not modified.
3. **Example 5 (public):** the frontier DP must equal upstream `cumulative_dp` at every ρ/ρ* in {0, 0.1, 0.25, 0.5, 1.0, 1.01} for ×1 and ×2. Report the states per stage and the frontier width for each of the 3 orders used in E3. Also compare on I1 and I2 of E3 (exact values known: grouped DP, MIQP).
4. **The larger internal blocking network of E2 (local only, never published):** report whether the frontier DP finishes, its states, time and memory, and compare with the CPLEX MIQP value check. Results of this step stay local unless the user decides otherwise.
5. Label every number as before: valid LB, feasible UB, optimality proof, heuristic estimate, or NOT a bound.

## 2. Next-phase tasks

| Task | Why | First step |
|---|---|---|
| **A real ADMM implementation** for the integrated model (paper §6) | E3 used upstream `core.one_at_a_time`, a block-coordinate augmented optimization heuristic, not ADMM. The paper's §6 ADMM has no runnable code | write the update rules (primal block updates, multiplier update, ρ schedule, stopping rule) from Paper.md §6; run on I1 and I2; report feasible UBs and the gap to the known z_IP; no claim of a bound |
| **Reduced-cost enumeration** | a complete minimizer census (certificate 2) without a MIQP; column-pool checks like Milestone 1's A1 | enumerate the columns whose reduced cost at μ_LP is within the gap z_IP − z_LP; check on Example 5, I1, I2 against the known censuses |
| **Zone-based optimization** | groups of subunits by region (yards with their flows and trains) are what made the I1 grouped DP finish; zones may generalize this to larger networks | define zones and their cross-zone rows; measure cross-row counts and menu sizes; combine with the frontier DP of §1 |
