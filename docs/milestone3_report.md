# Milestone 3 technical report: SOP with a cross-layer joint state on small integrated rail instances

December 2026.
- Code: `adapters/integrated.py`; `experiments/E3_integrated/` (`run_e3.py`, `run_e3_states.py`, `make_e3.py`).
- Results: `results/e3_results.csv` (every number with its label), `results/e3_tables.md`, `results/figures/e3_*.png`.
- Tests: `tests/test_milestone3.py`.
- Working notes in Chinese: `docs/说明_milestone3.md`.

## 1. Questions

1. Does Prof. Zhou's SOP framework, used **unchanged**, close the LP–IP gap of a small model that integrates three layers?
   - **blocking:** which blocks each yard builds, and which block chain each car flow takes;
   - **train service:** which trains run;
   - **timetable:** when they run, on single-track cells.
2. Separately: what is integration worth compared with solving the layers one after another?

The two questions get two separate numbers: the **integration benefit** and the **SOP gap closing**. Only small instances are used, and nothing here is a claim about speed.

## 2. Sources and what is reused

| Source | Used for |
|---|---|
| Paper.md §3, Appendix B | the three plans, notation and rows (1)–(29), the request rows R1a/R1b/R2/R3; costs Z (blocking), Z₂ (train-miles × H), Z₃ (car-hours) |
| Paper.md §4.2–4.3 | the cell rule: one train per single-track section (Q^sec = 1), written on departure variables, row (26b) |
| Paper.md §5.3, §6 | the reports of resources; the price-only and single-move rules (used as heuristics). The §6 ADMM has **no runnable code** in the paper's material, so it is not run |
| Paper.md §7.1 | the four-yard line a–b–c–d (Lecture 3), with the 6 car ODs of upstream Example 5 |
| Paper.md §7.2, Appendix A `rail_report.py` | I2 exactly as in Table 9. W(N) equals `rail_report.wait_fluid` for N = 0..28; this is checked when `PARTC_CODE` points to that code, and that code is optional |
| Lecture 3 GAMS data (`data_lecture3_l23.gms`) | train parameters: Q^car = 90, C^trmile = 5, C^carhr = 3, T^cls = 6 h, 3 one-hour steps per 100 mi, C^start = 0. The Lecture 3 integrated MIP itself (72 candidate trains, 82 steps, not proved optimal in 2 h in the paper) is far too large for an exact joint state, so it is not used |
| upstream `sop/apps/blocking4.py` (submodule) | the whole blocking layer of I1: columns, costs and rows unchanged |
| upstream `sop/core.py` (submodule) | every bound and minimization: `dw_lp`, `lagrangian`, `exact`, `joint_min`, `cumulative_dp`, `one_at_a_time`, `al_value`, `row_term` |
| E2 code (`experiments/E2_blocking/e2_lib.py`) | the grouped DP (adapted from upstream `grouped_dp_ex5.py`), merged-state DP, stage counts, partial-quadratic bound, MIQP check |

## 3. The integrated DEGH formulation

**Notation:** x selects one column per subunit, and every coupled row reads Σ_j a_ij x_j (sense) b_i.

### 3.1 I1: Example 5 line with block trains on cells

**Subunits (D):**

| Block | Subunits and columns | Layer |
|---|---|---|
| D_K | 6 car flows. A column is a blocking4 block chain. A chain with transfers is expanded into one column per departure slot of each block train it rides, and its cost adds Z₃ = C^carhr · cars · wait at every transfer yard, with wait = ((dep′ − arr − T^cls) mod 24) + T^cls. This is row (29) in column form | 1 (+3) |
| D_Y | yards a, b, c: the blocking4 formation plans; track capacity C2 inside the columns | 1 |
| D_T | 6 candidate block trains, one per block: "not run", or daily from the block's origin at slot σ ∈ {0 h, 12 h}, straight to its destination. Cost Z₂ = H · C^trmile · miles, with H = 70 days | 2, 3 |

**Coupled rows (E, G, H), with the cross-layer rows in bold:**

