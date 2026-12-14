## ex5x1: Example 5 four-yard line, demand x1 (upstream blocking4)

- Problem: Blocking, four-yard line, demand x1; 9 subunits, 31 columns, 23 coupled rows {'f': 15, 'min': 6, 'handle': 1, 'link': 1}; volume unit = 50 cars (delta = 1 unit); joint choices (product of column counts) = 2.3e+04.
- Columns per subunit: {'kab': 2, 'kac': 3, 'kad': 5, 'kbc': 2, 'kbd': 3, 'kcd': 2, 'yard a': 8, 'yard b': 4, 'yard c': 2}
- z_LP = 513,508.24, z_IP = 556,000.00, LP gap = 42,491.76 (7.64% of z_IP); L(mu_LP) = 513,508.24; rho*_paper = 42,491.76, rho*_code = 84,983.52.
- LP fractional columns: kad ad:ab+bc+cd = 0.642857; kad ad:ab+bd = 0.357143; kbd bd:bc+cd = 0.642857; kbd bd:bd = 0.357143; kcd cd:cd = 0.692308; kcd cd:unserved = 0.307692; yard b b:bc = 0.642857; yard b b:bc+bd = 0.357143; yard c c:cd = 0.692308; yard c c:none = 0.307692
- Rows priced by the LP (mu > 0; name, mu, LP usage, rhs), top 13 of 13: f:ad:ad (350,000.00, 0, 0); f:ad:ac (127,486.26, 0, 0); f:bc:bc (114,502.75, 0, 0); f:ab:ab (32,000.00, 0, 0); f:ac:ac (27,840.66, 0, 0); f:cd:cd (25,653.85, 0, 0); min:ad (24,821.43, 0, 0); min:ac (10,916.21, 0, 0); min:bc (8,167.58, 0, 0); f:ac:bc (2,343.41, 0, 0); f:ad:bd (1,785.71, 0, 0); min:cd (1,653.85, 0, 0); f:bd:bd (714.29, 0, 0)

