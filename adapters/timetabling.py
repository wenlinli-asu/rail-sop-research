"""Adapter (new code): our fixed-chain cell timetabling instances -> upstream sop.core Column / Problem.

Source of the instances and of their physical rules: our earlier private cell-timetabling prototype (not in this
repository). Its JSON format is read by adapters/instance.py (new code); the rules below are the ones of that prototype:
its per-train time-state DP (the headway rule) and its resource-time Lagrangian relaxation (the capacity row
sum_i x[i,r,t] <= 1). The case04 input is in benchmarks/timetabling/.

Physical semantics kept from the old code
    * A train is a fixed chain of tasks; task i occupies one cell (unary resource, `tracks` = 1) for d_i minutes.
    * A train may WAIT between two tasks; while it waits it holds no cell (the idealized buffer of the old
      per-train DP: state (task index, time), actions WAIT one step or OCCUPY the next cell).
    * Headway H (symmetric): two occupations of one cell conflict unless e1 + H <= s2 or e2 + H <= s1.
      On the integer grid this is exactly: the protected intervals [s, e + H) of different trains are disjoint.
      So a column occupies the cell-minutes (r, t), t in [s_i, s_i + d_i + H), each with multiplicity 1, and every
      cell-minute has capacity = its track count (1). These are upstream H rows (`caps`), no E rows, no Q0.
    * Cost of a column = completion - release (train travel time), the objective of the old code.

Upstream mapping:  subunit k = train;  Column(k, cost, h=((("cell", r, t), 1), ...), name="A:s=(0,5,10)").

Column pool (stated in every result)
    * `horizon`: every chain schedule that ends by the horizon (the finite time-expanded network of the old LR).
    * `max_delay`: only schedules whose own delay (travel - free run) is <= max_delay. With max_delay = UB - sum of
      free runs, every plan of cost <= UB is kept (each train's delay is at most the total delay), so the IP optimum
      and every certificate are those of the full horizon pool; the LP of the reduced pool can only be higher.
"""
from __future__ import annotations

import itertools, math, os, sys
from pathlib import Path

sys.dont_write_bytecode = True          # never write __pycache__ into the upstream submodule
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
UPSTREAM = ROOT / "upstream" / "second-order-pricing"
CASES = ROOT / "benchmarks" / "timetabling"
if str(UPSTREAM) not in sys.path:
    sys.path.insert(0, str(UPSTREAM))

from sop.core import Column, Problem                                            # upstream (read-only submodule)
from adapters.instance import Instance, JobSpec, TaskSpec, load_instance        # new code (this repository)


def load_case(name: str) -> Instance:
    return load_instance(CASES / name)


def free_run(inst: Instance, job: JobSpec) -> int:
    return int(sum(_slots(inst, inst.snapped_duration(t)) for t in job.tasks))


def _slots(inst: Instance, v: float) -> int:
    return int(math.ceil(v / inst.time_step_min - 1e-9))


def schedules(inst: Instance, job: JobSpec, horizon: int | None = None, max_delay: int | None = None):
    """every chain schedule (integer slots): start of task 0 >= release, start of task i+1 >= end of task i,
    end of last task <= horizon, own delay <= max_delay. Waits are placed before any task (the old DP's WAIT)."""
    dt = inst.time_step_min
    rel = _slots(inst, inst.snap_up(job.release_min))
    d = [_slots(inst, inst.snapped_duration(t)) for t in job.tasks]
    fr = sum(d)
    cap = math.inf
    if horizon is not None: cap = min(cap, horizon - rel - fr)
    if max_delay is not None: cap = min(cap, max_delay)
    if not math.isfinite(cap): raise ValueError("give a horizon or a max_delay")
    cap = int(cap)
    K = len(d)
    for total in range(cap + 1):
        for waits in _compositions(total, K):            # waits[i] before task i
            s, t = [], rel
            for i in range(K):
                t += waits[i]; s.append(t); t += d[i]
            yield tuple(s), total


def _compositions(n, k):
    if k == 1:
        yield (n,); return
    for a in range(n + 1):
        for rest in _compositions(n - a, k - 1):
            yield (a,) + rest


def column(inst: Instance, job: JobSpec, starts, delay) -> Column:
    h_slots = _slots(inst, inst.effective_headway_min)
    occ = []
    for task, s in zip(job.tasks, starts):
        d = _slots(inst, inst.snapped_duration(task))
        occ += [(("cell", task.resource_id, m), 1) for m in range(s, s + d + h_slots)]
    rel = _slots(inst, inst.snap_up(job.release_min))
    last = job.tasks[-1]
    completion = starts[-1] + _slots(inst, inst.snapped_duration(last))
    cost = float((completion - rel) * inst.time_step_min)
    return Column(job.train_id, cost, h=tuple(occ), name=f"{job.train_id}:s={tuple(int(x) for x in starts)}")


def build_problem(inst: Instance, horizon: int | None = None, max_delay: int | None = None, tracks=None) -> Problem:
    """tracks: {resource_id: number of trains a cell-minute can hold}; default 1 (single track, one train per cell)."""
    cols = []
    for job in inst.jobs:
        ids = [t.resource_id for t in job.tasks]
        assert len(set(ids)) == len(ids), "a train visits each cell once in these instances"
        for starts, delay in schedules(inst, job, horizon, max_delay):
            cols.append(column(inst, job, starts, delay))
    res = sorted({w for c in cols for w, _ in c.h}, key=repr)   # fixed row order: the LP is degenerate, and a set's
                                                                 # order (string hashing) would change which dual vertex HiGHS returns
    tracks = tracks or {}
    caps = {w: tracks.get(w[1], 1) for w in res}
    pool = f"horizon={horizon}" if max_delay is None else f"max_delay={max_delay}" + (f", horizon={horizon}" if horizon else "")
    return Problem(f"{inst.name} [{pool}]", cols, caps=caps, writing="path",
                   note=f"H={inst.effective_headway_min}, dt={inst.time_step_min}", source="rail_sop_research/adapters/timetabling.py")


def make_instance(name, jobs, headway=3, dt=1, meta=None) -> Instance:
    """jobs: [(train_id, release, [(resource_id, duration), ...]), ...] -> Instance."""
    return Instance(name=name, time_step_min=dt, safety_headway_min=headway, metadata=meta or {},
                    jobs=tuple(JobSpec(tid, rel, tuple(TaskSpec(r, d) for r, d in tasks)) for tid, rel, tasks in jobs))


def occupation(inst: Instance, sel_names):
    """decode selected column names -> {train: [(cell, start, end), ...]} for printing schedules."""
    out = {}
    for nm in sel_names:
        tid, s = nm.split(":s=")
        starts = eval(s)
        job = inst.job(tid)
        out[tid] = [(t.resource_id, st, st + _slots(inst, inst.snapped_duration(t))) for t, st in zip(job.tasks, starts)]
    return out
