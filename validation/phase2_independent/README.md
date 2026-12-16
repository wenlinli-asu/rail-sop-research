# Phase 2: independent validation of meet10

**16 December 2026 · branch `validation/phase2-independent` · audits Phase 1 commit `87bf602` · [Derivations](DERIVATIONS.md) · [Discrepancies](DISCREPANCIES.md)**

**Verdict.** Every Phase 1 number is correct: path LP 20, integer optimum 30, augmented bound 20 + 10 min(ρ, 1). No error was found in its proofs. Three of its readings need narrowing:

1. **meet10 does not show a contribution of second-order pricing over ordinary linear strengthening.** Two clique cuts raise the LP from 20 to 30. At the 60-minute horizon, deleting paths that conflict with every path of the other train is already enough.
2. **The exact penalty threshold ρ = 1 belongs to the chosen prices and the one-minute grid.** Other LP-optimal prices need up to ρ = 10. Prices that are not LP-optimal need only ρ = 0.5.
3. **The single waiting place at Y is not what the gap depends on in general.** In the Zhou and Zhong (2007) model, which has no track limit but an arrival headway g, the gap is min(g, 10) minutes.

All values are minutes of total arrival delay. ρ is the paper's penalty; the upstream code uses twice that number.

## 1. Independent solvers

The instance was rebuilt from the Phase 1 README and `cases.json`. The Phase 1 solver and checker code was not opened until these solvers had run. Only `compare_phase1.py` reads Phase 1 records or imports upstream code.

| Method | File | LP | IP | Also checked |
|---|---|---:|---:|---|
| Compact time-indexed MILP, HiGHS | `milp.py` | 20 | 30 | solver bound 30, 1 node |
| Same model, CPLEX 22.2 | `milp.py` | – | 30 | 0 branch-and-bound nodes |
| Joint-state DP over minutes | `dp.py` | – | 30 | 5,028 feasible schedules; 45,542 states in total |
| Enumeration of all 9,662,576 pairs | `enumerate_all.py` | – | 30 | 5,028 feasible schedules, 23 optimal |
| Full-column master LP, 7,227 columns | `master_lp.py` | 20 | – | primal and dual both exactly 20 in rational arithmetic |

The DP and the enumeration agree on the *number* of feasible schedules, not only on the optimum. The enumeration tests operating rules directly and then confirms that they match the 250 minute rows on every pair.

All 12 corridor cases agree with Phase 1 on inputs, column counts, LP and IP ([log](logs/compare_phase1.txt)). The DP was not run on `T5_menu` and `fixed_starts`, which need menu limits; the other methods cover them. T5 was rebuilt separately: LP 22, IP 22, one optimal schedule among 560 feasible ones ([log](logs/extras.txt)).

## 2. Mathematical audit

| Point | Finding |
|---|---|
| Post-exit or entry-to-entry headway | Decisive. A 10-minute clearance after exit means 20 minutes between starts. Read as 10 minutes entry to entry, LP = IP = 0. The gap is 0 at clearances 0, 1 and 2, then 2.5, 7 and 10 at clearances 5, 8 and 10. |
| Waiting capacity | Correct as defined. It limits *standing* trains, so Y has a second track on which nobody may stop. If either of two tracks may hold a train, the gap is 0 without an arrival headway. |
| Simultaneous arrivals and departures | Half-open intervals allow them. This does not drive the result: all 23 optima have opposing arrivals at least 10 minutes apart. |
| Path universe | Complete on the minute grid: 5,456 and 1,771 paths, from an independent generator. |
| Integer slack | Handled correctly. The best slack can leave r = −1 on an unused priced row; the audit includes this case. |
| Paper ρ and code ρ | Factor 2 confirmed on 900 random selections against the unmodified upstream `al_value` (largest difference 2·10⁻¹⁴). Passing ρ = 1 directly as code ρ gives 25, not 30. |
| Bound over all binary selections | Confirmed exactly for every ρ ≥ 0, by reducing all pairs and slack choices to 828 integer lines. |
| Minimisers at ρ = 1 | 23 feasible and **672 infeasible** ones tie. At ρ = 1 the bound equals the optimum, but a returned minimiser is usually not a timetable. At ρ = 1.001 only the 23 feasible ones remain. |

### Alternative multipliers

| ρ | Phase 1 prices | Worst LP-optimal prices | Best of all prices μ ≥ 0 |
|---:|---:|---:|---:|
| 0.1 | 21 | 20.1 | 22 |
| 0.25 | 22.5 | 20.25 | 25 |
| 0.5 | 25 | 20.5 | 30 |
| 1 | 30 | 21 | 30 |
| 5 | 30 | 25 | 30 |
| 10 | 30 | 30 | 30 |

