### case04: [('A', 0.0, [(1, 5.0), (2, 5.0), (3, 5.0)]), ('B', 0.0, [(1, 5.0), (2, 5.0), (3, 5.0)])], H = 3.0
z_LP(X_ref) = 38, z_LP(X_UB) = 38, z_IP = 38, LP gap = 0 (0.00% of z_IP); rho*_paper = 0, rho*_code = 0; X_ref: delay <= 30, 10912 columns; X_UB: delay <= 8, 330 columns, 48 cell-minute rows.

| Method | LB | UB | % gap closed | s | states / nodes | status |
|---|---|---|---|---|---|---|
| LP (upstream dw_lp, X_ref) | 38 | — | — | 0.3323 | — | LB (LP) |
| LP (HiGHS, X_ref) | 38 | — | — | 0.1059 | — | LB (LP) |
| MILP path, HiGHS (X_ref) | 38 | 38 | — | 73.88 | 1 | Optimal |
| MILP path, CPLEX 22.2 CLI (X_ref) | 38 | 38 | — | 0.3053 | — | integer optimal solution |
| MILP compact big-M, HiGHS (no pool) | 38 | 38 | — | 0.007173 | — | Optimal |
| LR upstream lagrangian at LP duals (X_UB) | 38 | — | — | — | — | LB |
| LR upstream lagrangian + subgradient, 300 it | 38 | — | — | 0.5297 | — | LB |
| [legacy] LR our old idp_lab (300 it) | 38 | 38 | — | 0.09982 | — | LB; UB = priority rule |
| upstream exact (B&B, X_UB) | 38 | 38 | — | 0.2756 | 332 | optimal |
| enumeration, all 27225 pairs (X_UB) | 38 | 38 | — | 0.2498 | 27225 | optimal |
| [legacy] our old global resource-order DP | 38 | 38 | — | 0.0001218 | 37 | optimal (order DP) |
| SOP cumulative_dp 0.0ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 0.4493 | 9241 | valid LB; LB = UB optimality proof; returned minimizer r = 0 |
| SOP joint_min 0.0ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 3.988 | 287 | valid LB; LB = UB optimality proof; returned minimizer r = 0 |
| SOP cumulative_dp 0.1ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 0.4501 | 9241 | valid LB; LB = UB optimality proof; returned minimizer r = 0 |
| SOP joint_min 0.1ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 3.947 | 287 | valid LB; LB = UB optimality proof; returned minimizer r = 0 |
| SOP cumulative_dp 0.25ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 0.558 | 9241 | valid LB; LB = UB optimality proof; returned minimizer r = 0 |
| SOP joint_min 0.25ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 4.282 | 287 | valid LB; LB = UB optimality proof; returned minimizer r = 0 |
| SOP cumulative_dp 0.5ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 0.5787 | 9241 | valid LB; LB = UB optimality proof; returned minimizer r = 0 |
| SOP joint_min 0.5ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 3.504 | 287 | valid LB; LB = UB optimality proof; returned minimizer r = 0 |
| SOP cumulative_dp 1.0ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 0.4866 | 9241 | valid LB; LB = UB optimality proof; returned minimizer r = 0 |
| SOP joint_min 1.0ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 3.715 | 287 | valid LB; LB = UB optimality proof; returned minimizer r = 0 |
| SOP cumulative_dp 1.01ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 0.4575 | 9241 | valid LB; LB = UB optimality proof; returned minimizer r = 0 |
| SOP joint_min 1.01ρ* (ρ_paper=0, ρ_code=0) | 38 | — | — | 3.984 | 287 | valid LB; LB = UB optimality proof; returned minimizer r = 0 |

Schedules by order (who enters cells 1, 2, 3 first), best of each order, from the enumeration of X_UB:
- AAA: total 38; A: cell 1 [0,5), cell 2 [5,10), cell 3 [10,15); B: cell 1 [8,13), cell 2 [13,18), cell 3 [18,23)
- BBB: total 38; A: cell 1 [8,13), cell 2 [13,18), cell 3 [18,23); B: cell 1 [0,5), cell 2 [5,10), cell 3 [10,15)

### case04g: [('A', 0, [(1, 3), (2, 5), (3, 5)]), ('B', 0, [(1, 5), (2, 2), (3, 3)])], H = 3
z_LP(X_ref) = 30, z_LP(X_UB) = 30, z_IP = 31, LP gap = 1 (3.23% of z_IP); rho*_paper = 1, rho*_code = 2; X_ref: delay <= 30, 10912 columns; X_UB: delay <= 8, 330 columns, 49 cell-minute rows.