| Method | rho/rho* | value | label | % gap closed | LB = UB proof | returned minimizer r = 0 | s | states / nodes | note |
|---|---|---|---|---|---|---|---|---|---|
| LP (upstream dw_lp) | — | 513,508.24 | valid LB | 0 | — | — | 0.005266 | — |  |
| LP (HiGHS) | — | 513,508.24 | valid LB | 1.37e-13 | — | — | 0.003336 | — |  |
| MILP DEGH form, HiGHS | — | 556,000.00 | feasible UB + optimality proof | — | — | — | 0.00262 | 0 | dual bound 556000.0 |
| MILP DEGH form, CPLEX 22.2 CLI | — | 556,000.00 | feasible UB + optimality proof | — | — | — | 0.02702 | — | integer optimal solution; bound 556000.0 |
| upstream exact (B&B, hard rows) | — | 556,000.00 | feasible UB + optimality proof | — | — | — | 0.02453 | 2,615.00 |  |
| classical LR at LP duals (upstream lagrangian) | — | 513,508.24 | valid LB | 0 | — | — | — | — |  |
| classical LR, subgradient 300 it (Polyak, upstream lagrangian oracle) | — | 445,163.09 | valid LB | -160.8 | — | — | 0.01384 | — |  |
| SOP upstream cumulative_dp | 0 | 513,508.24 | valid LB | 2.74e-13 | no | no | 0.348 | 38,079.00 |  |
| SOP upstream joint_min (B&B) | 0 | 513,508.24 | valid LB | 2.74e-13 | no | no | 1.057 | 7,199.00 |  |
| SOP grouped two-level DP (upstream grouped_dp_ex5 logic) | 0 | 513,508.24 | valid LB | -2.74e-13 | no | — | 0.01067 | inner 354, outer 1815 |  |
| z_AU value check: CPLEX MIQP (best bound) | 0 | 513,508.24 | valid LB | -2.74e-13 | no | no | 0.01038 | — | integer optimal solution; incumbent 513508.24175824155; upstream al_value of CPLEX plan 513508.24175824167 |
| SOP merged-state DP: exact (every state) (upstream agg_ex5 logic) | 0 | 513,508.24 | valid LB | 0 | no | no | 1.309 | 38,078.00 | ; back-tracked plan cost 291000, r=0: False |
| SOP merged-state DP: width 2 (upstream agg_ex5 logic) | 0 | 513,508.24 | valid LB | 0 | no | no | 1.302 | 38,062.00 | ; back-tracked plan cost 291000, r=0: False |
| SOP merged-state DP: width 4 (upstream agg_ex5 logic) | 0 | 513,508.24 | valid LB | 0 | no | no | 0.6545 | 18,761.00 | ; back-tracked plan cost 291000, r=0: False |
| SOP merged-state DP: keep volume/capacity rows, merge forcing rows (upstream agg_ex5 logic) | 0 | 513,508.24 | valid LB | 0 | no | no | 1.22 | 37,886.00 | ; back-tracked plan cost 291000, r=0: False |
| SOP merged-state DP: sum by row kind (forcing, min-volume, each capacity row) (upstream agg_ex5 logic) | 0 | 513,508.24 | valid LB | 0 | no | no | 1.041 | 24,434.00 | ; back-tracked plan cost 291000, r=0: False |
| SOP merged-state DP: merge all (one cell per stage) (upstream agg_ex5 logic) | 0 | 513,508.24 | valid LB | 0 | no | no | 0.0003641 | 9 | ; back-tracked plan cost 291000, r=0: False |
| SOP upstream cumulative_dp | 0.1 | 530,174.18 | valid LB | 39.22 | no | no | 0.6108 | 38,079.00 |  |
| SOP upstream joint_min (B&B) | 0.1 | 530,174.18 | valid LB | 39.22 | no | no | 0.5194 | 1,604.00 |  |
| SOP grouped two-level DP (upstream grouped_dp_ex5 logic) | 0.1 | 530,174.18 | valid LB | 39.22 | no | — | 0.01881 | inner 354, outer 1815 |  |
| z_AU value check: CPLEX MIQP (best bound) | 0.1 | 530,174.18 | valid LB | 39.22 | no | no | 0.01923 | — | integer optimal solution; incumbent 530174.1758241758; upstream al_value of CPLEX plan 530174.1758241758 |
| SOP merged-state DP: exact (every state) (upstream agg_ex5 logic) | 0.1 | 530,174.18 | valid LB | 39.22 | no | no | 1.569 | 38,078.00 | ; back-tracked plan cost 527500, r=0: False |
| SOP merged-state DP: width 2 (upstream agg_ex5 logic) | 0.1 | 530,174.18 | valid LB | 39.22 | no | no | 1.565 | 38,062.00 | ; back-tracked plan cost 527500, r=0: False |
| SOP merged-state DP: width 4 (upstream agg_ex5 logic) | 0.1 | 530,174.18 | valid LB | 39.22 | no | no | 0.818 | 18,761.00 | ; back-tracked plan cost 527500, r=0: False |
| SOP merged-state DP: keep volume/capacity rows, merge forcing rows (upstream agg_ex5 logic) | 0.1 | 525,925.00 | valid LB | 29.22 | no | no | 1.526 | 37,886.00 | ; back-tracked plan cost 527500, r=0: False |
| SOP merged-state DP: sum by row kind (forcing, min-volume, each capacity row) (upstream agg_ex5 logic) | 0.1 | 513,508.24 | valid LB | 0 | no | no | 1.414 | 24,434.00 | ; back-tracked plan cost 296000, r=0: False |
| SOP merged-state DP: merge all (one cell per stage) (upstream agg_ex5 logic) | 0.1 | 513,508.24 | valid LB | 0 | no | no | 0.0005608 | 9 | ; back-tracked plan cost 291000, r=0: False |
| SOP upstream cumulative_dp | 0.25 | 540,466.35 | valid LB | 63.44 | no | no | 0.7243 | 38,079.00 |  |
| SOP upstream joint_min (B&B) | 0.25 | 540,466.35 | valid LB | 63.44 | no | no | 0.4481 | 1,416.00 |  |
| SOP grouped two-level DP (upstream grouped_dp_ex5 logic) | 0.25 | 540,466.35 | valid LB | 63.44 | no | — | 0.01913 | inner 354, outer 1815 |  |
| z_AU value check: CPLEX MIQP (best bound) | 0.25 | 540,466.35 | valid LB | 63.44 | no | no | 0.01987 | — | integer optimal solution; incumbent 540466.3461538461; upstream al_value of CPLEX plan 540466.3461538461 |
| SOP merged-state DP: exact (every state) (upstream agg_ex5 logic) | 0.25 | 540,466.35 | valid LB | 63.44 | no | no | 1.584 | 38,078.00 | ; back-tracked plan cost 527500, r=0: False |
| SOP merged-state DP: width 2 (upstream agg_ex5 logic) | 0.25 | 540,466.35 | valid LB | 63.44 | no | no | 1.578 | 38,062.00 | ; back-tracked plan cost 527500, r=0: False |
| SOP merged-state DP: width 4 (upstream agg_ex5 logic) | 0.25 | 540,466.35 | valid LB | 63.44 | no | no | 0.8203 | 18,761.00 | ; back-tracked plan cost 527500, r=0: False |
| SOP merged-state DP: keep volume/capacity rows, merge forcing rows (upstream agg_ex5 logic) | 0.25 | 529,843.41 | valid LB | 38.44 | no | no | 1.523 | 37,886.00 | ; back-tracked plan cost 527500, r=0: False |
| SOP merged-state DP: sum by row kind (forcing, min-volume, each capacity row) (upstream agg_ex5 logic) | 0.25 | 513,508.24 | valid LB | 0 | no | no | 1.411 | 24,434.00 | ; back-tracked plan cost 296000, r=0: False |
| SOP merged-state DP: merge all (one cell per stage) (upstream agg_ex5 logic) | 0.25 | 513,508.24 | valid LB | 0 | no | no | 0.0005372 | 9 | ; back-tracked plan cost 291000, r=0: False |
| SOP upstream cumulative_dp | 0.5 | 551,089.29 | valid LB | 88.44 | no | no | 0.6139 | 38,079.00 |  |
| SOP upstream joint_min (B&B) | 0.5 | 551,089.29 | valid LB | 88.44 | no | no | 0.3638 | 1,174.00 |  |
| SOP grouped two-level DP (upstream grouped_dp_ex5 logic) | 0.5 | 551,089.29 | valid LB | 88.44 | no | — | 0.01901 | inner 354, outer 1815 |  |
| z_AU value check: CPLEX MIQP (best bound) | 0.5 | 551,089.29 | valid LB | 88.44 | no | no | 0.01527 | — | integer optimal solution; incumbent 551089.2857142857; upstream al_value of CPLEX plan 551089.2857142857 |
| SOP merged-state DP: exact (every state) (upstream agg_ex5 logic) | 0.5 | 551,089.29 | valid LB | 88.44 | no | no | 1.636 | 38,078.00 | ; back-tracked plan cost 527500, r=0: False |
| SOP merged-state DP: width 2 (upstream agg_ex5 logic) | 0.5 | 551,089.29 | valid LB | 88.44 | no | no | 1.626 | 38,062.00 | ; back-tracked plan cost 527500, r=0: False |
| SOP merged-state DP: width 4 (upstream agg_ex5 logic) | 0.5 | 551,089.29 | valid LB | 88.44 | no | no | 0.8307 | 18,761.00 | ; back-tracked plan cost 527500, r=0: False |
| SOP merged-state DP: keep volume/capacity rows, merge forcing rows (upstream agg_ex5 logic) | 0.5 | 529,843.41 | valid LB | 38.44 | no | no | 1.508 | 37,886.00 | ; back-tracked plan cost 527500, r=0: False |
| SOP merged-state DP: sum by row kind (forcing, min-volume, each capacity row) (upstream agg_ex5 logic) | 0.5 | 513,508.24 | valid LB | 0 | no | no | 1.425 | 24,434.00 | ; back-tracked plan cost 296000, r=0: False |
| SOP merged-state DP: merge all (one cell per stage) (upstream agg_ex5 logic) | 0.5 | 513,508.24 | valid LB | 0 | no | no | 0.0006349 | 9 | ; back-tracked plan cost 291000, r=0: False |
| SOP upstream cumulative_dp | 1 | 556,000.00 | valid LB | 100 | yes | yes | 0.6148 | 38,079.00 |  |
| SOP upstream joint_min (B&B) | 1 | 556,000.00 | valid LB | 100 | yes | yes | 0.2522 | 819.00 |  |
| SOP grouped two-level DP (upstream grouped_dp_ex5 logic) | 1 | 556,000.00 | valid LB | 100 | yes | — | 0.01882 | inner 354, outer 1815 |  |
| z_AU value check: CPLEX MIQP (best bound) | 1 | 556,000.00 | valid LB | 100 | yes | yes | 0.01412 | — | integer optimal solution; incumbent 556000.0; upstream al_value of CPLEX plan 556000.0 |
| SOP merged-state DP: exact (every state) (upstream agg_ex5 logic) | 1 | 556,000.00 | valid LB | 100 | yes | yes | 1.609 | 38,078.00 | ; back-tracked plan cost 556000, r=0: True |
| SOP merged-state DP: width 2 (upstream agg_ex5 logic) | 1 | 556,000.00 | valid LB | 100 | yes | no | 1.593 | 38,062.00 | ; back-tracked plan cost 413500, r=0: False |
| SOP merged-state DP: width 4 (upstream agg_ex5 logic) | 1 | 554,346.15 | valid LB | 96.11 | no | no | 0.8236 | 18,761.00 | ; back-tracked plan cost 556000, r=0: True |
| SOP merged-state DP: keep volume/capacity rows, merge forcing rows (upstream agg_ex5 logic) | 1 | 529,843.41 | valid LB | 38.44 | no | no | 1.504 | 37,886.00 | ; back-tracked plan cost 527500, r=0: False |
| SOP merged-state DP: sum by row kind (forcing, min-volume, each capacity row) (upstream agg_ex5 logic) | 1 | 513,508.24 | valid LB | 0 | no | no | 1.424 | 24,434.00 | ; back-tracked plan cost 296000, r=0: False |
| SOP merged-state DP: merge all (one cell per stage) (upstream agg_ex5 logic) | 1 | 513,508.24 | valid LB | 0 | no | no | 0.0005329 | 9 | ; back-tracked plan cost 291000, r=0: False |
| SOP upstream cumulative_dp | 1.01 | 556,000.00 | valid LB | 100 | yes | yes | 0.6154 | 38,079.00 |  |
| SOP upstream joint_min (B&B) | 1.01 | 556,000.00 | valid LB | 100 | yes | yes | 0.2518 | 815.00 |  |
| SOP grouped two-level DP (upstream grouped_dp_ex5 logic) | 1.01 | 556,000.00 | valid LB | 100 | yes | — | 0.01897 | inner 354, outer 1815 |  |
| z_AU value check: CPLEX MIQP (best bound) | 1.01 | 556,000.00 | valid LB | 100 | yes | yes | 0.0135 | — | integer optimal solution; incumbent 556000.0; upstream al_value of CPLEX plan 556000.0 |
| SOP merged-state DP: exact (every state) (upstream agg_ex5 logic) | 1.01 | 556,000.00 | valid LB | 100 | yes | yes | 1.578 | 38,078.00 | ; back-tracked plan cost 556000, r=0: True |
| SOP merged-state DP: width 2 (upstream agg_ex5 logic) | 1.01 | 556,000.00 | valid LB | 100 | yes | no | 1.591 | 38,062.00 | ; back-tracked plan cost 413500, r=0: False |
| SOP merged-state DP: width 4 (upstream agg_ex5 logic) | 1.01 | 554,346.15 | valid LB | 96.11 | no | no | 0.8164 | 18,761.00 | ; back-tracked plan cost 556000, r=0: True |
| SOP merged-state DP: keep volume/capacity rows, merge forcing rows (upstream agg_ex5 logic) | 1.01 | 529,843.41 | valid LB | 38.44 | no | no | 1.525 | 37,886.00 | ; back-tracked plan cost 527500, r=0: False |
| SOP merged-state DP: sum by row kind (forcing, min-volume, each capacity row) (upstream agg_ex5 logic) | 1.01 | 513,508.24 | valid LB | 0 | no | no | 1.411 | 24,434.00 | ; back-tracked plan cost 296000, r=0: False |
| SOP merged-state DP: merge all (one cell per stage) (upstream agg_ex5 logic) | 1.01 | 513,508.24 | valid LB | 0 | no | no | 0.000581 | 9 | ; back-tracked plan cost 291000, r=0: False |

