# Milestone 2 technical report: second-order pricing on rail blocking (Example 5)

December 2026.
- Code: `experiments/E2_blocking/`.
- Logs, tables and figures: `experiments/E2_blocking/logs/`.

**Scope of this public version.** It covers the public benchmark: Prof. Zhou's four-yard Example 5, at demand ×1 and ×2, from upstream `sop/apps/blocking4.py`. We also ran the same code on internal blocking benchmarks. Their data and results are not part of this repository. Section 8 states only the general scalability finding from them.

## 1. Question

Can Prof. Zhou's SOP framework, used **unchanged**, solve rail blocking written in DEGH column form? How much of the LP gap does the augmented bound close?

- The upstream kernel is not reimplemented.
- Train service and timetables are in Milestone 3.
- Nothing here is a claim about speed.

## 2. What is reused and what is new

| Component | Status | Use |
|---|---|---|
| `sop/core.py` (upstream @ 72a2e4a, submodule `upstream/second-order-pricing`) | unchanged | `Problem`, `Column`, `dw_lp`, `lagrangian`, `exact`, `joint_min`, `cumulative_dp`, `row_term`, `al_value`, `row_layers` |
| `sop/apps/blocking4.py` (upstream) | unchanged | the benchmark: `build(1.0)`, `build(2.0)`. It is imported from the submodule, not copied |
| upstream `experiments/grouped_dp_ex5.py`, `agg_ex5.py` | logic unchanged | turned into functions whose Example 5 globals are parameters (`e2_lib.grouped_dp`, `e2_lib.merged_dp`). On Example 5 they reproduce the original scripts point by point, including `reference/agg_ex5.txt` (width 4 at 1.0ρ*: 554,346.15) |
| `experiments/E2_blocking/*.py` | new | runners: stage counts, guarded calls, joint-state trace, relaxation study, ρ_min bisection, minimizer census, report and figures |
| `e2_lib.miqp_cplex` | new | an **independent numerical check** of z_AU by the CPLEX 22.2 CLI. It is not the SOP kernel; Section 6 shows its values in their own column |

## 3. DEGH form of blocking (manuscript eqs. 4.1 and 5.1)

| Block | Rows |
|---|---|
| D_K | one column per car flow: a block chain served whole, or "unserved" at the penalty cost |
| D_Y | one column per yard: the set of outbound blocks it builds, with the track capacity (C2) inside the column |
| E | none |
| G_f | forcing, one row per (flow, block): flow k uses block b − yard builds b ≤ 0 |
| G_ℓ | minimum volume: tier · built − cars on the block ≤ 0 (in units of 50 cars, so δ = 1) |
| H | handling capacity at yard b (C3) and segment capacity on b–c (C5) |

Size: 31 columns, 23 coupled rows (f 15, min 6, handle 1, link 1), 9 subunits, 23,040 joint plans.

## 4. Exact values and where the LP gap comes from

| | z_LP | z_IP | Gap | ρ*_paper = (z_IP − L(μ_LP))/δ² |
|---|---|---|---|---|
| ex5x1 | 513,508.24 | **556,000** | 7.64% | 42,491.76 |
| ex5x2 | 986,842.11 | **1,194,000** | 17.35% | 207,157.89 |

z_IP is proven three ways: HiGHS, the CPLEX CLI, and upstream `exact` (2,615 nodes for ×1, 3,497 for ×2).

**Where the gap comes from (×1).**
- The LP mixes two block plans, 0.643 / 0.357. Block bd is "built" 0.357 times and block cd 0.69 times.
- Each fractional block pays its fixed cost and meets its minimum volume only in proportion.
- The highest-priced rows are forcing rows: f:ad:ad 350,000; f:ad:ac 127,486; f:bc:bc 114,503. These prices are what rule out "use a block that is not built", the manuscript's own explanation.

At ×2, segment b–c binds, and the LP splits the flows a→c, b→c and c→d into a served and an unserved share.

## 5. The cumulative joint state

Upstream `cumulative_dp` adds one subunit at a time (flows first, then yards). Its state is the vector of every coupled-row usage, and a row is settled only after the last stage.

**States per stage** (the empty start counts as 1; the count does not depend on μ or ρ):

| Stage | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | Total |
|---|---|---|---|---|---|---|---|---|---|---|
| New states | 2 | 6 | 30 | 60 | 180 | 360 | 2,880 | 11,520 | 23,040 | 38,079 |

- **No state ever merges:** the last stage has 23,040 states, exactly the number of joint plans.
- **Transitions:** the state along the optimum, stage by stage, is tabulated in `logs/e2_tables.md` and drawn in `logs/fig_transition_ex5x1.png`.
  - A flow adds +1 to the forcing row of each block it uses, and −cars to that block's minimum-volume row.
  - A yard that builds the block adds −1 per user, which brings the forcing row back to 0, and +tier to the minimum-volume row.

## 6. Results

The values in the SOP columns come from the **SOP kernel**: upstream `cumulative_dp` and `joint_min`, and the grouped DP adapted from upstream. The **CPLEX MIQP** column is an independent check of the same z_AU, not part of SOP. At every point all of them agree to within 10⁻⁶.

