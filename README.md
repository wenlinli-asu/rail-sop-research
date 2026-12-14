# rail-sop-research

Second-order pricing (SOP) and cumulative joint-state optimization for rail blocking, train timetabling and
integrated railway optimization. It reuses the SOP framework of Prof. Xuesong Simon Zhou unchanged, through pinned git
submodules.

| Release | Experiment | Status |
|---|---|---|
| `v0.1.0-milestone1` | E0 reproduction of Prof. Zhou's examples; **E1 Train Timetabling** | done |
| `v0.2.0-milestone2` | **E2 Rail Blocking** (Example 5, public part; see [E2](#e2-rail-blocking-milestone-2)) | done (this release) |

## Research questions (Milestone 1)

| Research question | Milestone 1 result |
|---|---|
| Can we reuse the original SOP framework? | **Yes.** Upstream `sop/core.py` (`Column`, `Problem`, `dw_lp`, `lagrangian`, `cumulative_dp`, `joint_min`, `exact`, `row_term`, `al_value`) is called unchanged from a submodule pinned at `72a2e4a`. It is byte-identical to the V8.10.1 package. No SOP kernel and no joint-state DP were rewritten. |
| Can our existing cell model support cumulative joint states? | **Yes, on two trains and three cells.** A train schedule is a column, and every cell-minute is a capacity row. Upstream `cumulative_dp` builds the joint state train by train: 27,379 states on case04g. Larger instances have not been tried. |
| Can SOP improve the LP lower bound? | **Yes, on case04g: 30 → 31.** At the LP duals the bound is 30, 30.1, 30.25, 30.5, 31 at ρ/ρ* = 0, 0.1, 0.25, 0.5, 1.0. The classical LR at the same duals stays at 30. case04 has no LP gap (38 = 38), so there is nothing to improve. |
| Can SOP close the integrality gap? | **Yes, 100% at ρ = ρ*.** At 1.0ρ* the bound equals the verified optimum, which is an LB = UB optimality proof. From 1.01ρ* every augmented minimizer also has zero residual. Section A1 below confirms the bounds on the full column pool. |
| Can we independently verify the optimum? | **Yes.** z_IP = 31 comes from six methods: the HiGHS path MILP, the CPLEX path MILP (optional), a compact big-M MILP that needs no column pool, upstream `exact`, enumeration of all 27,225 pairs, and the joint order DP of our earlier prototype (legacy tier). All agree. |
| Is SOP computationally superior? | **Not established, and not claimed.** On these instances the compact MILP solves in 0.01 s and CPLEX in 0.6 s. The SOP minimization takes about 1.5 s (`cumulative_dp`, 27,379 states). These instances show mathematical correctness and gap closing only. |

## How SOP closes the gap: the mechanism on case04g

**Instance.** Trains A and B run the same direction over cells 1-2-3, both released at 0, with headway H = 3 min.
- A runs 3, 5 and 5 min in the three cells; B runs 5, 2 and 3 min.
- A train may wait at a station between cells. While it waits it holds no cell.
- Objective: **total travel time** Σ_k (completion_k − release_k).

**DEGH formulation (manuscript V8.10, eq. 4.1) as used for timetabling.**
- **D:** each train picks exactly one column, i.e. one chain schedule `s = (start in cell 1, cell 2, cell 3)`.
- **E:** none.
- **G:** none.
- **H:** one capacity row per cell-minute (r, t): Σ_k Σ_{p ∋ (r,t)} x_pk ≤ 1. A column occupies (r, t) for t in [s_r, s_r + d_r + H), the protected interval of the headway rule e₁ + H ≤ s₂.
- **Cost:** a column's cost is the train's travel time.
- **Pool X_UB:** every schedule with own delay ≤ 8 = UB − Σ free run. This gives 330 columns and 49 cell-minute rows, and keeps every plan of cost ≤ UB (section A1).

**Why the LP is fractional (z_LP = 30).** The LP takes two half-plans per train:
- A: (0,3,8) at weight ½ and (8,11,16) at weight ½;
- B: (0,5,7) at weight ½ and (6,11,13) at weight ½.

The conflicting half-plans never fill a cell-minute beyond ½ + ½ = 1, and the cost is (13+21)/2 + (10+16)/2 = 30.

The LP duals price three cell-minute rows: cell 2 minute 9 (μ = 6), cell 3 minute 12 (μ = 1) and cell 3 minute 15 (μ = 1). Σμ = 8. The left panel of the figure below shows this solution. (`experiments/E1_timetabling/explain_case04g.py` prints it.)

**Worked joint-state transition (upstream `cumulative_dp`).** The state is the vector n of cell-minute loads after
the trains chosen so far. Its stages are the trains, A then B.
1. **Choose A = (7,10,15).** A occupies cell 1 at minutes [7,13), cell 2 at [10,18) and cell 3 at [15,23), including the headway. The state becomes n = 1 on those 22 rows.
2. **Add B = (0,5,7).** B adds cell 1 [0,8), cell 2 [5,10) and cell 3 [7,13). Now n(cell 1, minute 7) = 2 and every other row is ≤ 1.
3. **Final charge.** Each row pays `row_term(n, 1, μ, ρ)` = min over integer slack s ≥ 0 of μ r + (ρ_code/2) r², with r = n + s − 1. That row has μ = 0, so the plan pays c'x + ρ_paper · 1² = 30 + ρ_paper.

The classical Lagrangian (ρ = 0) prices that row at 0, so it cannot see this one-minute overlap: the plan costs 30 < 31 and the bound stays at 30. SOP charges the overlap ρ_paper · r²:
- The best infeasible plan costs 30 + ρ_paper.
- The best feasible plan (B first and A waits 8 min, A = (8,11,16), cost 31) is worth 31 − 1 + ρ_paper while ρ_paper < 1. It earns a slack credit of −μ on the idle priced row cell 3 minute 15, and that credit disappears once ρ_paper ≥ μ = 1.
- So z_AU = 30 + ρ_paper up to ρ*_paper = (z_IP − L(μ))/δ² = (31 − 30)/1 = 1, and 31 from there on.

That is why the gap-closing curve is exactly the straight line ρ/ρ* on this instance: the cheapest infeasible plan violates exactly one row by exactly one unit.

![space-time diagram](results/figures/e1_space_time_case04g.png)

## Results

All numbers are total travel time in minutes. `% closed` = (bound − z_LP)/(z_IP − z_LP). "N/A" means there is no gap.

| Instance | z_LP | z_IP | SOP bound at ρ* | % LP gap closed by SOP | Notes |
|---|---|---|---|---|---|
| case04 (A, B: 5-5-5, same direction) | 38 | 38 | 38 | N/A | no gap; ρ* = 0 |
| case04g (A 3-5-5, B 5-2-3) | 30 | 31 | 31 | **100%** | ρ*_paper = 1 |
| case04o (opposing directions, 5-5-5) | 38 | 38 | 38 | N/A | A4: no gap, reported as is |
| case04og (opposing, sensitivity variant: A 3-2-2, B 2-2-2) | 18.5 | 19 | 19 | **100%** | ρ*_paper = 0.5 |

**case04g: LP / MILP / LR / SOP comparison** (from `experiments/E1_timetabling/logs/e1_table.md`):

| Method | Value | Label | % gap closed |
|---|---|---|---|
| LP, upstream `dw_lp` and HiGHS (X_ref, 10,912 columns) | 30 | valid LB | 0 |
| Path MILP, HiGHS / CPLEX 22.2 (optional) (X_ref) | 31 | feasible UB + optimality proof | — |
| Compact big-M MILP, HiGHS (no column pool) | 31 | feasible UB + optimality proof | — |
| Upstream `exact` B&B (X_UB, 27,227 nodes); enumeration of all 27,225 pairs | 31 | optimal | — |
| Classical LR: upstream `lagrangian` at the LP duals | 30 | valid LB | 0 |
| Classical LR: upstream `lagrangian` + subgradient, 300 iterations | 29.04 | valid LB | below z_LP |
| [legacy] LR of our earlier prototype, 300 iterations | 24.66 | valid LB (not reproducible from this repo) | below z_LP |
| SOP, upstream `cumulative_dp`, ρ/ρ* = 0 / 0.1 / 0.25 / 0.5 | 30 / 30.1 / 30.25 / 30.5 | valid LB | 0 / 10 / 25 / 50 |
| SOP, upstream `cumulative_dp`, ρ/ρ* = 1.0 / 1.01 | 31 / 31 | valid LB = z_IP (LB = UB proof) | 100 |
| SOP, upstream `joint_min` (B&B, since 49 rows > 12) | same values at every ρ | valid LB | same |

The old prototype's 24.66 uses the same relaxation and the same objective. Its gap from 30 is a step-size problem: taking the LP duals gives 30. Only 30 → 31 is what SOP adds. The `[legacy]` row needs our earlier private code and is skipped in a clean clone.

![gap closing](results/figures/e1_gap_closing.png)

All numbers with their labels are in `results/e1_results.csv` (valid LB / feasible UB / optimality proof / NOT a bound).

### Two kinds of certificate (A2)

Two things are reported separately (`experiments/E1_timetabling/run_a2_minimizers.py`, which enumerates every augmented minimizer):

| case04g | LB = UB optimality proof | all augmented minimizers have r = 0 |
|---|---|---|
| SOP at 0, 0.1, 0.25, 0.5 ρ* | no | no |
| SOP at 1.0ρ* | **yes** (31 = 31) | **no**: two minimizers tie, the optimal timetable and the infeasible A = (7,10,15), B = (0,5,7) |
| SOP at 1.01ρ* | **yes** | **yes** (Prop. 2: ρ > ρ*) |

Upstream `Problem.residual` picks the best integer slack. When μ = k·ρ_code/2, two slacks tie and a feasible plan can be reported with r = −1. A zero residual reported upstream is therefore always right, but a nonzero one does not rule out a feasible minimizer. Here minimizers are classified directly: feasible with value = cost, or infeasible.

### The restricted pool preserves the augmented minimum (A1)

X_UB keeps only plans of cost ≤ UB. At finite ρ a dropped expensive column could in principle give a lower augmented value. `run_a1_fullpool.py` checks this three ways:
- It enumerates all 29.8 million pairs of the pool X_ref (own delay ≤ 30, 10,912 columns) exactly.
- It bounds every plan with a longer delay by a screening bound. With S = Σ_i min(μ_i b_i, μ_i²/(2ρ_code)), any plan that uses a column of delay ≥ 31 has augmented value ≥ 23 + 31 − S ≥ 46.
- The full-pool value therefore equals the X_UB value at every ρ/ρ*:

| ρ/ρ* | 0 | 0.1 | 0.25 | 0.5 | 1.0 | 1.01 |
|---|---|---|---|---|---|---|
| z_AU on X_UB | 30 | 30.1 | 30.25 | 30.5 | 31 | 31 |
| z_AU on the full pool | 30 | 30.1 | 30.25 | 30.5 | 31 | 31 |
| tail screening bound (two μ choices) | 46 / 46 | 46 / 46 | 46 / 46 | 47 / 47.5 | 47.5 / 48.25 | 47.5 / 48.26 |

**No number changed.** This is a property of this instance (Σμ = 8 while a tail column costs at least 15 more than UB), not a general result. Upstream `joint_min` on X_ref timed out at 120 s per point, so it was used only as a cross-check (its incumbents matched) and is never reported as a bound.

### Penalty convention

- Manuscript (eq. 2.5): z_AU = min c'x + μ'r + ρ_paper‖r‖².
- Code (`sop/core.py`, `row_term`): ρ_code/2 · r². So **ρ_code = 2 ρ_paper**, converted once in `experiments/sop_lib.py:to_code`.
- Threshold: ρ*_paper = (z_IP − L(μ))/δ², with δ = 1 for integer data. All grids are stated as ρ/ρ*.

## E2: Rail Blocking (Milestone 2)

Full report: [`docs/milestone2_report.md`](docs/milestone2_report.md). Code and logs: `experiments/E2_blocking/`.

**Benchmark.** Prof. Zhou's four-yard Example 5 at demand ×1 and ×2. It is imported unchanged from upstream `sop/apps/blocking4.py`, not copied.

**DEGH form.**
- **D:** car flows (block chains) and yards (formation plans, with track capacity inside the yard columns).
- **E:** none.
- **G:** forcing rows "flow uses block b − yard builds b ≤ 0", and minimum-volume rows.
- **H:** handling capacity at yard b and segment capacity on b–c.

**Results** (SOP values from the upstream kernel, `cumulative_dp` / `joint_min`; the CPLEX MIQP column is an independent check of z_AU, not the SOP kernel):

| | z_LP | z_IP | LR at LP duals | SOP 0.1ρ* | SOP 0.5ρ* | SOP 1.0ρ* | ρ_min/ρ* | CPLEX MIQP check |
|---|---|---|---|---|---|---|---|---|
| Example 5 ×1 | 513,508.24 | 556,000 | 513,508.24 | 530,174.18 (39.2%) | 551,089.29 (88.4%) | 556,000 (100%) | 0.616 | equal at every point |
| Example 5 ×2 | 986,842.11 | 1,194,000 | 986,842.11 | 1,162,443.42 (84.8%) | 1,194,000 (100%) | 1,194,000 | 0.166 | equal at every point |

**Certificates:**
- z_IP is proven by HiGHS, CPLEX and upstream `exact`.
- LB = UB holds from ρ_min on.
- Enumerating all 23,040 plans shows a single augmented minimizer at 1.0ρ* and at 1.01ρ*, and it is the feasible optimum (r = 0).

**Joint state.**
- Upstream `cumulative_dp` has 2, 6, 30, 60, 180, 360, 2,880, 11,520, 23,040 states per stage, 38,079 in all. The last stage holds every one of the 23,040 joint plans: no state ever merges.
- Mechanism: every forcing row touches one flow and one yard, and a settled row never leaves the state.
- The manuscript's §6 tree needs equality rows with right-hand side 1, and blocking has none.
- On a larger internal network the full DP and the grouped DP did not finish. That network's data are not part of this repository; see the report, §8.

![E2 gap closing](experiments/E2_blocking/logs/fig_gap_closing.png)

## E0: reproduction of Prof. Zhou's examples

`experiments/E0_reproduction/run_e0.py` runs the upstream examples through the unchanged upstream core:

| Example | This run | Manuscript / repo record |
|---|---|---|
| `single_track` (3 stations, 4 trains) | z_LP = z_IP = 22 | 22 |
| `periodic`, node-based | z_LP 1, z_IP 2, ρ* = 1; 10 / 25 / 50 / 100% at 0.1 / 0.25 / 0.5 / 1.0 ρ*; 1,111 DP states | Table 6, V3 checks: same |
| `periodic`, path-based | z_LP = z_IP = 2; 286 states | same |
| `blocking4` (Example 5), normal demand | z_LP 513,508.24, z_IP 556,000, ρ* 42,491.76; 39.2% at 0.1ρ*, 88.4% at 0.5ρ* | Table 6: same |
| `blocking4`, double demand | z_LP 986,842.1, z_IP 1,194,000; 84.8% at 0.1ρ* | Table 6: same |
| `experiments/cumstate_ex5.py` (upstream, run as is) | 38,079 states including the empty start | 38,078 (same count without the empty start) |
| VRPTW R112, 25 customers, no cuts (`sop-vrptw-routeopt`) | 191 routes, 746 labels; DP 106 nodes; optimum 393 with 4 vehicles | `logs/nocut_n25/R112_*`: identical except timings |

The VRPTW tools are compiled from the submodule's C++ sources into `experiments/E0_reproduction/vrptw/bin/`, which is git-ignored. The submodule itself is not touched.

## Experiments and reproducibility tiers

| Experiment | Command | Tier | Clean-clone test |
|---|---|---|---|
| Tests | `python -m pytest -q tests` | standalone | see the clean-clone report of each release |
| E0: Prof. Zhou's Python examples | `python experiments/E0_reproduction/run_e0.py` | standalone | **passed** (3.5 min) |
| E0: upstream `cumstate_ex5.py` (38,079 states) | `(cd upstream/second-order-pricing/experiments && python -I -B cumstate_ex5.py)` | standalone | **passed** (0 s) |
| E0: VRPTW R112, n = 25 | `bash experiments/E0_reproduction/vrptw/run_r112_macos.sh 25 R112` | standalone (needs a C++17 compiler) | **passed** (3 s) |
| E1: case04, case04g, every method | `python experiments/E1_timetabling/run_e1.py` | standalone; CPLEX row optional; `[legacy]` rows need private code | **passed** (3.5 min) |
| E1: orders (A first / B first) | `python experiments/E1_timetabling/run_e1_orders.py` | standalone | **passed** (7 s) |
| A4: opposing case04o, case04og | `python experiments/E1_timetabling/run_e1_opposing.py` | standalone; as E1 | **passed** (96 s) |
| A2: classify every augmented minimizer | `python experiments/E1_timetabling/run_a2_minimizers.py` | standalone | **passed** (3 s) |
| LP solution and penalty mechanism | `python experiments/E1_timetabling/explain_case04g.py` | standalone | **passed** (11 s) |
| results CSV and figures | `python experiments/E1_timetabling/make_results.py` | standalone (matplotlib) | **passed** (3 s) |
| A1: restricted vs full pool | `python experiments/E1_timetabling/run_a1_fullpool.py` | standalone (`joint_min` cross-check takes most of the time) | **passed** (25.1 min) |
| CPLEX cross-checks | set `CPLEX_BIN=/path/to/cplex` before E1 / A4 | optional solver | not run (CPLEX absent in the test); the committed logs include it |
| E2: Example 5 ×1, ×2, every method | `python experiments/E2_blocking/run_e2.py` | standalone; CPLEX rows optional | see below |
| E2: ρ_min, minimizer census, formulation study | `run_e2_rhomin.py`, `run_e2_minimizers.py`, `run_e2_relax.py`, `run_e2_samerho.py` | standalone | see below |
| E2: tables and figures | `make_report.py`, `plot_e2.py`, `condense.py` | standalone (matplotlib) | see below |
| Old prototype LR (24.66), old joint order DP | set `RAIL_LEGACY_IDP=/path/to/prototype/idp` before E1 / A4 | **legacy: not reproducible from this repository** | skipped cleanly (rows say "skipped: legacy code absent") |

"Passed" means the command exited 0 in a fresh clone (`git clone` + `git submodule update --init`, new venv with `requirements.txt`, no CPLEX, no legacy code) and its numbers equal the committed logs.

## Reproduction

```bash
git clone --recurse-submodules https://github.com/wenlinli-asu/rail-sop-research.git   # private: needs access
cd rail-sop-research
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
export PYTHONDONTWRITEBYTECODE=1        # keeps __pycache__ out of the upstream submodules (-I ignores it, hence -B below)
python -m pytest -q tests
python experiments/E0_reproduction/run_e0.py
(cd upstream/second-order-pricing/experiments && python -I -B cumstate_ex5.py)
bash experiments/E0_reproduction/vrptw/run_r112_macos.sh 25 R112
python experiments/E1_timetabling/run_e1.py
python experiments/E1_timetabling/run_e1_orders.py
python experiments/E1_timetabling/run_e1_opposing.py
python experiments/E1_timetabling/run_a2_minimizers.py
python experiments/E1_timetabling/explain_case04g.py
python experiments/E1_timetabling/make_results.py
python experiments/E1_timetabling/run_a1_fullpool.py   # about 30 min
python experiments/E2_blocking/run_e2.py                # Example 5 x1, x2 (about 2 min)
python experiments/E2_blocking/run_e2_rhomin.py
python experiments/E2_blocking/run_e2_minimizers.py
python experiments/E2_blocking/run_e2_relax.py
python experiments/E2_blocking/run_e2_samerho.py
python experiments/E2_blocking/make_report.py
python experiments/E2_blocking/plot_e2.py
```

Runners overwrite their own files under `experiments/*/logs/` and `results/`. The default solver is HiGHS (`highspy`, and `scipy.optimize.linprog` inside the upstream core); CPLEX is used only if `CPLEX_BIN` is set. Gurobi is not used.

Tested with Python 3.12.4 on macOS (Apple silicon), numpy 2.5.5, scipy 1.18.1, highspy 1.16.1, matplotlib 3.11.2, pytest 9.2.0, Apple clang (C++17).

## Repository layout

```
rail-sop-research/
├── README.md
├── requirements.txt
├── .gitmodules                      upstream submodules (pinned)
├── upstream/
│   ├── SHAS.md                      pinned commits, licences, comparison with V8.10.1
│   ├── second-order-pricing/        submodule @ 72a2e4a (Prof. Zhou, Python SOP framework)
│   └── sop-vrptw-routeopt/          submodule @ e427665 (Prof. Zhou, C++ VRPTW, GPL-3.0)
├── adapters/
│   ├── instance.py                  JSON instance reader (new)
│   └── timetabling.py               cell timetabling -> upstream Column / Problem (new)
├── benchmarks/timetabling/
│   ├── README.md                    provenance
│   └── case04_two_trains_three_resources.json
├── experiments/
│   ├── sop_lib.py                   rho convention, one SOP point, timeout = not a bound
│   ├── milp.py                      path MILP/LP (HiGHS), optional CPLEX CLI, compact big-M MILP
│   ├── E0_reproduction/
│   │   ├── run_e0.py                upstream examples through the upstream core
│   │   ├── vrptw/run_r112_macos.sh  builds and runs the upstream VRPTW tools (R112, n = 25)
│   │   └── logs/
│   ├── E1_timetabling/
│   │   ├── run_e1.py                case04, case04g: every method
│   │   ├── run_e1_orders.py         A-first / B-first schedules
│   │   ├── run_e1_opposing.py       A4: case04o, case04og
│   │   ├── run_a1_fullpool.py       A1: restricted pool vs full pool
│   │   ├── run_a2_minimizers.py     A2: classify every augmented minimizer
│   │   ├── explain_case04g.py       LP solution, priced rows, penalty mechanism
│   │   ├── make_results.py          results/*.csv and figures
│   │   └── logs/                    raw logs (small)
│   └── E2_blocking/
│       ├── e2_lib.py                grouped / merged-state DP (adapted from upstream scripts), stage counts, MIQP check
│       ├── run_e2.py                Example 5 x1, x2: every method
│       ├── run_e2_rhomin.py         rho_min bisection
│       ├── run_e2_minimizers.py     every augmented minimizer at 1.0 / 1.01 rho*
│       ├── run_e2_relax.py, run_e2_samerho.py   formulation study
│       ├── make_report.py, plot_e2.py, condense.py
│       └── logs/                    json, csv, md tables, figures
├── results/
│   ├── e1_results.csv               every number with its label
│   ├── a1_full_pool.csv
│   └── figures/                     e1_gap_closing.png, e1_space_time_case04g.png
├── tests/test_milestone1.py, test_milestone2.py
└── docs/
    ├── milestone1_report.md         English technical report (E1)
    ├── milestone2_report.md         English technical report (E2, Example 5)
    └── 说明.md                      working notes (Chinese), sections 0-7
```

## Provenance

| Part | Origin |
|---|---|
| `upstream/second-order-pricing`, `upstream/sop-vrptw-routeopt` | **Prof. Zhou's code**, git submodules pinned to the commits in `upstream/SHAS.md`. Not modified, not copied. |
| `adapters/timetabling.py` | **New adapter code**: cell timetabling → upstream `Column`/`Problem`. The physical rules (fixed chain, waiting off the cell, headway as protected interval, travel-time cost) follow our earlier private prototype. |
| `adapters/instance.py` | **New code**: a small reader for the prototype's JSON instance format. No prototype code is copied. |
| `benchmarks/timetabling/case04_two_trains_three_resources.json` | **Our earlier code's benchmark input**, copied unchanged (see the README in that folder). |
| `experiments/sop_lib.py`, `milp.py`, `E0_reproduction/*`, `E1_timetabling/*`, `tests/` | **New code** (runners, MILP checks, audits, figures). They call the upstream kernel and never reimplement it. |
| `experiments/E2_blocking/*` | **New code.** `e2_lib.grouped_dp` and `merged_dp` are upstream `experiments/grouped_dp_ex5.py` and `agg_ex5.py` turned into functions (logic unchanged, Example 5 globals made parameters). The benchmark is upstream `sop/apps/blocking4.py`, imported unchanged. `e2_lib.load_internal()` is an optional hook for local, unpublished benchmarks and returns None in this repository. |
| `[legacy]` rows in `run_e1.py` | **Our earlier private code**, imported read-only only when `RAIL_LEGACY_IDP` is set. Not in this repository. |
| `docs/说明.md` | Working notes in Chinese (Milestone 1 audit, sections 0-7). |
| `docs/milestone1_report.md` | English technical report. |

## Roadmap

| Tag | Content | Status |
|---|---|---|
| `v0.1.0-milestone1` | E1 Train Timetabling + SOP | **Done** |
| `v0.2.0-milestone2` | E2 Rail Blocking (Example 5) | **Done** |
| `v0.3.0-milestone3` | E3 Integrated Blocking and Timetabling | Planned |
| `v0.4.0` | Zones, grouping and state merging | Planned |

## Limitations

- **Scale.** The instances are tiny (two trains, three cells). They show that the upstream framework applies unchanged, that the bounds are valid and that SOP closes the gap. They do **not** show that SOP is faster than a MILP solver; on these instances it is not.
- **Constructed gaps.** case04 has no LP gap. case04g and case04og were built to have one (a sensitivity variant is labelled as such). A random search of 400 opposing instances found a gap in 17 of them.
- **Restricted pool.** The full-pool check (A1) is done for case04g only. Larger instances need the same check, or a minimization over the full pool.
- **Joint state.** `cumulative_dp` has no state cap. Its state count grows with the product of the trains' column counts and does not depend on (μ, ρ).
- **Legacy tier.** The 24.66 LR and the old joint order DP need our earlier private code and cannot be reproduced from this repository.
- **E2 scale.** Example 5 has 23,040 joint plans. The cumulative-state DP keeps settled rows in its state, so it does not scale to larger blocking networks as is (report §8).
- **Licence.** No licence has been chosen for this repository yet. The upstream submodules keep their own licences: second-order-pricing is marked MIT / CC BY 4.0 "placeholder, to be confirmed by the author", and sop-vrptw-routeopt is GPL-3.0.