| Family | Row | Couples | Count |
|---|---|---|---|
| E | none in I1. A single model replaces the three layer copies, so the request rows R1a/R1b of the paper become the ≤ linking rows below | — | 0 |
| G | f:k:b: x_{k, uses b} − y_{builds b} ≤ 0 (forcing) | flow ↔ yard (layer 1) | 15 |
| G | min:b: tier · y_{builds b} − cars on b ≤ 0 (minimum volume, C4) | flows ↔ yard (layer 1) | 6 |
| H | handle:b (C3), link:bc (C5), as in blocking4 | layer 1 | 2 |
| **G (cross-layer: block service)** | **sv:b**: Σ_{S ∋ b} y_S − Σ_σ z_{b,σ} ≤ 0. Every built block rides its train: rows (11) and (16) | **yard (layer 1) ↔ train (layer 2)** | 6 |
| **G (cross-layer: connection timing)** | **tf:k:b@σ**: x_{k, chain with b timed at σ} − z_{b,σ} ≤ 0. A transferring flow rides the train it was timed on: the connection rows (28)–(29) | **flow (layers 1, 3) ↔ train time (layer 3)** | 18 |
| **H (cross-layer: cells)** | **cell:g@t**: Σ trains on section g in hour t ≤ 1. Row (26b), Q^sec = 1, written only where 2 or more trains could meet | **train ↔ train (layer 3)** | 24 |

- **Train capacity (row 15) is not written.** A daily train carries 90 cars, and no block has more than 1,100 cars per 70 days (15.7 per day), so the row cannot bind.
- **Size:** 68 columns, 71 coupled rows, 15 subunits, 2.4 × 10⁸ joint plans.

### 3.2 I2: two blocks at one bottleneck (paper §7.2)

| Family | Content |
|---|---|
| D | block A (16 trains) and block B (12 trains): "main" through the section, or "alt" at Δ = 3 h per train; section s: one column per N = 0..28 with cost W(N) = N/2 · max(0, N/Cap − T), Cap = 2, T = 5 |
| **E (cross-layer request row)** | **R2:s**: 16 y_A + 12 y_B − N = 0. The trains that layer 2 sends equal the trains that layer 3 times. It couples **blocks (layer 2) ↔ section (layer 3)** |
| G, H | none |

The four plans cost 84, 60, 54, 126, as in Table 9.

## 4. Exact values

| | I1 | I2 |
|---|---|---|
| z_LP (upstream `dw_lp`; HiGHS LP equal) | 681,471.43 | 53.75 |
| z_IP, HiGHS MILP | 709,400 | 54 |
| z_IP, upstream `exact` (B&B) | 709,400 (21.7 million nodes, 295 s) | 54 |
| z_IP, CPLEX 22.2 CLI (optional) | 709,400 | 54 |
| z_IP, enumeration of every plan | — | 54 (116 plans) |
| LP gap | 27,928.57 (3.94% of z_IP) | 0.25 (0.46%) |
| ρ*_paper = (z_IP − L(μ_LP))/δ², δ = 1 | 27,928.57 | 0.25 |

Both gaps come from the model as written. Nothing was changed to create them, and no sensitivity variant was needed.

## 5. Which rows create the gap

**I1.** The LP mixes two plans, 9/14 and 5/14:

| | Plan 1 (9/14) = the integer optimum | Plan 2 (5/14) |
|---|---|---|
| Blocks built | ab, bc, cd | ab, bc, bd; no cd |
| a→d | via b and c | via ab + bd |
| b→d | via bc + cd | on bd |
| c→d | served | unserved |

- Block bd is built 0.357 times and block cd 0.643 times.
- **Through the served rows sv**, each of them rides only a fraction of a train, so a fractional block pays only a fractional train.
- **Priced rows:** 10 forcing rows, 6 sv rows and 2 min rows. Each sv row is priced at exactly its train's cost: sv:ad 122,500; sv:bd 94,500; sv:ac 80,500; sv:bc 52,500; sv:cd 42,000; sv:ab 28,000.
- **Unpriced rows:** the timetable rows (cell, tf) have price 0. The LP mixes the slots consistently (train ab runs 0.643 at 0 h and 0.357 at 12 h, and the flows on it split the same way).

