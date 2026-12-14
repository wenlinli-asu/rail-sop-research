# Milestone 1 technical report: second-order pricing on cell-based train timetabling

Version `v0.1.0-milestone1`, December 2026. The working notes in Chinese are in `docs/说明.md`, sections 0-7. Raw logs are in `experiments/*/logs/`, and labelled results are in `results/`.

## 1. Goal and scope

Milestone 1 asks whether Prof. Zhou's published SOP framework (`second-order-pricing`, manuscript V8.10) can be applied **unchanged** to our cell-based train timetabling model, and whether its augmented bound closes the LP gap there. "Applied unchanged" means three things:
- no new SOP solver;
- no new joint-state DP;
- the upstream kernel is called through a thin adapter.

Out of scope: rail blocking (Milestone 2), integrated blocking and timetabling (Milestone 3), and any claim about speed.

## 2. Upstream code

Two repositories are git submodules pinned to the commits recorded in `upstream/SHAS.md`:
- `second-order-pricing` at `72a2e4a`, the Python framework;
- `sop-vrptw-routeopt` at `e427665`, a C++ VRPTW teaching implementation.

`sop/core.py` is byte-identical to the V8.10.1 package that the author distributed. The functions used are:
- `Column`, `Problem`: the data model (`D`: one column per subunit; `H` rows with capacities);
- `dw_lp`: the master LP over a column pool, returning z_LP and the duals μ;
- `lagrangian(P, μ)`: the classical Lagrangian value L(μ);
- `cumulative_dp(P, μ, ρ)`: the exact augmented minimization over the cumulative joint state;
- `joint_min(P, μ, ρ)`: the same by depth-first B&B. It calls `cumulative_dp` only when there are ≤ 12 coupled rows;
- `exact(P)`: B&B with hard rows (z_IP);
- `row_term`, `al_value`: the per-row augmented term and the augmented value of one selection.

## 3. Model

### 3.1 Physical rules

These rules are the same as in our earlier prototype.
- A train is a fixed chain of tasks. Task i occupies cell r_i, a single-track block section that holds one train, for d_i minutes.
- Between two tasks a train may wait at a station; while waiting it holds no cell.
- Headway: two occupations of one cell conflict unless e₁ + H ≤ s₂ or e₂ + H ≤ s₁. On the integer grid this means the protected intervals [s, e + H) of different trains are disjoint.
- **Objective: total travel time**, Σ_k (completion_k − release_k). This is the cost used by the adapter, by the old single-train DP and by the compact MILP. It differs from total delay by the constant Σ free run (23 on case04g). The optimum and the absolute gap are the same under both, but percentages are not. All percentages in this report use total travel time.

### 3.2 DEGH form (manuscript eq. 4.1)

| Block | Timetabling |
|---|---|
| D | Σ_p x_pk = 1 for each train k; a column p is a chain schedule s = (s₁, s₂, s₃) |
| E | none |
| G | none |
| H | Σ_k Σ_{p ∋ (r,t)} x_pk ≤ 1 for each cell-minute (r, t); column p loads (r, t) for t ∈ [s_r, s_r + d_r + H) |
| cost | c_p = completion − release |

Column pools:
- X_ref: every schedule with own delay ≤ 30; 10,912 columns on case04g.
- X_UB: own delay ≤ UB − Σ free run; 330 columns and 49 rows on case04g.

X_UB keeps every plan of cost ≤ UB, so z_IP and the optimal plan are those of X_ref. The augmented minimizations run on X_UB. Section 6.1 shows that on case04g this does not change their values.

### 3.3 Penalty convention

z_AU(μ, ρ) = min_x c'x + Σ_i [μ_i r_i + ρ_paper r_i²], with r = Hx + s − b and an integer slack s ≥ 0. The code writes (ρ_code/2) r², so ρ_code = 2 ρ_paper. The threshold is ρ*_paper = (z_IP − L(μ))/δ², with δ = 1, and grids are given as ρ/ρ* ∈ {0, 0.1, 0.25, 0.5, 1.0, 1.01}.

### 3.4 Cumulative joint state

The stages of `cumulative_dp` are the trains (A, then B), and its state is the vector of cell-minute loads accumulated so far. Each row is charged `row_term` only after the last stage. The state count does not depend on (μ, ρ): it is 9,241 on case04 and 27,379 on case04g (X_UB). A worked transition is in `README.md`.

## 4. Instances

