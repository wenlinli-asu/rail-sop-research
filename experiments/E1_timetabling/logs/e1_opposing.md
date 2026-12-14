### case04o: [('A', 0, [(1, 5), (2, 5), (3, 5)]), ('B', 0, [(3, 5), (2, 5), (1, 5)])], H = 3
z_LP(X_ref) = 38, z_LP(X_UB) = 38, z_IP = 38, LP gap = 0 (0.00% of z_IP); rho*_paper = 0, rho*_code = 0; X_ref: delay <= 30, 10912 columns; X_UB: delay <= 8, 330 columns, 68 cell-minute rows.

| Method | LB | UB | % gap closed | s | states / nodes | status |
|---|---|---|---|---|---|---|
| LP (upstream dw_lp, X_ref) | 38 | — | — | 0.2265 | — | LB (LP) |
| LP (HiGHS, X_ref) | 38 | — | — | 0.05159 | — | LB (LP) |
| MILP path, HiGHS (X_ref) | 38 | 38 | — | 16.29 | 1 | Optimal |
| MILP path, CPLEX 22.2 CLI (X_ref) | 38 | 38 | — | 0.1636 | — | integer optimal solution |
| MILP compact big-M, HiGHS (no pool) | 38 | 38 | — | 0.007627 | — | Optimal |
| LR upstream lagrangian at LP duals (X_UB) | 38 | — | — | — | — | LB |
| LR upstream lagrangian + subgradient, 300 it | 38 | — | — | 0.3859 | — | LB |
| [legacy] LR our old idp_lab (300 it) | 30 | 48 | — | 0.1334 | — | LB; UB = priority rule |
| upstream exact (B&B, X_UB) | 38 | 38 | — | 0.4129 | 300 | optimal |
| enumeration, all 27225 pairs (X_UB) | 38 | 38 | — | 0.328 | 27225 | optimal |
| [legacy] our old global resource-order DP | 38 | 38 | — | 0.0001199 | 26 | optimal (order DP) |
| SOP cumulative_dp 0.0ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 1.015 | 23365 | valid LB; LB = UB optimality proof; returned minimizer r != 0 (see A2) |
| SOP joint_min 0.0ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 3.434 | 1127 | valid LB; LB = UB optimality proof; returned minimizer r != 0 (see A2) |
| SOP cumulative_dp 0.1ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 1.051 | 23365 | valid LB; LB = UB optimality proof; returned minimizer r != 0 (see A2) |
| SOP joint_min 0.1ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 3.445 | 1127 | valid LB; LB = UB optimality proof; returned minimizer r != 0 (see A2) |
| SOP cumulative_dp 0.25ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 0.9922 | 23365 | valid LB; LB = UB optimality proof; returned minimizer r != 0 (see A2) |
| SOP joint_min 0.25ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 3.541 | 1127 | valid LB; LB = UB optimality proof; returned minimizer r != 0 (see A2) |
| SOP cumulative_dp 0.5ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 0.9743 | 23365 | valid LB; LB = UB optimality proof; returned minimizer r != 0 (see A2) |
| SOP joint_min 0.5ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 3.219 | 1127 | valid LB; LB = UB optimality proof; returned minimizer r != 0 (see A2) |
| SOP cumulative_dp 1.0ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 0.9242 | 23365 | valid LB; LB = UB optimality proof; returned minimizer r != 0 (see A2) |
| SOP joint_min 1.0ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 3.205 | 1127 | valid LB; LB = UB optimality proof; returned minimizer r != 0 (see A2) |
| SOP cumulative_dp 1.01ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 0.9318 | 23365 | valid LB; LB = UB optimality proof; returned minimizer r != 0 (see A2) |
| SOP joint_min 1.01ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 3.193 | 1127 | valid LB; LB = UB optimality proof; returned minimizer r != 0 (see A2) |

Schedules by order (who enters cells 1, 2, 3 first), best of each order, from the enumeration of X_UB:
- AAB: total 38; A: cell 1 [0,5), cell 2 [5,10), cell 3 [10,15); B: cell 3 [0,5), cell 2 [13,18), cell 1 [18,23)
- ABB: total 38; A: cell 1 [0,5), cell 2 [13,18), cell 3 [18,23); B: cell 3 [0,5), cell 2 [5,10), cell 1 [10,15)


Full-pool check (mu = LP duals of the delay <= 30 pool, 10912 columns; z_LP = 38, L(mu) = 38, rho*_paper = 0):

| rho/rho* | rho_paper | rho_code | z_AU on X_ref | tail bound | z_AU full | minimizers (r = 0) |
|---|---|---|---|---|---|---|
| 0.0 | 0 | 0 | 38 | 53 | 38 | 625 (0) |
| 0.1 | 0 | 0 | 38 | 53 | 38 | 625 (0) |
| 0.25 | 0 | 0 | 38 | 53 | 38 | 625 (0) |
| 0.5 | 0 | 0 | 38 | 53 | 38 | 625 (0) |
| 1.0 | 0 | 0 | 38 | 53 | 38 | 625 (0) |
| 1.01 | 0 | 0 | 38 | 53 | 38 | 625 (0) |

### case04og: [('A', 0, [(1, 3), (2, 2), (3, 2)]), ('B', 0, [(3, 2), (2, 2), (1, 2)])], H = 3
z_LP(X_ref) = 18.5, z_LP(X_UB) = 18.5, z_IP = 19, LP gap = 0.5 (2.63% of z_IP); rho*_paper = 0.5, rho*_code = 1; X_ref: delay <= 30, 10912 columns; X_UB: delay <= 6, 168 columns, 43 cell-minute rows.