**So in I1 the gap is created by the layer-1 rows f and min together with the cross-layer rows sv (layer 1 ↔ 2). The timetable rows do not contribute.**

**I2.** The LP keeps block A on the alternative and puts 11/12 of block B through the section: N = 11, W(11) = 2.75, total 51 + 2.75 = 53.75.
- The only coupled row, the request row R2, is priced at μ = 3 = Δ.
- **So in I2 the gap is created by the cross-layer request row R2 alone.**

## 6. The cross-layer cumulative joint state

### 6.1 I2: the full joint state (upstream `cumulative_dp`, order: A, B, section)

The state is the load of R2.

| Stage | States | Content (state: cheapest partial cost, plan) |
|---|---|---|
| after block A | 2 | R2 = 0: 48 (A alt); R2 = 16: 0 (A main) |
| after block B | 4 | R2 = 0: 84; R2 = 12: 48 (A alt, B main); R2 = 16: 36 (A main, B alt); R2 = 28: 0 (both main) |
| after section s | 57 | R2 = 28 − N, …, i.e. every integer from −28 to 28 |
| final charge, 0.5ρ* | — | min of cost + row_term(R2) = **53.875**, at R2 = 1 (N = 11, cost 50.75: infeasible) |
| final charge, 1.0ρ* | — | **54**, reached at two states: R2 = 0 (the optimum, N = 12, cost 54) and R2 = 1 (N = 11, cost 50.75 + μ·1 + ρ·1² = 54) |

- The counts 2, 4, 57 equal upstream `cumulative_dp` on prefix problems.
- The minima equal upstream `cumulative_dp`.
- Order "section first" gives 29, 45, 57.

### 6.2 I1: why the full joint state does not fit, and the grouped DP that does

The full state is the vector of all 71 coupled-row loads. `results/figures/e3_joint_state_I1.png` shows it along the optimum, subunit by subunit:

| Steps | Subunits | What happens to the state |
|---|---|---|
| 1–6 | flows | each adds its forcing loads (+1 per block used), min loads (−cars), handle/link loads and its tf loads (+1 per timed transfer) |
| 7–9 | yards | building ab, bc, cd returns those forcing rows to 0, adds the tier to min, and adds +1 to sv:ab, sv:bc, sv:cd |
| 10–15 | trains | ab at 12 h, bc at 0 h, cd at 12 h bring sv back to 0 and the tf rows of their slot back to 0, and add +1 to their cell rows. The other 3 trains do not run |

At the end, the f, sv and tf rows are 0; the min rows are negative; handle:b = 12 ≤ 20; link:bc = 19 ≤ 30; every cell row is ≤ 1. So r = 0.

**States per stage of the full DP** (upstream `cumulative_dp` on prefix problems):

| Order | States per stage | Result |
|---|---|---|
| flows, yards, trains | 2, 12, 216, 432, 2,592, 5,184, 41,472, 165,888, 331,776, 995,328 | stage 11 not run: its upper estimate (states × columns) is 2,985,984 > the 2,000,000 cap |
| trains, yards, flows | 3, 9, 27, 81, 243, 729, 5,832, 23,328, 46,656, 93,312, 559,872 | stage 12 not run: upper estimate 10,077,696 > 2,000,000 |
| by yard (yard, its flows, its trains) | 8, 16, 96, 1,728, 5,184, 15,552, 46,656, 186,624, 373,248 | stage 10 not run: upper estimate 2,239,488 > 2,000,000 |

- The full call was killed after 300 s.
- The cause is the same as in E2: settled rows never leave the state, and every f, sv and tf row joins exactly two subunits.

**The exact grouped two-level DP** (`e2_lib.grouped_dp`, adapted from upstream) has groups {yard, its flows, its trains}.
- Rows used inside a single group are charged with `row_term` when the group's menu is built, so they leave the state there.
- Only the 25 cross-group rows stay in the outer state.

