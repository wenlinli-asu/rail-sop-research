# One DEGH formulation for E1, E2 and E3

This document audits the formulations that the code actually implements and writes them out. No new experiment was run for it: every number below comes from the committed logs. Where the code and the mathematics differ, the difference is listed in [§13](#13-code-vs-formulation-discrepancies) rather than fixed.

The document has three levels, kept apart:

| Level | What it is | Sections |
|---|---|---|
| **L1** | The abstract DEGH framework P = (K, C, c, D, E, G, H, b) that all three problems instantiate, with one joint-state DP and one SOP bound | §1–§5 |
| **L2** | The exact formulations implemented for M1 (E1), M2 (E2) and M3 (E3, benchmarks I1 and I2), as the code builds them | §6–§13 |
| **L3** | The full three-layer integrated railway model that our integrated rail-routing manuscript aims for (a draft, not in this repository). It is a **target**, not something implemented | §14–§15 |

There are two different claims, which must not be confused:
- **Claim A: E1, E2 and E3 belong to one DEGH framework.** This holds exactly (§1–§5). It is why the three problems can call the same upstream SOP code unchanged.
- **Claim B: E1 and E2 are exact special cases of E3.** This is a stronger claim and is argued separately in §11. For our implementations it holds for E2 only after a stated transformation, and it does not hold for E1.

The SOP manuscript is Prof. Zhou's *Branch and Second-Order Pricing for Closing the Gap*, V8.10 (`upstream/second-order-pricing/paper/SOP_V8.10_Manuscript.pdf`). Its equations are cited as (2.5), (3.4), (4.1)–(4.3) and (5.1).

---

# Part I (L1): the unified framework

## 1. Notation

**Subunits.** K is the set of subunits. Each subunit chooses exactly one column. By model:

| Symbol | Subunits | Used in |
|---|---|---|
| K_T | trains, each with a fixed chain of cells | E1 |
| K_F | car flows (origin–destination pairs of cars) | E2, E3-I1 |
| K_Y | classification yards that build outbound blocks | E2, E3-I1 |
| K_B | block trains, one candidate per block | E3-I1 |
| K_R | blocks choosing a route (main line or alternative) | E3-I2 |
| K_S | bottleneck sections, which "choose" how many trains they time | E3-I2 |

**Columns.**
- C_k is the finite column set of subunit k; x_p ∈ {0, 1} selects column p.
- c_p is the column cost.
- a_p ∈ ℤ^|R| is the column's incidence on the linking rows: a_{r,p} is its coefficient on row r.
- In code: `Problem.by_k[k]` is C_k, `Column.cost` is c_p, and `Problem.load[p]` is the sparse a_p.

**Rows.** R is the set of linking rows. Each row r has a sense σ_r ∈ {=, ≤} and a right-hand side b_r.

| Family | Type | Meaning | Used in |
|---|---|---|---|
| D | — | Σ_{p∈C_k} x_p = 1 for each k: one column per subunit. **Not a linking row**: enforced by the stage structure (§3) | all |
| R2 | E (=) | request row: trains sent by the blocks equal trains timed at the section | I2 |
| G_f | G (≤ 0) | forcing: a flow may use block b only if its yard builds b | E2, I1 |
| G_ℓ | G (≤ 0) | minimum volume of a built block | E2, I1 |
| G_sv | G (≤ 0) | a built block has a running block train | I1 |
| G_tf | G (≤ 0) | a transferring flow uses the train departure its column was timed on | I1 |
| H_cell | H (≤ capacity) | occupancy of a cell or section in one time step | E1 (cell-minute), I1 (section-hour) |
| H_handle | H (≤ capacity) | cars reclassified at a yard | E2, I1 |
| H_seg | H (≤ capacity) | cars over a line segment | E2, I1 |

- **Integer slack.** On a ≤ row the slack s_r ≥ 0 is integer; on an = row s_r = 0.
- **Residual.** r_r = Σ_p a_{r,p} x_p + s_r − b_r.
- **Code naming.** The upstream class calls every priced row an "E row" (`Problem.rows`, with sense `=` or `<=`) or an "H capacity" (`Problem.caps`). The E/G/H labels above are by meaning, as in the manuscript's Table 2. The bound treats a capacity row exactly like a G row (§13, item K4).

**Objective units.** The objectives of different experiments are never added together.

| Model | c_p | Unit |
|---|---|---|
| E1 | completion − release of the train | minutes (total travel time) |
| E2 | Example 5 costs of upstream `blocking4` | $ per 70-day cycle |
| E3-I1 | E2's costs + block-train cost + car waiting cost | $ per 70-day cycle |
| E3-I2 | delay of the trains | train-hours |

**The weights inside E3-I1, as coded** (`adapters/integrated.py`):
- **Block train:** H · C_trmile · miles(b), with H = 70 days and C_trmile = 5 $/train-mile.
- **Car wait:** C_carhr · cars_k · wait, with C_carhr = 3 $/car-hour. It is added only to a flow column that transfers between blocks.
- **Blocking costs:** carried over from `blocking4` with weight 1.
- **No other terms:** there is no train-start cost (C_start = 0), no work-event cost and no running-time cost. Running times are fixed, so a train's travel time is a constant.

## 2. The unified objective and the manuscript's equations

The master problem of every model in this repository is

> min Σ_{k∈K} Σ_{p∈C_k} c_p x_p  s.t.  Σ_{p∈C_k} x_p = 1 ∀k (D),  Σ_p a_{r,p} x_p = b_r (r ∈ E),  Σ_p a_{r,p} x_p ≤ b_r (r ∈ G ∪ H),  x ∈ {0,1}.

This is the manuscript's (4.1) with f(h) ≡ 0: no shared-use cost is kept outside the linear objective, and every H row in our models carries a capacity. How each manuscript equation is used:

| Eq. | Its role, in one line | Our use |
|---|---|---|
| (2.5) | defines the augmented bound z_AU(ρ, μ) = min c'x + μ'r + ρ‖r‖², with r = Ax + s − b | the bound computed in every SOP run (§4) |
| (3.4) | the forward Bellman equation on the cumulative service state, which makes (2.5) exact when the penalty sees x only through Ax | upstream `cumulative_dp` (§3) |
| (4.1) | the DEGH master: D selects one column per subunit, E/G/H are the linking rows | the master above; each model writes its rows into these blocks (§6–§8) |
| (4.2) | (2.5) written by row type, with integer slacks on G and capacity-H rows | `row_term`, per row (§3) |
| (4.3) | the pair-cost matrix K = one Gram matrix per row type; the D part is constant on X | explains why rows that join two subunits couple them, and why D needs no penalty (§3, §9) |
| (5.1) | the blocking rows of Examples 4 and 5: D_K, D_Y, G_f (disaggregated), G_ℓ, H | E2 exactly (§7); I1's blocking layer (§8.1) |

## 3. The unified cumulative joint state

This is one section for all three models. The per-model instances are in §10.

**Column contribution.** a_p = (e_p; g_p; h_p) is column p restricted to the linking rows E, G and H. The D rows are not in a_p:
- the DP has one stage per subunit, and each stage picks exactly one p ∈ C_k;
- so every path through the stages satisfies Dx = 1 by construction (manuscript Proposition 3(b), and Table 2: "the stages").

**State and transition.** The stages are the subunits in a chosen order k_1, …, k_N. The state after stage j is the partial row load

> n_0 = 0,  n_j = n_{j−1} + a_p  for the column p ∈ C_{k_j} chosen at stage j.

**Recursion, as coded.**

> V_0(0) = 0,  V_j(n) = min_{p ∈ C_{k_j}} { V_{j−1}(n − a_p) + c_p }.

**Terminal charge.** Each row is charged once, after the last stage:

> z_AU(μ, ρ) = min_n [ V_N(n) + Σ_r ψ_r(n_r) ],  ψ_r(n_r) = min_{s_r ∈ S_r} μ_r (n_r + s_r − b_r) + (ρ_code/2)(n_r + s_r − b_r)²,

with S_r = {0} on = rows and S_r = ℤ_{≥0} on ≤ rows. ψ_r is upstream `row_term(n_r, b_r, σ_r, μ_r, ρ_code)`.

**Equivalence with the manuscript's (3.4).** The manuscript adds the price μ'a_p on every arc and charges −μ'b + ω(n) at the sink, with ω_i(n_i) = min_s μ_i s_i + ρ(n_i + s_i − b_i)². Since Σ_j μ'a_{p_j} = μ'n, the two give the same value for every path:

> Σ_j μ'a_{p_j} − μ'b + ω(n) = Σ_r ψ_r(n_r)  (with ρ = ρ_code/2).

Upstream `cumulative_dp` charges the linear term only at the end, inside `row_term`. `e2_lib.merged_dp` charges it per stage, as the manuscript does.

**Optimality certificates.** These are read at the terminal states:
1. **LB = UB.** z_AU(μ, ρ) equals the cost of a known feasible plan, which proves that plan optimal. At ρ = ρ* this can hold while some minimizers are infeasible (ties).
2. **Zero-residual minimizers.** Every minimizer of z_AU has r = 0, so any one returned is feasible and optimal (manuscript Proposition 2). Checking this needs every minimizer, not only the one the DP returns: by enumeration (E1 audit A2, E2 `run_e2_minimizers.py`, I2), or by a CPLEX no-good census (I1; skipped when CPLEX is absent).

**Where the code differs from this textbook recursion:**
- **μ placement:** at the end, not per arc. The value is the same; see above.
- **Penalty scale:** the code writes (ρ_code/2) r², the manuscript ρ r², so ρ_code = 2ρ_paper (`experiments/sop_lib.to_code`).
- **Slack on ≤ rows:** `row_term` tries s ∈ {⌊s*⌋, ⌈s*⌉, 0} with s* = max(0, −μ/ρ − e), e = n − b. That is the exact integer minimizer of a convex quadratic in one variable.
  - At ρ = 0 it uses s = 0 and requires μ ≥ 0.
  - On = rows, s = 0.
  - A ≤ row can end with r < 0: the best slack stops at r ≈ −μ/ρ_code, because a larger slack costs μ s.
- **State identity:** two partial plans merge only if their load vectors are identical (exact float tuples). There is no dominance between different states.
- **Ties:**
  - Within a state, the first path found with the least cost is kept.
  - At the end, equal values are broken by the smaller Σ r².
  - So the DP returns *one* minimizer. The zero-residual certificate needs the census above.
- **State count:** the count includes the empty start state.
- **No pair costs:** `cumulative_dp` asserts Q0 = ∅ (no pair costs f(h)). None of our models has any.

**Why settled rows block merging.**
- A row is *settled* once the last subunit whose columns touch it has been placed.
- `cumulative_dp` keeps settled rows in the state. Two partial plans that differ only on settled rows therefore stay distinct, although their futures differ only by the constant ψ_r(n_r).
- Charging ψ_r at the settling stage and dropping n_r would let them merge. Two forms of this exist:
  - **inside a group, implemented:** `e2_lib.grouped_dp` does it for rows that lie inside one group;
  - **in general, proposed but not implemented:** the frontier-based DP of [`research_notes.md`](research_notes.md).

**Variants that are implemented** (`experiments/E2_blocking/e2_lib.py`):

| Function | Recursion | Value |
|---|---|---|
| `grouped_dp(P, μ, ρ, GROUPS)` (from upstream `experiments/grouped_dp_ex5.py`) | **Inner:** for each group, the cumulative DP over its own subunits, on the rows it touches. Rows touched by no other group are charged ψ_r at the end of the group, giving a menu: cross-row load → least cost. **Outer:** a cumulative DP over the groups on the cross-group rows only, then ψ_r on those rows | **exact** z_AU, since ψ is separable by row |
| `merged_dp(P, μ, ρ, key)` (from upstream `experiments/agg_ex5.py`) | **Per stage:** price c_p + μ'a_p; states with the same key(n) share one cell, which keeps the least cost and the box [lo, hi] of loads. **End:** each row is charged its least (ψ_r − μ_r(n_r − b_r)) over the box, minus μ'b | **valid LB** q̂ ≤ z_AU. A certificate holds if the back-tracked plan has r = 0 and cost q̂ |
| `partial_problem` / `partial_point` (S ⊆ R) | **Rows in S:** kept with the quadratic penalty. **Other rows:** priced linearly (c_p + μ_r a_{r,p}, constant −μ_r b_r). Then upstream `cumulative_dp` | **valid LB** q_S ≤ z_AU, since each dropped (ρ/2)r² ≥ 0 and μ s ≥ 0 |

## 4. Unified Lagrangian and SOP bounds

- **Lagrangian (`core.lagrangian`):** L(μ) = Σ_k min_{p∈C_k} (c_p + μ'a_p) − μ'b, with μ ≥ 0 on ≤ rows. It separates by subunit.
- **LP (`core.dw_lp`):** z_LP is the master LP over the column pool; its duals are the μ we use.
- **Augmented bound:** z_AU(μ, ρ) = min_{x∈X, s} c'x + μ'r + ρ_paper‖r‖², where X is the set of 0-1 choices with Dx = 1.
  - It is computed in code with ρ_code = 2ρ_paper.
  - Proposition 1 of the manuscript gives L(μ) ≤ z_AU ≤ z_IP for every ρ ≥ 0.
- **Threshold:** ρ*_paper = (z_IP − L(μ))/δ², with δ = 1 (§13, item K6). The grids are ρ/ρ* ∈ {0, 0.1, 0.25, 0.5, 1.0, 1.01}.
- **ρ_min:** the least ρ with z_AU = z_IP, found by bisection.
- **Certificates:** LB = UB, and zero-residual minimizers (§3). They are reported separately:

| | z_LP → z_IP | ρ_min / ρ* | LB = UB from | all minimizers r = 0 from |
|---|---|---|---|---|
| E1 case04g | 30 → 31 | 1.0 | 1.0ρ* | 1.01ρ* |
| E2 Example 5 ×1 | 513,508.24 → 556,000 | 0.616 | 0.616ρ* | 1.0ρ* |
| E2 Example 5 ×2 | 986,842.11 → 1,194,000 | 0.166 | 0.166ρ* | 1.0ρ* |
| E3 I1 | 681,471.43 → 709,400 | 1.0 (0.99998) | 1.0ρ* | 1.01ρ* (CPLEX census) |
| E3 I2 | 53.75 → 54 | 1.0 (0.99978) | 1.0ρ* | 1.01ρ* (enumeration) |

## 5. One formulation, many methods

Every method below receives the same `Problem` object: the same columns, costs, rows and RHS.

| Method | Code | What it computes on P | Label |
|---|---|---|---|
| LP | `core.dw_lp`; HiGHS LP (`experiments/milp.py`) | z_LP and μ | valid LB |
| MILP | HiGHS path MILP (`milp.solve_highs`); CPLEX (optional, `milp.solve_cplex`); upstream `core.exact` (B&B); E1 also a pool-free compact big-M MILP (`milp.solve_compact`) | z_IP and a plan | optimal value with proof (solver status); the plan is a feasible UB |
| Classical LR | `core.lagrangian` at the LP duals; subgradient (runner functions) | L(μ) | valid LB, ≤ z_LP here |
| SOP, full DP | upstream `core.cumulative_dp` | exact z_AU | valid LB; LB = UB is a proof |
| SOP, B&B | upstream `core.joint_min` (B&B when more than 12 rows) | exact z_AU if it finishes | valid LB if finished; **NOT a bound** if timed out |
| SOP, grouped DP | `e2_lib.grouped_dp` | exact z_AU | valid LB |
| SOP, merged DP | `e2_lib.merged_dp` | q̂ ≤ z_AU | valid LB (weaker) |
| SOP, partial quadratic | `e2_lib.partial_point` | q_S ≤ z_AU | valid LB (weaker) |
| MIQP check | `e2_lib.miqp_cplex` (optional) | z_AU by CPLEX, with integer slack variables | independent value check, not the SOP kernel; its best bound is a valid LB |
| Block-coordinate heuristic | upstream `core.one_at_a_time` (its docstring says "ADMM-style") | re-optimizes one subunit at a time at fixed (μ, ρ) | heuristic estimate ≥ z_AU; its plan is a feasible UB only if r = 0. **Not ADMM**: there is no multiplier update and no cross-layer coordination |
| Sequential (E3) | `run_e3.sequential_i1`, `sequential_i2` | one layer first, then the other with the first fixed | feasible UB |

---

# Part II (L2): the implemented formulations

## 6. E1: cell timetabling (Milestone 1)

Code: `adapters/timetabling.py` (`schedules`, `column`, `build_problem`). Instances:
- case04: `benchmarks/timetabling/case04_two_trains_three_resources.json`;
- case04g: `run_e1.py`;
- case04o and case04og: `run_e1_opposing.py`.

**D (K_T):** Σ_{p∈C_k} x_p = 1 for each train k.
- A column is one chain schedule s = (s_1, …, s_m): task i occupies cell r_i for d_i minutes.
- Constraints on s:
  - s_1 ≥ release;
  - s_{i+1} ≥ s_i + d_i, so the train may wait between cells, and while waiting it holds no cell;
  - own delay ≤ the pool cap.

**E, G:** none.

**H_cell.** One row for every cell-minute (r, t) that some column occupies:

> Σ_{k} Σ_{p ∈ C_k : (r,t) ∈ occ(p)} x_p ≤ 1,  occ(p) = { (r_i, t) : t ∈ [s_i, s_i + d_i + H) }.

The headway H (3 min) is built into the occupied interval:
- two occupations of one cell conflict unless e_1 + H ≤ s_2 or e_2 + H ≤ s_1;
- on the integer grid, this is exactly "the protected intervals [s, e + H) are disjoint".

**Opposing direction (case04o, case04og), as implemented:**
- train B runs the chain in reverse (cells 3, 2, 1);
- the same row and the same H apply to any pair of occupations of a cell, in either direction;
- so two trains meet or pass only off the cells, at the stations between them;
- a waiting train holds no cell, so station capacity is unlimited.

**Cost:** c_p = (completion − release) · Δt, in minutes.

**Pools:**
- X_ref: own delay ≤ 30; 10,912 columns on case04g.
- X_UB: own delay ≤ UB − Σ free run.
  - case04g: 330 columns and 49 cell-minute rows.
  - case04: 330 columns and 48 rows.
- SOP is run on X_UB. Audit A1 checks the full pool (§13, item T2).

**case04g:** trains A (cells 1, 2, 3 for 3, 5, 5 min) and B (5, 2, 3 min), both released at 0, H = 3. z_LP = 30, z_IP = 31.

## 7. E2: rail blocking, Example 5 (Milestone 2)

Code: upstream `sop/apps/blocking4.build(mult)`, unchanged, for mult = 1 (×1) and 2 (×2). Runner: `experiments/E2_blocking/run_e2.py`. The model is the manuscript's (5.1):

- **The line:** yards a, b, c, d at miles 0, 80, 230, 350.
- **Blocks:** every pair (u, v) with u before v.
- **Demand:** cars d_k per 70 days for 6 car flows.
- **Volume rows:** in units of 50 cars, so every coefficient and RHS is an integer.

| Block | Rows as coded |
|---|---|
| D_K | Σ_p x_p^k = 1 per flow k. A column is a block chain from o(k) to d(k), every subset of intermediate yards, served whole, or **unserved** |
| D_Y | Σ_S y_S^i = 1 per yard i ∈ {a, b, c}. A column is a set S of outbound blocks with \|S\| ≤ B(i), with B = (3, 2, 1). **The track limit is inside the yard columns** |
| G_f | f:k:b: Σ_{p∋b} x_p^k − Σ_{S∋b} y_S^{i(b)} ≤ 0, for each (flow k, block b) that k can use: 15 rows, **disaggregated** (one per flow and block) |
| G_ℓ | min:b: (m_b/50) Σ_{S∋b} y_S − Σ_k Σ_{p∋b} (d_k/50) x_p^k ≤ 0, with m_b = 350 cars under 100 mi, else 700: 6 rows |
| H_handle | handle:b: Σ_k Σ_{p reclassifies at b} (d_k/50) x_p^k ≤ 1,000/50. **Only at yard b** |
| H_seg | link:bc: Σ_{k: o(k) ≤ b, d(k) ≥ c} Σ_{p served} (d_k/50) x_p^k ≤ 1,500/50. **Only on segment b–c** |

**Costs** ($ per 70 days):
- flow column: d_k · (1 · chain miles + 200 · (number of blocks − 1));
- unserved: 5 · d_k · (shortest miles);
- yard column: 2,500 · |S|.

**Size:** 31 columns, 23 linking rows, 9 subunits, 23,040 joint plans.

**Through-block rule.**
- A block passes the yards between its ends without reclassification.
- A flow pays the $200 handling, and loads `handle:b`, only where its chain changes blocks: at the start of every block after the first.
- So block a→c passes b without using b's handling capacity.
- `link:bc` counts every served car whose trip covers b–c, whichever blocks carry it: its load does not depend on the chain chosen, only on served or unserved.

**Formulation variants (B6)** (`run_e2_relax.py`, `run_e2_samerho.py`), each a change to the rows above. Values are for ×1 (`logs/e2_relax.md`):

| Variant | Change | What it changes | z_LP | z_IP |
|---|---|---|---|---|
| base | as above | — | 513,508.24 | 556,000 |
| aggregated forcing | f:*:b: Σ_k Σ_{p∋b} x_p^k − \|users(b)\| Σ_{S∋b} y_S ≤ 0 (BJV (2′)) | **strength**: same integer set, weaker LP | 455,702.38 | 556,000 |
| track limit as rows | yard columns = every subset; tracks:i: Σ_{S} \|S\| y_S ≤ B(i) | **structure**: same integer set, constraint moved from columns to rows | 513,508.24 | 556,000 |
| handling relaxed | `handle:b` deleted | **problem** (a relaxation) | 513,508.24 | 556,000 |
| tracks relaxed | B(i) := 99 | **problem** | 513,508.24 | 556,000 |
| handling and tracks relaxed | both | **problem** | 513,508.24 | 556,000 |
| segment relaxed | `link:bc` deleted | **problem** | 513,508.24 | 556,000 |

At ×1 the "problem" variants leave every value unchanged: those rows do not bind there. The track limit never binds in Example 5 (§13, item B3).

## 8. E3: integrated blocking, train service and timetabling (Milestone 3)

Code: `adapters/integrated.py` (`build_i1`, `build_i2`, `occupancy`, `wait`, `W`). Runner: `experiments/E3_integrated/run_e3.py`.

### 8.1 I1: the Example 5 line with block trains on single-track sections

The blocking layer is `blocking4.build(1.0)` from §7, with its columns, rows and costs unchanged. The added pieces:
- **Sections:** a–b, b–c, c–d, with running times of 3, 5 and 4 h.
- **Time:** 1-h steps on a cyclic 24-h day.
- **Slots:** two departure slots per day, Σ = (0 h, 12 h).

| Block | Rows as coded |
|---|---|
| D_K | as E2. A chain that transfers between blocks is **expanded into one column per combination of departure slots** of its blocks (σ_1, …, σ_m) ∈ Σ^m. Cost: E2 cost + C_carhr · d_k · Σ_{transfers} wait, with wait = ((σ_{i+1} − arr_i − T_cls) mod 24) + T_cls, T_cls = 6 h, and arr_i the arrival time of block i's train. Single-block chains and "unserved" are not expanded |
| D_Y | as E2, plus a load of +1 on sv:b for each b ∈ S |
| D_B | one subunit per block b. Columns: **not run** (cost 0), or **run daily at σ ∈ Σ**, straight through from u to v with no stop (cost H · C_trmile · miles(b)) |
| G_f, G_ℓ, H_handle, H_seg | as E2 |
| G_sv | sv:b: Σ_{S∋b} y_S − Σ_σ z_{b,σ} ≤ 0: 6 rows |
| G_tf | tf:k:b@σ: Σ_{p ∈ C_k: b at σ in p} x_p − z_{b,σ} ≤ 0: 18 rows |
| H_cell | cell:g@t: Σ_b Σ_σ [train b at σ is on section g in hour t] z_{b,σ} ≤ 1: 24 rows. Written only where two blocks' trains can meet |
| E | none |

**Size:** 15 subunits, 68 columns and 71 rows (f 15, min 6, handle 1, link 1, cell 24, sv 6, tf 18).

**Not written:**
- The train-capacity row (the target's row 15): at most 1,100 cars per 70 days ride any block (15.7 cars/day), far below Q_car = 90 per train, so it cannot bind.
- Work events.
- Train starts.
- Opposing trains: every block runs a→d.

### 8.2 I2: two blocks at one bottleneck

The paper's §7.2 example in column form.

| Block | Rows as coded |
|---|---|
| D_R | blocks A (16 trains) and B (12 trains). Columns: **main** (cost 0, loads its trains on R2) or **alt** (cost Δ · trains, Δ = 3 h) |
| D_S | section s, one column per N = 0, …, 28, with cost W(N) = (N/2) · max(0, N/Cap − T), Cap = 2 trains/h, T = 5 h |
| E | R2:s: 16 y_A + 12 y_B − N = 0 |

Size: 3 subunits, 33 columns, 1 row. The 4 feasible plans cost 84, 60, 54 and 126 train-hours, as in the paper's Table 9.

## 9. The cross-layer linking rows

Sign convention:
- every row is written as Σ_p a_{r,p} x_p (=, ≤) b_r;
- the requesting side loads +, the supplying side loads −;
- a positive residual is a violation.

| Row | Formula | Sense, RHS | Type | + side | − side | Count | Target row |
|---|---|---|---|---|---|---|---|
| **sv:b** (block served) | Σ_{S∋b} y_S − Σ_σ z_{b,σ} | ≤ 0 | G | yard i(b), if it builds b | block train b, if it runs | 6 (I1) | (11)/(16), simplified |
| **tf:k:b@σ** (connection timing) | Σ_{p: b at σ} x_p^k − z_{b,σ} | ≤ 0 | G | flow k, if its column times b at σ | train b, if it runs at σ | 18 (I1) | R1b with (28)/(29) |
| **cell:g@t** | Σ trains on section g in hour t | ≤ 1 | H | each train column | — | 24 (I1) | (26b), Q^sec = 1, T^clr = 0 |
| **R2:s** (request row) | 16 y_A + 12 y_B − N | = 0 | E | block A, B on main | section s (N trains timed) | 1 (I2) | R2, aggregated to one count |
| train capacity | — | — | (H) | — | — | **not written** (cannot bind) | (15) |
| f:k:b (blocking ↔ blocking) | Σ_{p∋b} x_p^k − Σ_{S∋b} y_S | ≤ 0 | G | flow k | yard i(b) | 15 | (3) |

**Pair costs (manuscript (4.3)).**
- Each row joins exactly two kinds of subunit, so its Gram block ρ⟨a_p, a_p'⟩ is nonzero only between those kinds:
  - **sv:** yard ↔ train;
  - **tf:** flow ↔ train;
  - **R2:** block ↔ section, and block A ↔ block B (both load +);
  - **cell:** train ↔ train.
- **The cross term in I2.** On R2 the penalty (ρ_code/2)(16 y_A + 12 y_B − N)² contains ρ_code · 16 · 12 · y_A y_B. This is the same shape as the cross term of the draft's QUBO (§5.4 there), but our runs do not test that connection.

## 10. The joint state of each model

The definitions are those of §3; what differs is what n contains. Counts are from the logs and include the empty start; they do not depend on (μ, ρ).

| Model | n contains | Stage order | States per stage | Total | Code |
|---|---|---|---|---|---|
| E1 case04g (X_UB) | 49 cell-minute loads | train A, train B | 165 after A (one per schedule); 27,213 after B (derived: 27,379 − 1 − 165) | 27,379 | `cumulative_dp` |
| E2 Example 5 ×1 and ×2 | 15 forcing, 6 min-volume, handle:b, link:bc | flows ab, ac, ad, bc, bd, cd, then yards a, b, c | 2, 6, 30, 60, 180, 360, 2,880, 11,520, 23,040 | 38,079 | `cumulative_dp` |
| E3 I2 | R2 only | block A, block B, section | 2 ({0, 16}), 4 ({0, 12, 16, 28}), 57 (−28 … 28) | 64 | `cumulative_dp` |
| E3 I1, full DP | all 71 rows | 3 orders tried | last counted stage: 995,328 / 559,872 / 373,248. The next stage's upper estimate (states × columns) passed the 2,000,000 cap, so it was not run; the full call was killed after 300 s | did not finish | `cumulative_dp` (guarded) |
| E3 I1, grouped DP | inner: each group's rows; outer: 25 cross-group rows | groups {yard a, kab, kac, kad, trains ab, ac, ad}, {yard b, kbc, kbd, trains bc, bd}, {yard c, kcd, train cd} | menus 360 / 288 / 12; outer 360, 101,952, 1,192,608 | 69,894 inner + 1,294,920 outer | `e2_lib.grouped_dp` |

- **E2: no state merges.** The last stage has exactly 23,040 states, the number of joint plans. Every forcing row joins one flow and one yard and stays in the state after both are placed.
- **I1:** 46 of the 71 rows are settled inside their group.

**Merged-state variants** (`e2_lib.merge_keys`, E2 and I1): exact; width 2; width 4; keep the volume/capacity rows and merge the forcing rows; sum by row kind; merge all. Each gives a valid LB.

**The frontier-based DP** (settle a row once its last subunit is placed, for every row): see [`research_notes.md`](research_notes.md). It is not implemented.

## 11. Same framework vs. exact special cases (Claim B)

**Claim A holds exactly.** Each model is an instance of P = (K, C, c, D, E, G, H, b) with f ≡ 0: §6–§8 give its K, C, c and rows. Every bound is computed by the same upstream functions on the `Problem` object.

**Claim B, direction by direction:**

| Direction | Holds? | Argument |
|---|---|---|
| E2 (×1) from I1 by **deleting** the train layer | **Exactly, as a deletion** | Delete D_B and all sv, tf and cell rows, and collapse each slot-expanded flow column back to its chain with the wait term removed. The result is `blocking4.build(1.0)` itself; the code path `build_i1(trains=False)` returns that object. Deletion only removes rows and nonnegative costs, so E2 is a **relaxation** of I1: z_LP 513,508.24 ≤ 681,471.43, and z_IP 556,000 ≤ 709,400 |
| E2 from I1 by **fixing** the train layer | **No** | Fixing which block trains run, and at which slots, leaves the wait costs in the flow columns and the tf rows that tie flows to those slots. That is not E2. Fixing the blocking layer instead gives the "blocking first" sequential subproblem (709,400 here), also not E2 |
| E2 as an exact special case of I1 **after a transformation** | **Yes, under a stated transformation** | Set C_trmile = 0 and C_carhr = 0, and delete the cell rows. Then every E2 plan extends to I1 at zero extra cost: run every built block's train at slot 0, and give each transferring flow the column timed at slot 0, which satisfies sv and tf. Every I1 plan projects to an E2 plan of no greater cost, so the optimal values agree. These are not the implemented weights |
| E2 ×2 from I1 | **No** | I1 is built on ×1 demand only |
| E1 from I1 | **No, for our implementations** | The timetable layers differ in every element. **E1:** minute cells, headway H = 3 as a protected interval, release times, waiting allowed between cells, opposing trains, trains that must run, travel time in minutes. **I1:** hour cells on a cyclic day, no headway or clearance, fixed running times with no stops, one direction, optional trains, $ with no running-time cost. Fixing layers 1–2 in I1 leaves a cyclic slot choice for block trains, with car-wait costs, which is not E1. E1 would be a special case only of a layer-3 model with E1's cell rule and a travel-time term converted to $, which we have not implemented |
| I2 and E1 or E2 | **No** | I2 is the paper's §7.2 example: route choice of two blocks with the fluid wait W(N) of one section. It is neither a restriction nor an extension of E1 or E2 |

## 12. Traceability: formula → code → benchmark

| Formula | Code | Benchmark / input |
|---|---|---|
| Column, subunit, D rows (one column per subunit) | upstream `sop/core.py`: `Column`, `Problem` (`by_k`) | all |
| a_{r,p}, b_r, σ_r | `Problem.load`, `Problem.rhs`, `Problem.sense` (`rows` and `caps`) | all |
| ψ_r (best integer slack, (4.2)) | `core.row_term` | all |
| augmented objective of one plan | `core.al_value` | minimizer census (E2, I2) |
| L(μ); z_LP and μ | `core.lagrangian`; `core.dw_lp` | all |
| (3.4) cumulative DP | `core.cumulative_dp` | E1, E2, I2 |
| z_AU by B&B | `core.joint_min` | E1, E2, I1 (timed out), I2 |
| z_IP by B&B | `core.exact` | all |
| block-coordinate heuristic | `core.one_at_a_time` | E3 |
| §6 tree layers (E rows with = 1) | `core.row_layers`, `core.tree` | E2 (no layers: §13, item K7) |
| ρ_code = 2ρ_paper; certificate check | `experiments/sop_lib.py`: `to_code`, `certified`, `sop_point` | all |
| MILP / LP checks | `experiments/milp.py`: `solve_highs`, `solve_cplex`, `solve_compact` | all; `solve_compact` E1 only |
| E1 columns and cell-minute rows | `adapters/timetabling.py`: `schedules`, `column`, `build_problem`; `adapters/instance.py` | `benchmarks/timetabling/case04_two_trains_three_resources.json`; case04g in `run_e1.py`; case04o, case04og in `run_e1_opposing.py` |
| E2 rows (5.1) | upstream `sop/apps/blocking4.py`: `build`, `sequences`, `min_cars` | Example 5 ×1, ×2 (in that file) |
| B6 variants | `run_e2_relax.ex5_variants`, `e2_lib.with_rows` | Example 5 ×1 |
| grouped / merged / partial-quadratic DP; stage counts; state trace; MIQP check | `e2_lib.grouped_dp`, `merged_dp`, `merge_keys`, `partial_problem`, `partial_point`, `stage_counts`, `trace`, `miqp_cplex` | E2, I1 |
| I1 rows sv, tf, cell; slot expansion; wait | `adapters/integrated.build_i1`, `occupancy`, `wait` | I1 (in that file) |
| I2 row R2; W(N) | `adapters/integrated.build_i2`, `W` | I2 (in that file) |
| E3 joint-state transitions | `experiments/E3_integrated/run_e3_states.py` | `logs/e3_states.json` |

## 13. Code vs formulation discrepancies

Each item is a difference between the code, the manuscript or the target, and what this document or the reports say. None was fixed in code; the upstream kernel is unchanged.

**SOP kernel (upstream) vs the manuscript**
- **K1.** `cumulative_dp` adds μ'a_p at the end (inside `row_term`), not per arc as in (3.4). The values are equal (§3).
- **K2.** The penalty scale is ρ/2 in code and ρ in the manuscript: ρ_code = 2ρ_paper. Every table gives ρ_paper, or the fraction of ρ*.
- **K3.** (4.1) keeps a shared-use cost f(h) outside the Lagrangian. The code supports pair costs Q0 only in `joint_min` (`cumulative_dp` asserts Q0 = ∅). No model here has f(h).
  - In I2 the section's wait W(N) is instead a **column cost** of the section subunit, linked by the E row R2. So W enters L(μ) as part of c, unlike the manuscript's f(h).
- **K4.** In the code, all ≤ rows (G and H by meaning) are handled identically: price, quadratic penalty, best integer slack. E1 stores its cell rows as `caps`; E2/E3 store handling, segment and cell rows in `rows` with sense ≤. The bound is the same either way.
- **K5.** The DP returns one minimizer: ties are broken by the first path found, then by the smaller Σr². The "all minimizers r = 0" certificate therefore needs a separate census; for I1 it needs CPLEX and is skipped without it.
- **K6.** δ = 1 is used in ρ* = (z_IP − L)/δ².
  - Every coefficient and RHS here is an integer (E2 volumes in units of 50 cars), so the true unit step is ≥ 1, and the ρ* used is ≥ the manuscript's threshold. The certificates still hold.
  - ρ* uses z_IP from the MILP: it is a measurement device, not something available to an algorithm in advance.
- **K7.** `core.row_layers` / `core.tree` (the manuscript's §6 tree) needs E rows with "= 1" and 0/1 coefficients. None of our models has one (E1 has none; E2/I1 rows are ≤; R2 has RHS 0), so the layers are empty.
- **K8.** `core.one_at_a_time` is called "ADMM-style" in its upstream docstring. We report it as a block-coordinate augmented optimization heuristic: it never updates μ.
- **K9.** `joint_min` sends models with more than 12 rows to B&B. On I1 it timed out at every ρ, and its values are reported as NOT a bound.

**E1**
- **T1.** One headway value is used for same- and opposite-direction pairs. The target separates h^fol and h^opp (its §4.3).
- **T2.** A waiting train holds no cell, so station capacity is unlimited; there is no siding row (26c).
- **T3.** Rows are written only for cell-minutes some column touches. Rows touched by one train cannot bind.
- **T4.** SOP runs on the restricted pool X_UB. Since μ r can be negative on ≤ rows, a bound on X_UB is not automatically a bound on the full pool. Audit A1 checked the full pool by exact enumeration and a tail-screening bound (`docs/milestone1_report.md` §6.1).
- **T5.** The objective is total travel time. It differs from total delay by the constant Σ free run, so percentages depend on that choice.

**E2**
- **B1.** The manuscript writes the handling row H ∀i. Example 5 has it only at yard b, and the segment row only on b–c. The target's rows (7)/(8) say these enter "only where a limit is given", which matches.
- **B2.** The unserved column (at $5/car-mile) is part of D_K; it keeps every demand level feasible. It is not one of BJV's rows.
- **B3.** The track limit B(i) = (3, 2, 1) equals the number of outbound blocks of each yard, so it never binds in Example 5. The B6 variants that move or relax it cannot change any value there.
- **B4.** `link:bc` loads do not depend on the chain chosen, only on served or unserved: the row is effectively a limit on the served volume.

**E3**
- **I1-a.** `sv:b` replaces the target's rows (11)–(16) by "a built block has its own train". There is one dedicated train per block, straight through, with no block-to-train assignment or capacity.
- **I1-b.** The target's R1b with (28)/(29) becomes tf rows plus a wait cost inside the flow column. The connection time T_cls = 6 h is inside `wait`.
- **I1-c.** Cell rows have Q^sec = 1 at 1-h resolution with T^clr = 0, and only where two blocks' trains can share a section-hour. There is no headway row (26).
- **I1-d.** Single-block flows have no tf row: their cars are not tied to a slot (their block's train must still run, by sv).
- **I1-e.** The I1 line uses `blocking4`'s miles (80/150/120). The paper's §7.1 instance has three 100-mi sections, a 48-h period and 72 candidate trains. I1 is a different instance, and its values cannot be compared with the paper's Table 7.
- **I1-f.** The train layer and the timetable layer share one subunit (a train column fixes both whether it runs and when). The target's R2 between layers 2 and 3 therefore holds inside each column, not as a row.
- **I2-a.** R2 counts trains (16 y_A + 12 y_B − N = 0). It is the aggregated form of the target's R2 (Σ_t w_nut = z^run_n), named after the paper's §7.2.
- **I2-b.** The section subunit has columns N = 0, …, 28, but only N ∈ {0, 12, 16, 28} matches some block plan. The others are always infeasible and only shape the LP and the penalty.

**Documentation (corrected in this release, before any push)**
- **D1.** The README and `milestone3_report.md` said the full I1 DP had "> 2 million states". In fact the state counter stopped *before* a stage whose upper estimate (states × columns) exceeded the 2,000,000 cap: 2,985,984, 10,077,696 and 2,239,488 for the three orders. Those stages were not run. The wording now says this. The separate full `cumulative_dp` call did run, and was killed after 300 s.

---

# Part III (L3): the target integrated model and the gap

## 14. The target model, row by row

The target is the three-layer model of our integrated rail-routing manuscript (draft), with its rows (1)–(29), R1a, R1b, R2, R3, and its §4–§6.

| Target element | Status in M1–M3 | How |
|---|---|---|
| (1) blocking cost: C^blk, C^mile, C^hdl, C^int | **simplified** | `blocking4` costs: $2,500/block, $1/car-mile, $200/car per transfer, $5/car-mile if unserved; no interchange cost C^int |
| (2) one chain per OD | **implemented** | D_K (plus the unserved column) |
| (3) x_p ≤ y_b | **implemented** | G_f, disaggregated per (flow, block); blocks are chosen through yard-set columns |
| (4)–(5) block volume, minimum cars | **implemented** | G_ℓ, with f_b substituted |
| (6) classification tracks | **implemented** | inside the yard columns (never binds in Example 5) |
| (7) cars reclassified | **implemented where a limit is given** | yard b only |
| (8) link capacity | **implemented where a limit is given** | segment b–c only |
| (9) one route per block; car classes c | **not implemented** | one route on a line; one car class |
| (10) requests f̄_b, f̄_bb'y | **not implemented** | no volume is passed to the train layer |
| (11), (16) cars of a block ride trains | **simplified** | sv:b: a built block has its own train |
| (12)–(15) volumes, train capacity Q^car, Q^trn | **not implemented** | (15) is argued not to bind in I1 |
| (17)–(18) work events; C^work, C^start | **not implemented** | trains pass yards without work; C_start = 0 |
| (19), (21) connections by reclassification / swap | **simplified / not implemented** | reclassification connections are inside the flow column (tf rows and wait cost); no swaps |
| (20) no reclassification onto the same train | **not implemented** | not needed with one block per train |
| (22) train balance both directions; (22a) cut | **not implemented** | one direction only |
| 4-h departure slots | **simplified** | 2 slots per day (0 h, 12 h) |
| (23) R2: departures = trains run | **simplified** | I1: inside the train column; I2: the aggregated count row R2 |
| (24) departure and arrival times | **simplified** | fixed running times; departure = slot |
| (25) dwell; stops en route | **not implemented** | straight through |
| (26) same-direction headway at the entry | **simplified** | I1: one train per section-hour; E1: H as a protected interval |
| (26b) section occupancy with clearance | **implemented, simplified** | I1: Q^sec = 1, T^clr = 0, 1-h steps, cyclic 24 h. E1: minute cells, H as the clearance, not cyclic |
| (26c) siding capacity, meets and passes | **not implemented** | E1: waiting trains hold no cell; I1: no opposing trains |
| (27) work dwell | **not implemented** | — |
| (28) connection time T^cls | **implemented** | inside `wait` (T_cls = 6 h, cyclic) |
| (29) car waiting cost Z_3 | **implemented** | C_carhr · cars · wait in the flow column |
| R1a block volume to layer 2 | **not implemented** | — |
| R1b x_p − x^tf ≤ 0 | **simplified** | tf rows |
| R3 work events layer 2 = layer 3 | **not implemented** | — |
| §4.1 GMNS network at three resolutions | **not implemented** | E1: 3 abstract cells; I1: one line with 3 sections |
| §4.2 rail cellular automaton | **not implemented** | E1 uses only its occupancy rule, on a fixed chain |
| §4.3 capacity from signal blocks and sidings; h^opp vs h^fol, flights | **not implemented** | E1 uses one headway |
| §5.1 busy period W(N) | **implemented in I2** | as the section column cost (Cap = 2, T = 5); not derived from a timetable |
| §5.2 report read off a timetable; §5.3 hump, train and meet reports | **not implemented** | — |
| §5.4 quadratic routing model (QUBO) | **not implemented** | I2 uses exact W(N); the R2 penalty has the same cross-term shape (§9), not tested |
| §6.1 ADMM over the request rows | **not implemented** | `one_at_a_time` is a block-coordinate heuristic at fixed (μ, ρ) |
| §6.2 second-order step λ ← λ + M r; §6.3 checked loop | **not implemented** | SOP uses fixed LP duals and sweeps ρ |
| §7.1 four-yard line instance | **not reproduced** | I1 is a related but different instance (§13, I1-e) |
| §7.2 two blocks at one bottleneck | **implemented exactly** | I2; plans 84 / 60 / 54 / 126 |
| §7.3 constructed corridors; §8 corridor and national network | **not implemented** | — |

## 15. Gap table: M1–M3 now vs the target

Only what is true now is written in the "now" column.

| Dimension | Now (M1–M3) | Target | Gap |
|---|---|---|---|
| DEGH scale | E1: 2 trains, 330 columns, 49 rows. E2: 9 subunits, 31 columns, 23 rows. I1: 15 subunits, 68 columns, 71 rows. I2: 3 subunits, 33 columns, 1 row | corridor and national networks with all three layers | orders of magnitude in subunits, columns and rows |
| Joint-state scalability | Full cumulative DP: 27,379 (E1), 38,079 (E2), 64 (I2) states; I1 did not finish in 300 s. Exact grouped DP on I1: 1.36 million states, about 34 s per ρ. On a larger internal blocking network the full and the grouped DP did not finish | a joint state that grows with the frontier, not with all rows | frontier-based DP (`research_notes.md`): proposed, not implemented |
| Train generation / service design | one candidate train per block: not run, or one of 2 daily slots; straight through; no capacity, work events, swaps or balance | candidate trains on routes and 4-h slots; rows (11)–(22a) | most of layer 2 |
| Timetabling realism | E1: minute cells with headway, 2 trains on 3 cells, both directions. I1: hour cells, no headway or clearance, one direction | signal-block cells, h^opp / h^fol, sidings, dwell, meets; rows (23)–(29) | most of layer 3 |
| SOP solver scalability | upstream `cumulative_dp` is exact only while the state fits; `joint_min` timed out on I1; the MIQP value check needs CPLEX | bounds on corridor-size models | no SOP method here has been shown to scale |
| ADMM | block-coordinate heuristic (upstream `one_at_a_time`) at fixed (μ, ρ) | real cross-layer coordination: ADMM over R1a–R3 with a second-order step and the checked loop | not implemented |
| Zone decomposition | exact grouped DP with hand-chosen groups (a yard, its flows, its trains); partial-quadratic bounds on row subsets | zone-based optimization | not implemented beyond grouping |
| Network scale | one four-yard line; 3 abstract cells | corridor and national | — |

**Why one SOP solver serves three rail problems.**
- Each problem is written as subunits choosing columns, with all coupling in linking rows (L1).
- The bound z_AU, the cumulative DP and the certificates depend only on (C_k, c_p, a_p, b, σ), never on what a subunit means.
- So the same upstream code runs unchanged on train schedules, block chains, yard plans, block trains and section counts.

**How far that is from the target.** It is the size of the gap table above. Today the integrated benchmarks are a four-yard line with simplified block trains and a two-block example, and the joint-state DP does not yet scale beyond them.
