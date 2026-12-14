# Timetabling benchmark inputs

| File | What | Provenance |
|---|---|---|
| `case04_two_trains_three_resources.json` | Two trains A and B, cells 1-2-3 in the same direction, 5 min per cell, headway 3, both released at 0. z_IP = 38 (total travel time). | Copied unchanged from our earlier private cell-timetabling prototype (a set of small teaching cases `case01`-`case05`). Only this file is needed. |

The other instances in E1 are built in code from case04 (`experiments/E1_timetabling/run_e1.py`, `run_e1_opposing.py`):

- `case04g`: the same line, rules and releases; durations A 3-5-5, B 5-2-3 (chosen to have an LP-IP gap).
- `case04o`: case04 with train B running in the opposite direction (cells 3-2-1).
- `case04og`: a sensitivity variant of case04o with durations A 3-2-2, B 2-2-2.

JSON format: `name`, `time_step_min`, `safety_headway_min`, `metadata`, and `jobs` = list of
`{train_id, release_min, tasks: [{resource_id, duration_min}]}`. It is read by `adapters/instance.py`.