| Method | LB | UB | % gap closed | s | states / nodes | status |
|---|---|---|---|---|---|---|
| LP (upstream dw_lp, X_ref) | 18.5 | — | 0.0 | 0.1315 | — | LB (LP) |
| LP (HiGHS, X_ref) | 18.5 | — | 0.0 | 0.03432 | — | LB (LP) |
| MILP path, HiGHS (X_ref) | 19 | 19 | 100.0 | 20.19 | 1 | Optimal |
| MILP path, CPLEX 22.2 CLI (X_ref) | 19 | 19 | 100.0 | 0.1974 | — | integer optimal solution |
| MILP compact big-M, HiGHS (no pool) | 19 | 19 | 100.0 | 0.007982 | — | Optimal |
| LR upstream lagrangian at LP duals (X_UB) | 18.5 | — | 0.0 | — | — | LB |
| LR upstream lagrangian + subgradient, 300 it | 18.07 | — | -86.8 | 0.1367 | — | LB |
| [legacy] LR our old idp_lab (300 it) | 13 | 23 | -1100.0 | 0.07366 | — | LB; UB = priority rule |
| upstream exact (B&B, X_UB) | 19 | 19 | 100.0 | 0.07114 | 149 | optimal |
| enumeration, all 7056 pairs (X_UB) | 19 | 19 | 100.0 | 0.05765 | 7056 | optimal |
| [legacy] our old global resource-order DP | 19 | 19 | 100.0 | 9.918e-05 | 26 | optimal (order DP) |
| SOP cumulative_dp 0.0ρ* (ρ_paper=0, ρ_code=0) | 18.5 | — | 0.0 | 0.163 | 6300 | valid LB; returned minimizer r != 0 (see A2) |
| SOP joint_min 0.0ρ* (ρ_paper=0, ρ_code=0) | 18.5 | — | 0.0 | 0.5437 | 132 | valid LB; returned minimizer r != 0 (see A2) |
| SOP cumulative_dp 0.1ρ* (ρ_paper=0.05, ρ_code=0.1) | 18.55 | — | 10.0 | 0.3291 | 6300 | valid LB; returned minimizer r != 0 (see A2) |
| SOP joint_min 0.1ρ* (ρ_paper=0.05, ρ_code=0.1) | 18.55 | — | 10.0 | 0.6667 | 90 | valid LB; returned minimizer r != 0 (see A2) |
| SOP cumulative_dp 0.25ρ* (ρ_paper=0.125, ρ_code=0.25) | 18.62 | — | 25.0 | 0.3012 | 6300 | valid LB; returned minimizer r != 0 (see A2) |
| SOP joint_min 0.25ρ* (ρ_paper=0.125, ρ_code=0.25) | 18.62 | — | 25.0 | 0.6734 | 90 | valid LB; returned minimizer r != 0 (see A2) |
| SOP cumulative_dp 0.5ρ* (ρ_paper=0.25, ρ_code=0.5) | 18.75 | — | 50.0 | 0.3102 | 6300 | valid LB; returned minimizer r != 0 (see A2) |
| SOP joint_min 0.5ρ* (ρ_paper=0.25, ρ_code=0.5) | 18.75 | — | 50.0 | 0.6446 | 90 | valid LB; returned minimizer r != 0 (see A2) |
| SOP cumulative_dp 1.0ρ* (ρ_paper=0.5, ρ_code=1) | 19 | — | 100.0 | 0.3213 | 6300 | valid LB; LB = UB optimality proof; returned minimizer r = 0 |
| SOP joint_min 1.0ρ* (ρ_paper=0.5, ρ_code=1) | 19 | — | 100.0 | 0.647 | 93 | valid LB; LB = UB optimality proof; returned minimizer r = 0 |
| SOP cumulative_dp 1.01ρ* (ρ_paper=0.505, ρ_code=1.01) | 19 | — | 100.0 | 0.3246 | 6300 | valid LB; LB = UB optimality proof; returned minimizer r = 0 |
| SOP joint_min 1.01ρ* (ρ_paper=0.505, ρ_code=1.01) | 19 | — | 100.0 | 0.6614 | 93 | valid LB; LB = UB optimality proof; returned minimizer r = 0 |

Schedules by order (who enters cells 1, 2, 3 first), best of each order, from the enumeration of X_UB:
- AAB: total 19; A: cell 1 [0,3), cell 2 [3,5), cell 3 [5,7); B: cell 3 [0,2), cell 2 [8,10), cell 1 [10,12)
- ABB: total 19; A: cell 1 [0,3), cell 2 [7,9), cell 3 [9,11); B: cell 3 [0,2), cell 2 [2,4), cell 1 [6,8)


Full-pool check (mu = LP duals of the delay <= 30 pool, 10912 columns; z_LP = 18.5, L(mu) = 18.5, rho*_paper = 0.5):

| rho/rho* | rho_paper | rho_code | z_AU on X_ref | tail bound | z_AU full | minimizers (r = 0) |
|---|---|---|---|---|---|---|
| 0.0 | 0 | 0 | 18.5 | 38 | 18.5 | 132 (0) |
| 0.1 | 0.05 | 0.1 | 18.55 | 38 | 18.55 | 1 (0) |
| 0.25 | 0.125 | 0.25 | 18.625 | 38 | 18.625 | 1 (0) |
| 0.5 | 0.25 | 0.5 | 18.75 | 38.25 | 18.75 | 1 (0) |
| 1.0 | 0.5 | 1 | 19 | 39.25 | 19 | 3 (2) |
| 1.01 | 0.505 | 1.01 | 19 | 39.27 | 19 | 2 (2) |