| | ρ/ρ* | upstream `cumulative_dp` | upstream `joint_min` | grouped DP (adapted from upstream) | **check:** CPLEX MIQP | % of gap closed |
|---|---|---|---|---|---|---|
| ex5x1 | 0.1 | 530,174.18 | 530,174.18 | 530,174.18 | 530,174.18 | 39.2 |
| | 0.25 | 540,466.35 | 540,466.35 | 540,466.35 | 540,466.35 | 63.4 |
| | 0.5 | 551,089.29 | 551,089.29 | 551,089.29 | 551,089.29 | 88.4 |
| | 1.0 | 556,000 | 556,000 | 556,000 | 556,000 | 100 |
| ex5x2 | 0.1 | 1,162,443.42 | 1,162,443.42 | 1,162,443.42 | 1,162,443.42 | 84.8 |
| | 0.25 | 1,194,000 | 1,194,000 | 1,194,000 | 1,194,000 | 100 |

**Other methods (valid lower bounds):**
- Classical LR at the LP duals equals z_LP.
- 300 Polyak subgradient steps stay below z_LP: 445,163 (×1) and 920,310 (×2).

**ρ_min/ρ\*** (bisection with upstream `cumulative_dp`):
- ×1: **0.616**. ρ_min = 26,156, which matches the manuscript's 26,157.
- ×2: **0.166**.

**Runtime:** about 0.7 s per `cumulative_dp` call. The whole per-instance run, including every time-capped method, takes about 1 min, with a peak of about 140 MB.

**Two certificates, kept separate** (`run_e2_minimizers.py` evaluates all 23,040 plans with upstream `al_value`):

| | LB = UB optimality proof | every augmented minimizer has r = 0 |
|---|---|---|
| ex5x1 | for every ρ ≥ ρ_min = 0.616ρ* (bisection) | at 1.0ρ* and 1.01ρ*: one minimizer, the feasible optimum (next-best plans 572,335 and 572,760) |
| ex5x2 | for every ρ ≥ ρ_min = 0.166ρ* | at 1.0ρ* and 1.01ρ*: one minimizer, the optimum (next-best plan 1,258,000) |

Prop. 2 guarantees zero-residual minimizers only for ρ > ρ*. At exactly ρ*, Example 5 also has them, but in Milestone 1 (case04g) an infeasible plan tied at ρ*.

**Merged states give a valid but weaker LB:**
- width 4: 554,346.15 at 1.0ρ*, 96.1% of the gap;
- merging the forcing rows: at most 38.4% (529,843.41);
- one cell per stage: z_LP.

**Formulation study (`run_e2_relax.py`, `run_e2_samerho.py`; `logs/e2_relax.md`):**
- Aggregating the forcing rows weakens the LP: 455,702 instead of 513,508.
- C2 inside the yard columns and C2 as coupling rows give the same LP and z_AU on Example 5.
- Dropping C3, C2 or C5 does not change z_LP or z_IP of Example 5 ×1, because none of them binds. These variants are a different integer problem and are listed separately.

## 7. The manuscript's §6 tree

Upstream `core.tree` branches on `row_layers()`. A layer is an equality coupling row with right-hand side 1 ("which subunit serves row r"). Blocking written in this form has **no** equality rows, so `row_layers()` is empty, and `core.tree` falls back to `core.exact` at the root. The tree is therefore not a route to z_AU for blocking.

## 8. Scalability of the cumulative-state DP (honest limits)

**The mechanism**, which holds for any blocking instance in this form:
- There is one forcing row per (flow, block). Each touches exactly one flow and the one yard that builds the block.
- `cumulative_dp` keeps every row in its state until the last stage. A row stays even after both subunits that touch it have been placed: **settled rows never leave the state**.
- So no order of the subunits lets two partial plans that differ on a forcing row merge. The number of states grows like the product of the choices on those rows. On Example 5 that is all 23,040 plans.
- Grouping trades one explosion for another. Groups that keep a flow with its yard make the inner menus grow; groups that split them make the outer DP grow.
- Merged-state DPs stay exact only if the forcing rows stay exact, so they inherit the same growth.

**On a larger internal network:**
- the full `cumulative_dp`, the grouped DP (three groupings), the merged-state DP with exact forcing rows, and a partial-quadratic bound all failed to finish within their time or state caps;
- `joint_min` timed out, and its values were reported as NOT a bound;
- the augmented minimum there was available only from the CPLEX MIQP value check, not from the SOP kernel.

The network's data and numbers are internal. `docs/research_notes.md` describes a candidate exact fix that settles a row once its last subunit is placed; it is not implemented here and the kernel is unchanged.

## 9. Reproduce

    pip install -r requirements.txt
    git submodule update --init
    python experiments/E2_blocking/run_e2.py              # ex5x1, ex5x2: every method (about 2 min; CPLEX optional)
    python experiments/E2_blocking/run_e2_rhomin.py       # rho_min bisection
    python experiments/E2_blocking/run_e2_minimizers.py   # certificate census (23,040 plans per instance)
    python experiments/E2_blocking/run_e2_relax.py        # formulation study
    python experiments/E2_blocking/run_e2_samerho.py
    python experiments/E2_blocking/make_report.py         # logs/e2_results.csv, e2_tables.md, e2_curves.csv, e2_relax.md
    python experiments/E2_blocking/plot_e2.py             # logs/fig_*.png

Without CPLEX (`CPLEX_BIN` unset), the CPLEX rows say "skipped" and every other number is unchanged.

## 10. Limitations

- Example 5 is small: 23,040 plans. On it, every method agrees and the SOP kernel finishes in under a second.
- The DP scalability limit in Section 8 is structural. A larger network needs either a different exact DP or a decomposition.
- No speed comparison with MILP solvers is made. HiGHS solves Example 5 in well under a second.