| Instance | Trains (cells, minutes) | Release | H | Source |
|---|---|---|---|---|
| case04 | A 1-2-3: 5,5,5; B 1-2-3: 5,5,5 | 0, 0 | 3 | `benchmarks/timetabling/case04_two_trains_three_resources.json` (our earlier benchmark) |
| case04g | A 1-2-3: 3,5,5; B 1-2-3: 5,2,3 | 0, 0 | 3 | case04 with durations changed, to obtain an LP gap |
| case04o | A 1-2-3: 5,5,5; B 3-2-1: 5,5,5 | 0, 0 | 3 | A4: opposing directions |
| case04og | A 1-2-3: 3,2,2; B 3-2-1: 2,2,2 | 0, 0 | 3 | A4 **sensitivity variant**: opposing, with a gap |

Opposing traffic (A4):
- **Direction exclusion:** a cell holds one train at a time in either direction, so trains can meet and pass only at stations between cells.
- **Headway semantics:** the same H for same-direction and opposing pairs, i.e. e₁ + H ≤ s₂ or e₂ + H ≤ s₁.

## 5. Results

### 5.1 E0: Prof. Zhou's examples reproduced

All upstream examples reproduce: `single_track`, both `periodic` formulations, Example 5 at normal and double demand, `cumstate_ex5.py`, and VRPTW R112 with 25 customers and no cuts. The table is in `README.md` and the logs are in `experiments/E0_reproduction/logs/`.

### 5.2 E1 summary

| Instance | z_LP | z_IP | SOP at 0.1 / 0.25 / 0.5 / 1.0 / 1.01 ρ* | ρ*_paper |
|---|---|---|---|---|
| case04 | 38 | 38 | no gap (38 at every point) | 0 |
| case04g | 30 | 31 | 30.1 / 30.25 / 30.5 / 31 / 31 | 1 |
| case04o | 38 | 38 | no gap | 0 |
| case04og (sensitivity) | 18.5 | 19 | 18.55 / 18.625 / 18.75 / 19 / 19 | 0.5 |

**Independent checks of z_IP** (case04g = 31; case04og = 19):
- HiGHS path MILP on X_ref (57 s on case04g, 22 s on case04og);
- CPLEX 22.2 CLI path MILP (0.6 s; optional);
- compact big-M MILP without a column pool (0.01 s);
- upstream `exact` (27,227 nodes on case04g, 149 on case04og);
- enumeration of all pairs of X_UB (27,225 on case04g, 7,056 on case04og);
- the old joint resource-order DP (legacy tier).

**Classical LR on case04g:**
- at the LP duals: 30, which equals z_LP;
- upstream subgradient, 300 Polyak steps: 29.04;
- the old prototype's LR: 24.66 (legacy tier).

**Orders on case04g** (`run_e1_orders.py`, delay ≤ 12, checked with a fixed-order compact MILP):
- B first (BBB) = 31, optimal: A waits 8 min.
- A first (AAA) = 32. Its best plan costs more than UB, so it is correctly absent from X_UB.
- AAB = 40.

### 5.3 Why the LP is fractional and how the penalty removes it

The LP takes two half-plans per train, A (0,3,8)/(8,11,16) and B (0,5,7)/(6,11,13). Their conflicts cancel at weight ½ and the cost is 30. The duals price cell 2 minute 9 (μ = 6), cell 3 minute 12 (μ = 1) and cell 3 minute 15 (μ = 1).

Over integer plans, the cheapest infeasible plan is A (7,10,15) with B (0,5,7). It costs 30 and overlaps B's protected interval for one minute in cell 1 (minute 7), on a row priced at μ = 0. The classical Lagrangian cannot see this overlap.

The augmented bound charges it ρ_paper · 1². The optimal plan, worth 31 − μ + ρ_paper through its idle priced row, ties with it until ρ_paper = 1 = ρ*. Hence z_AU = 30 + ρ_paper (the straight line in `results/figures/e1_gap_closing.png`), and 31 from ρ*. The output of `explain_case04g.py` is in `experiments/E1_timetabling/logs/case04g_explain.json`.

## 6. Milestone 1 audit

### 6.1 A1: restricted pool versus full pool

