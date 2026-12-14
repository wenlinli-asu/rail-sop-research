## B6: relaxation-structure study

| bench | variant | group | columns | rows | z_LP | z_IP | rho*_paper | z_AU 0.1 rho* (% closed) | z_AU 0.5 rho* | z_AU 1.01 rho* | how | DP states |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ex5x1 | base (paper: C2 in yard columns, disaggregated forcing, C3 at b, C5 on b-c) | same integer set | 31 | 23 | 513,508.24 | 556,000.00 | 42,491.76 | 530,174.18 (39.22%) | 551,089.29 (88.44%) | 556,000.00 (100%) | upstream cumulative_dp | 38,079.00 |
| ex5x1 | forcing aggregated per block | same integer set | 31 | 14 | 455,702.38 | 556,000.00 | 100,297.62 | 545,970.24 (90%) | 556,000.00 (100.0%) | 556,000.00 (100.0%) | upstream cumulative_dp | 38,079.00 |
| ex5x1 | C2 as coupling rows (yard columns = any subset) | same integer set | 31 | 26 | 513,508.24 | 556,000.00 | 42,491.76 | 530,174.18 (39.22%) | 551,089.29 (88.44%) | 556,000.00 (100%) | upstream cumulative_dp | 38,079.00 |
| ex5x1 | C3 handling relaxed | relaxation (different integer problem) | 31 | 22 | 513,508.24 | 556,000.00 | 42,491.76 | 530,174.18 (39.22%) | 551,089.29 (88.44%) | 556,000.00 (100%) | upstream cumulative_dp | 38,079.00 |
| ex5x1 | C2 tracks relaxed | relaxation (different integer problem) | 31 | 23 | 513,508.24 | 556,000.00 | 42,491.76 | 530,174.18 (39.22%) | 551,089.29 (88.44%) | 556,000.00 (100%) | upstream cumulative_dp | 38,079.00 |
| ex5x1 | C3 and C2 relaxed | relaxation (different integer problem) | 31 | 22 | 513,508.24 | 556,000.00 | 42,491.76 | 530,174.18 (39.22%) | 551,089.29 (88.44%) | 556,000.00 (100%) | upstream cumulative_dp | 38,079.00 |
| ex5x1 | C5 segment relaxed | relaxation (different integer problem) | 31 | 22 | 513,508.24 | 556,000.00 | 42,491.76 | 530,174.18 (39.22%) | 551,089.29 (88.44%) | 556,000.00 (100%) | upstream cumulative_dp | 38,079.00 |