Upstream cumulative_dp, states per stage (empty start = 1):

| stage | subunit | new states | cumulative |
|---|---|---|---|
| 1 | kab | 2 | 3 |
| 2 | kac | 6 | 9 |
| 3 | kad | 30 | 39 |
| 4 | kbc | 60 | 99 |
| 5 | kbd | 180.00 | 279.00 |
| 6 | kcd | 360.00 | 639.00 |
| 7 | yard a | 2,880.00 | 3,519.00 |
| 8 | yard b | 11,520.00 | 15,039.00 |
| 9 | yard c | 23,040.00 | 38,079.00 |

Joint state along the optimal plan (upstream cumulative_dp order; units of cars/UNIT; forcing rows: +1 per flow that uses the block, -1 per user when the yard builds it; min rows: -cars of each user, +tier when built; handle / link: +cars):

| step | subunit | column | cost | contribution (delta) | state after (nonzero rows) |
|---|---|---|---|---|---|
| 1 | kab | ab:ab | 8,000.00 | f:ab:ab +1, min:ab -2 | f:ab:ab=1, min:ab=-2 |
| 2 | kac | ac:ab+bc | 43,000.00 | f:ac:ab +1, f:ac:bc +1, min:ab -2, min:bc -2, handle:b +2, link:bc +2 | f:ab:ab=1, f:ac:ab=1, min:ab=-4, f:ac:bc=1, min:bc=-2, handle:b=2, link:bc=2 |
| 3 | kad | ad:ab+bc+cd | 375,000.00 | f:ad:ab +1, f:ad:bc +1, f:ad:cd +1, min:ab -10, min:bc -10, min:cd -10, handle:b +10, link:bc +10 | f:ab:ab=1, f:ac:ab=1, f:ad:ab=1, min:ab=-14, f:ac:bc=1, f:ad:bc=1, min:bc=-12, f:ad:cd=1, min:cd=-10, handle:b=12, link:bc=12 |
| 4 | kbc | bc:bc | 22,500.00 | f:bc:bc +1, min:bc -3, link:bc +3 | f:ab:ab=1, f:ac:ab=1, f:ad:ab=1, min:ab=-14, f:ac:bc=1, f:ad:bc=1, f:bc:bc=1, min:bc=-15, f:ad:cd=1, min:cd=-10, handle:b=12, link:bc=15 |
| 5 | kbd | bd:bc+cd | 94,000.00 | f:bd:bc +1, f:bd:cd +1, min:bc -4, min:cd -4, link:bc +4 | f:ab:ab=1, f:ac:ab=1, f:ad:ab=1, min:ab=-14, f:ac:bc=1, f:ad:bc=1, f:bc:bc=1, f:bd:bc=1, min:bc=-19, f:ad:cd=1, f:bd:cd=1, min:cd=-14, handle:b=12, link:bc=19 |
| 6 | kcd | cd:cd | 6,000.00 | f:cd:cd +1, min:cd -1 | f:ab:ab=1, f:ac:ab=1, f:ad:ab=1, min:ab=-14, f:ac:bc=1, f:ad:bc=1, f:bc:bc=1, f:bd:bc=1, min:bc=-19, f:ad:cd=1, f:bd:cd=1, f:cd:cd=1, min:cd=-15, handle:b=12, link:bc=19 |
| 7 | yard a | a:ab | 2,500.00 | f:ab:ab -1, f:ac:ab -1, f:ad:ab -1, min:ab +7 | min:ab=-7, f:ac:bc=1, f:ad:bc=1, f:bc:bc=1, f:bd:bc=1, min:bc=-19, f:ad:cd=1, f:bd:cd=1, f:cd:cd=1, min:cd=-15, handle:b=12, link:bc=19 |
| 8 | yard b | b:bc | 2,500.00 | f:ac:bc -1, f:ad:bc -1, f:bc:bc -1, f:bd:bc -1, min:bc +14 | min:ab=-7, min:bc=-5, f:ad:cd=1, f:bd:cd=1, f:cd:cd=1, min:cd=-15, handle:b=12, link:bc=19 |
| 9 | yard c | c:cd | 2,500.00 | f:ad:cd -1, f:bd:cd -1, f:cd:cd -1, min:cd +14 | min:ab=-7, min:bc=-5, min:cd=-1, handle:b=12, link:bc=19 |