The question: at finite ρ, can a column dropped from X_UB give a lower augmented value? `run_a1_fullpool.py` answers it in three steps:
1. It enumerates exactly all 29.8 million pairs of X_ref.
2. It bounds the tail, own delay > 30 with no horizon. Each `<=` row term is ≥ −min(μb, μ²/(2ρ_code)), so any plan using such a column has augmented value ≥ 23 + 31 − S, where S = Σ_i min(μ_i b_i, μ_i²/(2ρ_code)).
3. It runs upstream `joint_min` on X_ref as a cross-check. That run timed out at 120 s per point and is not used as a bound.

This is done for both the X_UB and the X_ref LP duals.

| ρ/ρ* | 0 | 0.1 | 0.25 | 0.5 | 1.0 | 1.01 |
|---|---|---|---|---|---|---|
| z_AU(X_UB) = z_AU(X_ref) = z_AU(full pool) | 30 | 30.1 | 30.25 | 30.5 | 31 | 31 |
| tail lower bound (μ of X_UB / μ of X_ref) | 46 / 46 | 46 / 46 | 46 / 46 | 47 / 47.5 | 47.5 / 48.25 | 47.5 / 48.26 |

No value changes, and L(μ) = 30 on the full pool, so ρ* = 1 is unchanged. The reason is specific to this instance: Σμ = 8, while a tail column costs at least 15 more than UB. Data: `results/a1_full_pool.csv`.

### 6.2 A2: two kinds of certificate

- **LB = UB optimality proof:** the exact augmented minimum, a valid lower bound, equals an independently verified feasible value.
- **All augmented minimizers have zero residual:** the property Prop. 2 gives for ρ > ρ*.

| case04g (both μ choices) | z_AU | minimizers | LB = UB proof | all minimizers r = 0 |
|---|---|---|---|---|
| 0.1, 0.25, 0.5 ρ* | 30.1, 30.25, 30.5 | 2: one feasible with a slack credit (value < cost), one infeasible | no | no |
| 1.0ρ* | 31 | 2: the optimal timetable, and the infeasible A (7,10,15) with B (0,5,7) | **yes** | **no** |
| 1.01ρ* | 31 | 1: the optimal timetable | **yes** | **yes** |

case04og behaves the same way: at 1.0ρ* there are 3 minimizers, 2 feasible and 1 infeasible; at 1.01ρ* there are 2, both feasible.

Upstream `Problem.residual` chooses the best integer slack per row. At μ = k·ρ_code/2 two slacks tie, so a feasible plan can be reported with r = −1. A zero residual reported upstream is therefore sufficient but not necessary.

### 6.3 A3: the objective

The objective is total travel time throughout (section 3.1). For case04g, 31 = 23 (free run) + 8 (waiting): the gap is 3.23% of total travel time, or 12.5% of total delay.

### 6.4 A4: opposing traffic

case04o has no LP gap (38 = 38), and that is reported as is. The sensitivity variant case04og has a gap of 0.5 (2.63%), which SOP closes at ρ* = 0.5. Full tables are in `experiments/E1_timetabling/logs/e1_opposing.md`.

### 6.5 A5: the old LR (24.66)

The old prototype's LR uses the same relaxation as the new model: the cell-minute capacity row, the same protected interval and the same objective. Its column set differs: it uses every schedule ending by its horizon, 2,509 columns, but the LP value is the same (30). The two parts of the gap are separate:
- **24.66 → 30: a first-order problem.** A fixed Polyak step θ = 1.5 stalls at 24.66; θ = 0.5 reaches 29.36, and the LP duals give 30 = max_μ L(μ). Any good first-order method closes this part.
- **30 → 31: the part only SOP closes** at these duals.

## 7. Reproducibility

| Tier | What | Requirement |
|---|---|---|
| Standalone | E0 (Python examples), VRPTW R112, E1 (`run_e1.py` except `[legacy]` rows), orders, opposing (A4), A1, A2, the LP explanation, results/figures, tests | a fresh clone, `git submodule update --init`, `pip install -r requirements.txt`; a C++17 compiler for VRPTW |
| Optional solver | CPLEX CLI cross-checks | `CPLEX_BIN` |
| Legacy (not reproducible from this repository) | old LR 24.66, old joint order DP, old single-train DP | `RAIL_LEGACY_IDP` pointing to our earlier private prototype |

The exact commands, and which ones passed in a clean-clone test, are in `README.md`.

## 8. Limitations

See `README.md`, section Limitations. In short: these are two-train instances, two of them constructed to have a gap; the restricted-pool check is done for case04g only; there is no state cap in `cumulative_dp`; and nothing here shows that SOP is faster than a MILP solver.