| Group | Inner states after each subunit | Rows settled inside | Menu size | Outer states after the group |
|---|---|---|---|---|
| yard a + 6 | 8, 16, 96, 1,728, 5,184, 15,552, 46,656 | 31 | 360 | 360 |
| yard b + 4 | 4, 8, 48, 144, 432 | 13 | 288 | 101,952 |
| yard c + 2 | 2, 4, 12 | 2 | 12 | 1,192,608 |

- Totals: 69,894 inner and 1,294,920 outer states, about 34 s and 1.49 GB at each ρ.
- **All I1 SOP values below come from this exact grouped DP.** They do not come from the full `cumulative_dp`, which does not finish, nor from `joint_min`, which timed out and is NOT a bound.
- At every point they equal the CPLEX MIQP value of z_AU, an independent check that is not part of SOP.

## 7. Comparison

**Headline** (I1 SOP values from the exact grouped DP; I2 from upstream `cumulative_dp`):

| | z_LP | best sequential UB | z_IP | SOP 0.1ρ* | SOP 0.5ρ* | SOP 1.0ρ* | % closed (0.1 / 0.5 / 1.0) | ρ_min/ρ* |
|---|---|---|---|---|---|---|---|---|
| I1 | 681,471.43 | 709,400 | 709,400 | 684,264.29 | 695,435.71 | 709,400 | 10 / 50 / 100 | 1.000 |
| I2 | 53.75 | 84 | 54 | 53.775 | 53.875 | 54 | 10 / 50 / 100 | 1.000 |

- **Classical LR:** at the LP duals it equals z_LP. With 300 subgradient steps it ends below z_LP on I1 (588,178).
- **Merged states:** of the 6 merged-state variants, only "merge all" finishes on I1, and it gives z_LP.
- **Partial-quadratic bound** (quadratic on a row subset, upstream `cumulative_dp`): a valid LB at every point, and exact from 0.25ρ*.
- **CPLEX MIQP:** an independent check of z_AU, not SOP; it equals the SOP values at every point.

**Full tables** (generated into `results/e3_tables.md`):

#### I1

| Method | Value | Label |
|---|---|---|
| LP (upstream `dw_lp`) | 681,471.43 | valid LB |
| classical LR at the LP duals | 681,471.43 | valid LB |
| classical LR, 300 subgradient steps | 588,178.43 | valid LB |
| MILP (HiGHS; CPLEX; upstream `exact`) | 709,400.00 | feasible UB + optimality proof |
| sequential: blocking_first | 709,400.00 | feasible UB (layer 1 optimal alone, then trains and timetable for its blocks) |
| sequential: timetable_first | 756,200.00 | feasible UB (cheapest covering trains at earliest free slots, then layer 1 and flows) |
| block-coordinate augmented optimization heuristic (upstream `one_at_a_time`, not ADMM) at ρ* | 709,400.00 | heuristic estimate (plan feasible: True, cost 709,400.00) |

| ρ/ρ* | cumulative_dp | joint_min (300 s) | grouped DP | merged state: best finished (variants finished) | CPLEX MIQP check | partial-quadratic | % closed |
|---|---|---|---|---|---|---|---|
| 0.0 | not complete | 681,471.43 (NOT a bound, timed out) | 681,471.43 | 681,471.43 (1 of 6) | 681,471.43 | 681,471.43 | 0.0% |
| 0.1 | not complete | 703,814.29 (NOT a bound, timed out) | 684,264.29 | 681,471.43 (1 of 6) | 684,264.29 | 682,357.14 | 10.0% |
| 0.25 | not complete | 733,139.29 (NOT a bound, timed out) | 688,453.57 | 681,471.43 (1 of 6) | 688,453.57 | 688,453.57 | 25.0% |
| 0.5 | not complete | 740,121.43 (NOT a bound, timed out) | 695,435.71 | 681,471.43 (1 of 6) | 695,435.71 | 695,435.71 | 50.0% |
| 1.0 | not complete | 709,400.00 (NOT a bound, timed out) | 709,400.00 | 681,471.43 (1 of 6) | 709,400.00 | 709,400.00 | 100.0% |
| 1.01 | not complete | 709,400.00 (NOT a bound, timed out) | 709,400.00 | 681,471.43 (1 of 6) | 709,400.00 | 709,400.00 | 100.0% |