## ex5x2: Example 5 four-yard line, demand x2 (upstream blocking4)

- Problem: Blocking, four-yard line, demand x2; 9 subunits, 31 columns, 23 coupled rows {'f': 15, 'min': 6, 'handle': 1, 'link': 1}; volume unit = 50 cars (delta = 1 unit); joint choices (product of column counts) = 2.3e+04.
- Columns per subunit: {'kab': 2, 'kac': 3, 'kad': 5, 'kbc': 2, 'kbd': 3, 'kcd': 2, 'yard a': 8, 'yard b': 4, 'yard c': 2}
- z_LP = 986,842.11, z_IP = 1,194,000.00, LP gap = 207,157.89 (17.35% of z_IP); L(mu_LP) = 986,842.11; rho*_paper = 207,157.89, rho*_code = 414,315.79.
- LP fractional columns: kac ac:unserved = 0.631579; kac ac:ab+bc = 0.263158; kac ac:ac = 0.105263; kad ad:ad = 0.726316; kad ad:ab+bd = 0.221053; kad ad:ac+cd = 0.052632; kbc bc:unserved = 0.912281; kbc bc:bc = 0.087719; kbd bd:bd = 0.736842; kbd bd:bc+cd = 0.263158; kcd cd:unserved = 0.736842; kcd cd:cd = 0.263158; yard a a:ab+ad = 0.726316; yard a a:ab = 0.168421; yard a a:ab+ac = 0.105263; yard b b:bd = 0.736842; yard b b:bc = 0.263158; yard c c:none = 0.736842; yard c c:cd = 0.263158
- Rows priced by the LP (mu > 0; name, mu, LP usage, rhs), top 13 of 13: f:bd:bd (140,750.00, 0, 0); f:ac:ac (63,657.89, 0, 0); f:cd:cd (59,013.16, 0, 0); f:bd:bc (40,855.26, 0, 0); link:bc (34,453.95, 30, 30); f:ac:bc (24,000.00, 0, 0); f:bd:cd (20,578.95, 0, 0); min:bd (9,875.00, 0, 0); min:cd (5,506.58, 0, 0); min:bc (4,453.95, 0, 0); min:ac (4,368.42, 0, 0); f:ab:ab (2,500.00, 0, 0); f:ad:ad (2,500.00, 0, 0)