* The Phase 1 prices are the best possible among LP-optimal ones, and the worst found meets the general lower bound 20 + ρ. Both are proved in [Derivations §3](DERIVATIONS.md). The prices Phase 1's LP solver returned also reach 30 at ρ = 1.
* The best prices overall are not LP-optimal. At ρ = 0.5 they have a linear bound of only 5.5, yet an augmented bound of 30. Starting SOP from the LP dual is therefore not the best choice here. This column is numerical, with matching bounds to 10⁻⁶ and prices capped at 40.
* The threshold grows with the time step: ρ = 1, 2, 5, 10 on grids of 1, 2, 5, 10 minutes. LP and IP do not change.

## 3. Strengthened linear formulation

| Formulation of meet10 | Bound | Gap closed |
|---|---:|---:|
| Minute rows (Phase 1 LP) | 20 | 0% |
| + clique on the four documented columns only | 20 | 0% |
| + all asymmetric section cliques | 23⅓ | 33% |
| + general path cliques, 2 cuts | **30** | **100%** |
| Minute rows after deleting paths that conflict with every opposing path | **30** | **100%** |

* **The documented four-column clique removes only that witness.** Another optimal fractional solution of value 20 remains. This answers the question Phase 1 left open.
* **General cliques must close the gap for any two-train instance** whose rules are pairwise conflicts. The conflict graph is then perfect, so its cliques describe the integer hull ([Derivations §4](DERIVATIONS.md)). The argument does not extend to three or more trains.
* **The deletion result depends on the tight horizon.** At T = 60 it keeps 309 of 5,456 E paths and 69 of 1,771 W paths. It still closes the gap at T = 65 but does nothing at T = 70 or 80. General cliques still give 30 at T = 70, with 18 cuts.
* The bounds 23⅓ and 30 were re-verified in rational arithmetic over all paths.

SOP and cliques both reach 30 here. The instance cannot rank them.

## 4. Physical sensitivity

The reference is Zhou and Zhong (2007), constraints (5) and (6) and the appendix: segment headway h after exit, arrival headway g between trains entering the same station (Type I), and separation of opposing departures (Type II). They state that g is typically at least h. Their model has no station track limit.

| Station model, h = 10 | g = 0 | g = 5 | g = 10 | g = 20 |
|---|---:|---:|---:|---:|
| Phase 1: one waiting place | 20 / 30 | 20 / 30 | 20 / 30 | 20 / 30 |
| Zhou and Zhong: no track limit | 20 / 20 | 20 / 25 | 20 / 30 | 20 / 30 |
| Two tracks, either may hold a train | 20 / 20 | – | 20 / 30 | – |

Entries are LP / IP.

* **The gap survives every refinement with g ≥ 10.** Adding Type II separation as well changes nothing at 10 minutes. Opposing movements at the same end of a station are already separated by h.
* **In the 2007 model the gap is min(g, 10)**, proved in [Derivations §5](DERIVATIONS.md). With their case-study values h = 2 and g = 3, on this line, LP is 7 and IP is 8.
* **With one track per station** no meet is possible. The instance is infeasible at T = 60, and 30 at T = 70.
* **The horizon matters for controls, not for meet10.** LP 20 and IP 30 hold at T = 60, 70, 90 and 120. For W releases 11 to 19, however, the zero gap at T = 60 is a horizon effect: at T = 90 the gap is 9, 8, …, 1.

## 5. Limits of this audit

* Two trains, one corridor, integer minutes. No claim about larger systems or about solution time.
* No acceleration loss, train length, or speed differences.
* General cliques were not tested with three trains. `third_train` is infeasible at T = 60.
* An early version of the multiplier study ignored an "unbounded" solver status and reported wrong price ranges. The LP-optimal price set is in fact unbounded. The study was corrected and rerun, and every sampled price vector is now re-verified to give L = 20.
* Branch-and-price comparison and the integrated experiment were not started.

## 6. Reproduction

Python 3.12.4, NumPy 2.5.5, SciPy 1.18.1, highspy 1.16.1, networkx, pytest. CPLEX is optional, through `CPLEX_BIN`.

```bash
git submodule update --init upstream/second-order-pricing   # only for compare_phase1.py
cd validation/phase2_independent
python -B -m pytest -q -p no:cacheprovider test_phase2.py
for f in enumerate_all dp milp master_lp augmented cliques elimination sensitivity extras compare_phase1; do python -B $f.py; done
```

`augmented.py` takes several minutes; the others take seconds to a few minutes. Solver logs are in `logs/`, certificates in `certificates/`.