ρ_min/ρ* = 1.0000 (bisection, 20 steps, by grouped two-level DP (exact)).

- ρ = 1.0ρ*: z_AU = 709,400.00; 4 minimizer(s), complete: True; r = 0 for all: False (CPLEX MIQP no-good loop)
- ρ = 1.01ρ*: z_AU = 709,400.00; 2 minimizer(s), complete: True; r = 0 for all: True (CPLEX MIQP no-good loop)

#### I2

| Method | Value | Label |
|---|---|---|
| LP (upstream `dw_lp`) | 53.75 | valid LB |
| classical LR at the LP duals | 53.75 | valid LB |
| classical LR, 300 subgradient steps | 53.75 | valid LB |
| MILP (HiGHS; CPLEX; upstream `exact`) | 54 | feasible UB + optimality proof |
| sequential: blocking_first | 126.00 | feasible UB |
| sequential: timetable_first | 84 | feasible UB |
| sequential: price_only_both_blocks | — | heuristic: oscillates between 11 and 00, no plan reached, no bound |
| sequential: single_moves_from_11 | 54 | feasible UB (stops at a plan no single move improves) |
| block-coordinate augmented optimization heuristic (upstream `one_at_a_time`, not ADMM) at ρ* | 54 | heuristic estimate (plan feasible: False, cost 50.75) |

| ρ/ρ* | cumulative_dp | joint_min (300 s) | grouped DP | merged state: best finished (variants finished) | CPLEX MIQP check | partial-quadratic | % closed |
|---|---|---|---|---|---|---|---|
| 0.0 | 53.75 | 53.75 | 53.75 | 53.75 (6 of 6) | 53.75 | — | 0.0% |
| 0.1 | 53.77 | 53.77 | 53.77 | 53.77 (6 of 6) | 53.77 | — | 10.0% |
| 0.25 | 53.81 | 53.81 | 53.81 | 53.81 (6 of 6) | 53.81 | — | 25.0% |
| 0.5 | 53.88 | 53.88 | 53.88 | 53.88 (6 of 6) | 53.88 | — | 50.0% |
| 1.0 | 54 | 54 | 54 | 54 (6 of 6) | 54 | — | 100.0% |
| 1.01 | 54 | 54 | 54 | 54 (6 of 6) | 54 | — | 100.0% |

ρ_min/ρ* = 0.9998 (bisection, 20 steps, by upstream cumulative_dp).

- ρ = 1.0ρ*: z_AU = 54; 2 minimizer(s), complete: True; r = 0 for all: False (enumeration)
- ρ = 1.01ρ*: z_AU = 54; 1 minimizer(s), complete: True; r = 0 for all: True (enumeration)



## 8. Integration benefit vs SOP gap closing

These are two different quantities.
- **Integration benefit** = (best sequential − integrated optimum) / best sequential. It is a property of the *problem*.
- **SOP gap closing** = (z_AU − z_LP) / (z_IP − z_LP). It is a property of the *bound*.

| | Blocking first | Timetable first | Best sequential | Integrated optimum | **Integration benefit** | **LP gap closed by SOP at 1.0ρ*** |
|---|---|---|---|---|---|---|
| I1 | 709,400 | 756,200 | 709,400 | 709,400 | **0%** | **100%** |
| I2 | 126 | 84 | 84 | 54 | **30/84 = 35.71%** | **100%** |

What each sequential method does:
- **I1, blocking first:** solve layer 1 alone (blocking4 MILP), then trains and slots for its blocks. That optimum, ab/bc/cd, already needs the fewest trains and has no cell conflict, so integration gains nothing on I1.
- **I1, timetable first:** the cheapest covering trains at their earliest free slots, then blocks and flows. All three trains run at 0 h, and cars wait 21 h instead of 9 h at each transfer, which costs 46,800 more.
- **I2, blocking first:** each block takes its cheapest route alone, so both go main, N = 28, total 126.
- **I2, timetable first:** the section alone picks N = 0, and both blocks are forced onto the alternative: 84.