| Method | rho/rho* | value | label | % gap closed | LB = UB proof | returned minimizer r = 0 | s | states / nodes | note |
|---|---|---|---|---|---|---|---|---|---|
| LP (upstream dw_lp) | — | 986,842.11 | valid LB | 0 | — | — | 0.001609 | — |  |
| LP (HiGHS) | — | 986,842.11 | valid LB | 0 | — | — | 0.0004408 | — |  |
| MILP DEGH form, HiGHS | — | 1,194,000.00 | feasible UB + optimality proof | — | — | — | 0.005428 | 1 | dual bound 1194000.0 |
| MILP DEGH form, CPLEX 22.2 CLI | — | 1,194,000.00 | feasible UB + optimality proof | — | — | — | 0.01181 | — | integer optimal solution; bound 1194000.0 |
| upstream exact (B&B, hard rows) | — | 1,194,000.00 | feasible UB + optimality proof | — | — | — | 0.03534 | 3,497.00 |  |
| classical LR at LP duals (upstream lagrangian) | — | 986,842.11 | valid LB | 5.62e-14 | — | — | — | — |  |
| classical LR, subgradient 300 it (Polyak, upstream lagrangian oracle) | — | 920,310.31 | valid LB | -32.12 | — | — | 0.01264 | — |  |
| SOP upstream cumulative_dp | 0 | 986,842.11 | valid LB | 0 | no | no | 0.3409 | 38,079.00 |  |
| SOP upstream joint_min (B&B) | 0 | 986,842.11 | valid LB | 0 | no | no | 0.6397 | 6,559.00 |  |
| SOP grouped two-level DP (upstream grouped_dp_ex5 logic) | 0 | 986,842.11 | valid LB | -5.62e-14 | no | — | 0.01055 | inner 354, outer 1815 |  |
| z_AU value check: CPLEX MIQP (best bound) | 0 | 986,842.11 | valid LB | 5.62e-14 | no | no | 0.01006 | — | integer optimal solution; incumbent 986842.105263158; upstream al_value of CPLEX plan 986842.1052631579 |
| SOP merged-state DP: exact (every state) (upstream agg_ex5 logic) | 0 | 986,842.11 | valid LB | 1.124e-13 | no | no | 1.306 | 38,078.00 | ; back-tracked plan cost 577000, r=0: False |
| SOP merged-state DP: width 2 (upstream agg_ex5 logic) | 0 | 986,842.11 | valid LB | 1.124e-13 | no | no | 1.282 | 38,078.00 | ; back-tracked plan cost 577000, r=0: False |
| SOP merged-state DP: width 4 (upstream agg_ex5 logic) | 0 | 986,842.11 | valid LB | 1.124e-13 | no | no | 1.246 | 36,830.00 | ; back-tracked plan cost 577000, r=0: False |
| SOP merged-state DP: keep volume/capacity rows, merge forcing rows (upstream agg_ex5 logic) | 0 | 986,842.11 | valid LB | 1.124e-13 | no | no | 1.226 | 38,078.00 | ; back-tracked plan cost 577000, r=0: False |
| SOP merged-state DP: sum by row kind (forcing, min-volume, each capacity row) (upstream agg_ex5 logic) | 0 | 986,842.11 | valid LB | 1.124e-13 | no | no | 1.084 | 25,130.00 | ; back-tracked plan cost 577000, r=0: False |
| SOP merged-state DP: merge all (one cell per stage) (upstream agg_ex5 logic) | 0 | 986,842.11 | valid LB | 1.124e-13 | no | no | 0.0004981 | 9 | ; back-tracked plan cost 577000, r=0: False |
| SOP upstream cumulative_dp | 0.1 | 1,162,443.42 | valid LB | 84.77 | no | no | 0.6519 | 38,079.00 |  |
| SOP upstream joint_min (B&B) | 0.1 | 1,162,443.42 | valid LB | 84.77 | no | no | 0.1881 | 749.00 |  |
| SOP grouped two-level DP (upstream grouped_dp_ex5 logic) | 0.1 | 1,162,443.42 | valid LB | 84.77 | no | — | 0.01961 | inner 354, outer 1815 |  |
| z_AU value check: CPLEX MIQP (best bound) | 0.1 | 1,162,443.42 | valid LB | 84.77 | no | no | 0.01741 | — | integer optimal solution; incumbent 1162443.4210526315; upstream al_value of CPLEX plan 1162443.4210526315 |
| SOP merged-state DP: exact (every state) (upstream agg_ex5 logic) | 0.1 | 1,162,443.42 | valid LB | 84.77 | no | no | 1.619 | 38,078.00 | ; back-tracked plan cost 991500, r=0: False |
| SOP merged-state DP: width 2 (upstream agg_ex5 logic) | 0.1 | 1,162,443.42 | valid LB | 84.77 | no | no | 1.607 | 38,078.00 | ; back-tracked plan cost 991500, r=0: False |
| SOP merged-state DP: width 4 (upstream agg_ex5 logic) | 0.1 | 1,162,443.42 | valid LB | 84.77 | no | no | 1.548 | 36,830.00 | ; back-tracked plan cost 991500, r=0: False |
| SOP merged-state DP: keep volume/capacity rows, merge forcing rows (upstream agg_ex5 logic) | 0.1 | 1,162,443.42 | valid LB | 84.77 | no | no | 1.548 | 38,078.00 | ; back-tracked plan cost 991500, r=0: False |
| SOP merged-state DP: sum by row kind (forcing, min-volume, each capacity row) (upstream agg_ex5 logic) | 0.1 | 1,042,011.84 | valid LB | 26.63 | no | no | 1.486 | 25,130.00 | ; back-tracked plan cost 1026000, r=0: False |
| SOP merged-state DP: merge all (one cell per stage) (upstream agg_ex5 logic) | 0.1 | 986,842.11 | valid LB | 1.124e-13 | no | no | 0.0007188 | 9 | ; back-tracked plan cost 577000, r=0: False |
| SOP upstream cumulative_dp | 0.25 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 0.6369 | 38,079.00 |  |
| SOP upstream joint_min (B&B) | 0.25 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 0.174 | 708.00 |  |
| SOP grouped two-level DP (upstream grouped_dp_ex5 logic) | 0.25 | 1,194,000.00 | valid LB | 100.0 | yes | — | 0.01943 | inner 354, outer 1815 |  |
| z_AU value check: CPLEX MIQP (best bound) | 0.25 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 0.01676 | — | integer optimal solution; incumbent 1194000.0; upstream al_value of CPLEX plan 1194000.0 |
| SOP merged-state DP: exact (every state) (upstream agg_ex5 logic) | 0.25 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 1.608 | 38,078.00 | ; back-tracked plan cost 1194000, r=0: True |
| SOP merged-state DP: width 2 (upstream agg_ex5 logic) | 0.25 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 1.737 | 38,078.00 | ; back-tracked plan cost 1194000, r=0: True |
| SOP merged-state DP: width 4 (upstream agg_ex5 logic) | 0.25 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 1.6 | 36,830.00 | ; back-tracked plan cost 1194000, r=0: True |
| SOP merged-state DP: keep volume/capacity rows, merge forcing rows (upstream agg_ex5 logic) | 0.25 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 1.542 | 38,078.00 | ; back-tracked plan cost 1194000, r=0: True |
| SOP merged-state DP: sum by row kind (forcing, min-volume, each capacity row) (upstream agg_ex5 logic) | 0.25 | 1,055,750.00 | valid LB | 33.26 | no | no | 1.495 | 25,130.00 | ; back-tracked plan cost 1026000, r=0: False |
| SOP merged-state DP: merge all (one cell per stage) (upstream agg_ex5 logic) | 0.25 | 986,842.11 | valid LB | 1.124e-13 | no | no | 0.0007281 | 9 | ; back-tracked plan cost 577000, r=0: False |
| SOP upstream cumulative_dp | 0.5 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 0.6513 | 38,079.00 |  |
| SOP upstream joint_min (B&B) | 0.5 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 0.1573 | 643.00 |  |
| SOP grouped two-level DP (upstream grouped_dp_ex5 logic) | 0.5 | 1,194,000.00 | valid LB | 100.0 | yes | — | 0.01969 | inner 354, outer 1815 |  |
| z_AU value check: CPLEX MIQP (best bound) | 0.5 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 0.01485 | — | integer optimal solution; incumbent 1194000.0; upstream al_value of CPLEX plan 1194000.0 |
| SOP merged-state DP: exact (every state) (upstream agg_ex5 logic) | 0.5 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 1.613 | 38,078.00 | ; back-tracked plan cost 1194000, r=0: True |
| SOP merged-state DP: width 2 (upstream agg_ex5 logic) | 0.5 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 1.6 | 38,078.00 | ; back-tracked plan cost 1194000, r=0: True |
| SOP merged-state DP: width 4 (upstream agg_ex5 logic) | 0.5 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 1.567 | 36,830.00 | ; back-tracked plan cost 1194000, r=0: True |
| SOP merged-state DP: keep volume/capacity rows, merge forcing rows (upstream agg_ex5 logic) | 0.5 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 1.606 | 38,078.00 | ; back-tracked plan cost 1194000, r=0: True |
| SOP merged-state DP: sum by row kind (forcing, min-volume, each capacity row) (upstream agg_ex5 logic) | 0.5 | 1,055,750.00 | valid LB | 33.26 | no | no | 1.613 | 25,130.00 | ; back-tracked plan cost 1026000, r=0: False |
| SOP merged-state DP: merge all (one cell per stage) (upstream agg_ex5 logic) | 0.5 | 986,842.11 | valid LB | 1.124e-13 | no | no | 0.0007241 | 9 | ; back-tracked plan cost 577000, r=0: False |
| SOP upstream cumulative_dp | 1 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 0.6508 | 38,079.00 |  |
| SOP upstream joint_min (B&B) | 1 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 0.1425 | 576.00 |  |
| SOP grouped two-level DP (upstream grouped_dp_ex5 logic) | 1 | 1,194,000.00 | valid LB | 100.0 | yes | — | 0.01975 | inner 354, outer 1815 |  |
| z_AU value check: CPLEX MIQP (best bound) | 1 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 0.01462 | — | integer optimal solution; incumbent 1194000.0; upstream al_value of CPLEX plan 1194000.0 |
| SOP merged-state DP: exact (every state) (upstream agg_ex5 logic) | 1 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 1.881 | 38,078.00 | ; back-tracked plan cost 1194000, r=0: True |
| SOP merged-state DP: width 2 (upstream agg_ex5 logic) | 1 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 1.766 | 38,078.00 | ; back-tracked plan cost 1194000, r=0: True |
| SOP merged-state DP: width 4 (upstream agg_ex5 logic) | 1 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 1.765 | 36,830.00 | ; back-tracked plan cost 1194000, r=0: True |
| SOP merged-state DP: keep volume/capacity rows, merge forcing rows (upstream agg_ex5 logic) | 1 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 1.597 | 38,078.00 | ; back-tracked plan cost 1194000, r=0: True |
| SOP merged-state DP: sum by row kind (forcing, min-volume, each capacity row) (upstream agg_ex5 logic) | 1 | 1,055,750.00 | valid LB | 33.26 | no | no | 1.54 | 25,130.00 | ; back-tracked plan cost 1026000, r=0: False |
| SOP merged-state DP: merge all (one cell per stage) (upstream agg_ex5 logic) | 1 | 986,842.11 | valid LB | 1.124e-13 | no | no | 0.0008309 | 9 | ; back-tracked plan cost 577000, r=0: False |
| SOP upstream cumulative_dp | 1.01 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 0.6638 | 38,079.00 |  |
| SOP upstream joint_min (B&B) | 1.01 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 0.1435 | 574.00 |  |
| SOP grouped two-level DP (upstream grouped_dp_ex5 logic) | 1.01 | 1,194,000.00 | valid LB | 100.0 | yes | — | 0.01976 | inner 354, outer 1815 |  |
| z_AU value check: CPLEX MIQP (best bound) | 1.01 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 0.01636 | — | integer optimal solution; incumbent 1194000.0; upstream al_value of CPLEX plan 1194000.0 |
| SOP merged-state DP: exact (every state) (upstream agg_ex5 logic) | 1.01 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 1.63 | 38,078.00 | ; back-tracked plan cost 1194000, r=0: True |
| SOP merged-state DP: width 2 (upstream agg_ex5 logic) | 1.01 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 1.641 | 38,078.00 | ; back-tracked plan cost 1194000, r=0: True |
| SOP merged-state DP: width 4 (upstream agg_ex5 logic) | 1.01 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 1.88 | 36,830.00 | ; back-tracked plan cost 1194000, r=0: True |
| SOP merged-state DP: keep volume/capacity rows, merge forcing rows (upstream agg_ex5 logic) | 1.01 | 1,194,000.00 | valid LB | 100.0 | yes | yes | 1.587 | 38,078.00 | ; back-tracked plan cost 1194000, r=0: True |
| SOP merged-state DP: sum by row kind (forcing, min-volume, each capacity row) (upstream agg_ex5 logic) | 1.01 | 1,055,750.00 | valid LB | 33.26 | no | no | 1.581 | 25,130.00 | ; back-tracked plan cost 1026000, r=0: False |
| SOP merged-state DP: merge all (one cell per stage) (upstream agg_ex5 logic) | 1.01 | 986,842.11 | valid LB | 1.124e-13 | no | no | 0.0007343 | 9 | ; back-tracked plan cost 577000, r=0: False |