| Method | LB | UB | % gap closed | s | states / nodes | status |
|---|---|---|---|---|---|---|
| LP (upstream dw_lp, X_ref) | 30 | — | 0.0 | 0.3216 | — | LB (LP) |
| LP (HiGHS, X_ref) | 30 | — | 0.0 | 0.07705 | — | LB (LP) |
| MILP path, HiGHS (X_ref) | 31 | 31 | 100.0 | 73.82 | 1 | Optimal |
| MILP path, CPLEX 22.2 CLI (X_ref) | 31 | 31 | 100.0 | 0.8552 | — | integer optimal solution |
| MILP compact big-M, HiGHS (no pool) | 31 | 31 | 100.0 | 0.007871 | — | Optimal |
| LR upstream lagrangian at LP duals (X_UB) | 30 | — | 0.0 | — | — | LB |
| LR upstream lagrangian + subgradient, 300 it | 29.04 | — | -96.3 | 0.5748 | — | LB |
| [legacy] LR our old idp_lab (300 it) | 24.66 | 32 | -534.1 | 0.1045 | — | LB; UB = priority rule |
| upstream exact (B&B, X_UB) | 31 | 31 | 100.0 | 0.4762 | 27227 | optimal |
| enumeration, all 27225 pairs (X_UB) | 31 | 31 | 100.0 | 0.2657 | 27225 | optimal |
| [legacy] our old global resource-order DP | 31 | 31 | 100.0 | 0.0001218 | 37 | optimal (order DP) |
| SOP cumulative_dp 0.0ρ* (ρ_paper=0, ρ_code=0) | 30 | — | 0.0 | 1.313 | 27379 | valid LB; returned minimizer r != 0 (see A2) |
| SOP joint_min 0.0ρ* (ρ_paper=0, ρ_code=0) | 30 | — | 0.0 | 4.06 | 686 | valid LB; returned minimizer r != 0 (see A2) |
| SOP cumulative_dp 0.1ρ* (ρ_paper=0.1, ρ_code=0.2) | 30.1 | — | 10.0 | 2.408 | 27379 | valid LB; returned minimizer r != 0 (see A2) |
| SOP joint_min 0.1ρ* (ρ_paper=0.1, ρ_code=0.2) | 30.1 | — | 10.0 | 4.404 | 183 | valid LB; returned minimizer r != 0 (see A2) |
| SOP cumulative_dp 0.25ρ* (ρ_paper=0.25, ρ_code=0.5) | 30.25 | — | 25.0 | 2.534 | 27379 | valid LB; returned minimizer r != 0 (see A2) |
| SOP joint_min 0.25ρ* (ρ_paper=0.25, ρ_code=0.5) | 30.25 | — | 25.0 | 4.295 | 183 | valid LB; returned minimizer r != 0 (see A2) |
| SOP cumulative_dp 0.5ρ* (ρ_paper=0.5, ρ_code=1) | 30.5 | — | 50.0 | 2.506 | 27379 | valid LB; returned minimizer r != 0 (see A2) |
| SOP joint_min 0.5ρ* (ρ_paper=0.5, ρ_code=1) | 30.5 | — | 50.0 | 3.314 | 183 | valid LB; returned minimizer r != 0 (see A2) |
| SOP cumulative_dp 1.0ρ* (ρ_paper=1, ρ_code=2) | 31 | — | 100.0 | 1.942 | 27379 | valid LB; LB = UB optimality proof; returned minimizer r != 0 (see A2) |
| SOP joint_min 1.0ρ* (ρ_paper=1, ρ_code=2) | 31 | — | 100.0 | 2.865 | 192 | valid LB; LB = UB optimality proof; returned minimizer r != 0 (see A2) |
| SOP cumulative_dp 1.01ρ* (ρ_paper=1.01, ρ_code=2.02) | 31 | — | 100.0 | 1.61 | 27379 | valid LB; LB = UB optimality proof; returned minimizer r = 0 |
| SOP joint_min 1.01ρ* (ρ_paper=1.01, ρ_code=2.02) | 31 | — | 100.0 | 2.84 | 191 | valid LB; LB = UB optimality proof; returned minimizer r = 0 |

Schedules by order (who enters cells 1, 2, 3 first), best of each order, from the enumeration of X_UB:
- BBB: total 31; A: cell 1 [8,11), cell 2 [11,16), cell 3 [16,21); B: cell 1 [0,5), cell 2 [5,7), cell 3 [7,10)