Other heuristics:
- The paper's price-only rule oscillates between (1,1) and (0,0) and gives no bound.
- A best-improvement single-move search from (1,1) reaches (0,1) = 54.
- **The block-coordinate augmented optimization heuristic** (upstream `core.one_at_a_time` at ρ*, *not ADMM*):
  - on I1, started from the blocking-first plan, it returns the feasible optimum 709,400;
  - on I2 it returns 54 with an infeasible plan (N = 11, cost 50.75), so it is a heuristic estimate only.

## 9. Certificates, reported separately

| | LB = UB optimality proof | Guaranteed zero-residual minimizers (all augmented minimizers have r = 0) |
|---|---|---|
| I1 | **from 1.0ρ***: z_AU = 709,400 = z_IP (exact grouped DP; CPLEX MIQP agrees) | **from 1.01ρ***. At 1.0ρ* the CPLEX no-good census finds 4 minimizers: the two mirror optima (0 h and 12 h slots swapped), both feasible, and 2 infeasible plans of cost 643,500 (a→c on block ac that yard a does not build, b builds bd, b→c and c→d unserved). At 1.01ρ* only the 2 feasible optima remain (next best 709,679.29) |
| I2 | **from 1.0ρ*** | **from 1.01ρ***. At 1.0ρ*, enumeration finds the optimum and N = 11 (infeasible) tied; at 1.01ρ*, only the optimum |

- Both instances behave like Milestone 1's case04g: an infeasible plan ties at exactly ρ*, as Prop. 2 allows.
- ρ_min/ρ* = 1.000 on both. The gap closes linearly in ρ, because below ρ* the minimizer violates one row by one unit, so z_AU = L(μ) + ρ_paper.

## 10. Runtime, memory, state counts

| | I1 | I2 |
|---|---|---|
| MILP (HiGHS) | about 1 s | < 0.1 s |
| upstream `exact` | 295 s, 21.7 million nodes | < 0.1 s |
| full `cumulative_dp` | did not finish: killed after 300 s (the state counter stopped where the upper estimate passed 2 million) | 64 states in all (2 + 4 + 57 + start), instant |
| exact grouped DP, per ρ | 69,894 inner + 1,294,920 outer states, about 34 s, 1.49 GB | 2, 4 inner; instant |
| `joint_min` (upstream B&B) | timed out at 300 s at every ρ (NOT a bound) | instant (exact) |
| ρ_min bisection (20 steps) | 673 s (grouped DP) | < 0.1 s |

These numbers describe the methods; they are not a speed comparison.

## 11. Simplifying assumptions (disclosed)

- **I1:**
  - one block train per block, with no block swaps and no work events;
  - two departure slots per day (0 h, 12 h), not 4-hour slots;
  - trains do not stop en route;
  - a one-day cyclic timetable with H = 70 days;
  - train capacity not written, because it cannot bind;
  - single-track sections with Q^sec = 1.
- **I2:** exactly the paper's §7.2 example: two blocks, one bottleneck, fluid wait W(N).
- **Scale:** both instances are tiny. The paper's Lecture 3 integrated MIP is far larger.
- **No claim about speed:** a MILP solver solves both instances in about a second.

## 12. Reproduce

    python experiments/E3_integrated/run_e3.py I2                # seconds
    python experiments/E3_integrated/run_e3.py I1                # about 80 min, mostly time caps of joint_min / exact / full DP
    python experiments/E3_integrated/run_e3.py --rho-min-only I1 # rho_min by the exact grouped DP (about 11 min)
    python experiments/E3_integrated/run_e3_states.py            # joint-state transitions (I2 full, I1 grouped)
    python experiments/E3_integrated/make_e3.py                  # results/e3_results.csv, e3_tables.md, figures
    python -m pytest -q tests                                    # E3_SLOW=1 adds the I1 grouped-DP point

CPLEX is optional. Without it, the CPLEX MILP and MIQP rows say "skipped", the I1 minimizer census is skipped, and every other number is unchanged. `PARTC_CODE` (the paper's Appendix A code) is optional too; it is used only for the W(N) cross-check.