Upstream cumulative_dp, states per stage (empty start = 1):

| stage | subunit | new states | cumulative |
|---|---|---|---|
| 1 | kab | 2 | 3 |
| 2 | kac | 6 | 9 |
| 3 | kad | 30 | 39 |
| 4 | kbc | 60 | 99 |
| 5 | kbd | 180.00 | 279.00 |
| 6 | kcd | 360.00 | 639.00 |
| 7 | yard a | 2,880.00 | 3,519.00 |
| 8 | yard b | 11,520.00 | 15,039.00 |
| 9 | yard c | 23,040.00 | 38,079.00 |

Joint state along the optimal plan (upstream cumulative_dp order; units of cars/UNIT; forcing rows: +1 per flow that uses the block, -1 per user when the yard builds it; min rows: -cars of each user, +tier when built; handle / link: +cars):

| step | subunit | column | cost | contribution (delta) | state after (nonzero rows) |
|---|---|---|---|---|---|
| 1 | kab | ab:ab | 16,000.00 | f:ab:ab +1, min:ab -4 | f:ab:ab=1, min:ab=-4 |
| 2 | kac | ac:unserved | 230,000.00 |  | f:ab:ab=1, min:ab=-4 |
| 3 | kad | ad:ab+bd | 550,000.00 | f:ad:ab +1, f:ad:bd +1, min:ab -20, min:bd -20, handle:b +20, link:bc +20 | f:ab:ab=1, f:ad:ab=1, min:ab=-24, f:ad:bd=1, min:bd=-20, handle:b=20, link:bc=20 |
| 4 | kbc | bc:unserved | 225,000.00 |  | f:ab:ab=1, f:ad:ab=1, min:ab=-24, f:ad:bd=1, min:bd=-20, handle:b=20, link:bc=20 |
| 5 | kbd | bd:bd | 108,000.00 | f:bd:bd +1, min:bd -8, link:bc +8 | f:ab:ab=1, f:ad:ab=1, min:ab=-24, f:ad:bd=1, f:bd:bd=1, min:bd=-28, handle:b=20, link:bc=28 |
| 6 | kcd | cd:unserved | 60,000.00 |  | f:ab:ab=1, f:ad:ab=1, min:ab=-24, f:ad:bd=1, f:bd:bd=1, min:bd=-28, handle:b=20, link:bc=28 |
| 7 | yard a | a:ab | 2,500.00 | f:ab:ab -1, f:ac:ab -1, f:ad:ab -1, min:ab +7 | f:ac:ab=-1, min:ab=-17, f:ad:bd=1, f:bd:bd=1, min:bd=-28, handle:b=20, link:bc=28 |
| 8 | yard b | b:bd | 2,500.00 | f:ad:bd -1, f:bd:bd -1, min:bd +14 | f:ac:ab=-1, min:ab=-17, min:bd=-14, handle:b=20, link:bc=28 |
| 9 | yard c | c:none | 0 |  | f:ac:ab=-1, min:ab=-17, min:bd=-14, handle:b=20, link:bc=28 |
