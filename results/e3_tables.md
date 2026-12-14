### I1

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

### I2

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

### Integration benefit (separate from SOP gap closing)

| | best sequential (feasible UB) | integrated optimum z_IP | integration benefit = (seq − z_IP)/seq | LP gap closed by SOP at 1.0ρ* |
|---|---|---|---|---|
| I1 | 709,400.00 | 709,400.00 | 0.00% | 100.0% |
| I2 | 84.00 | 54.00 | 35.71% | 100.0% |

Best sequential = the better of blocking-first and timetable-first (the single-move search of I2 is a different, integrated heuristic and is not counted as sequential).

### I2: the full cumulative joint state, stage by stage

Order block A, block B, section s; state = the load of the request row R2:s (μ = 3). States per stage: [2, 4, 57] (upstream cumulative_dp on prefix problems: [2, 4, 57]).

- after block A: R2 = 0 (cost 48: A:alt); R2 = 16 (cost 0: A:main)
- after block B: R2 = 0 (cost 84: A:alt, B:alt); R2 = 12 (cost 48: A:alt, B:main); R2 = 16 (cost 36: A:main, B:alt); R2 = 28 (cost 0: A:main, B:main)
- after section s: 57 states, R2 = -28, -27, -26, -25, -24, -23, -22, -21, -20, -19, -18, -17, -16, -15, -14, -13, -12, -11, -10, -9, -8, -7, -6, -5, -4, -3, -2, -1, 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28
- final charge at 0.5ρ*: min over states of cost + row_term(R2) = 53.875 (upstream cumulative_dp = 53.875), reached at R2 = 1 (A:alt, B:main, s:N=11, cost 50.75, infeasible)
- final charge at 1.0ρ*: min over states of cost + row_term(R2) = 54 (upstream cumulative_dp = 54), reached at R2 = 0 (A:alt, B:main, s:N=12, cost 54, feasible); R2 = 1 (A:alt, B:main, s:N=11, cost 50.75, infeasible)

### I1: grouped two-level DP, stage by stage (at ρ*)

25 cross-group rows stay in the outer state; every other row is settled (charged) when its group's menu is built.

| group | inner states after each subunit | rows settled inside | menu size | outer states after the group |
|---|---|---|---|---|
| yard a + 6 | yard a: 8, kab: 16, kac: 96, kad: 1,728, train ab: 5,184, train ac: 15,552, train ad: 46,656 | 31 | 360 | 360 |
| yard b + 4 | yard b: 4, kbc: 8, kbd: 48, train bc: 144, train bd: 432 | 13 | 288 | 101,952 |
| yard c + 2 | yard c: 2, kcd: 4, train cd: 12 | 2 | 12 | 1,192,608 |

z_AU at ρ* = 709,400.00 (e2_lib.grouped_dp: 709,400.00).
