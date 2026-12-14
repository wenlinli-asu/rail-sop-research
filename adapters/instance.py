"""Timetabling instance model and JSON loader (new code, written for this repository).

It reads the JSON format of our earlier, private cell-timetabling prototype (the `case0x_*.json` teaching benchmarks;
see benchmarks/timetabling/README.md) and reproduces the few rules of that prototype that the adapter relies on:

* time is on a grid of `time_step_min`; durations, releases and the headway are rounded UP to the grid;
* a headway <= 1e-9 counts as zero;
* a train (job) is a fixed chain of tasks, each task occupies one cell (`resource_id`) for `duration_min`.

The interface (Instance / JobSpec / TaskSpec, load_instance, snap_up, snapped_duration, effective_headway_min, job)
matches the one the adapter used before, so results are unchanged. No code of the earlier prototype is copied here.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass, field
from pathlib import Path

EPS = 1e-9


@dataclass(frozen=True)
class TaskSpec:
    resource_id: int
    duration_min: float
    name: str = ""

    def __post_init__(self):
        if self.resource_id < 0: raise ValueError("resource_id must be nonnegative")
        if not (math.isfinite(self.duration_min) and self.duration_min > 0): raise ValueError("duration must be positive")


@dataclass(frozen=True)
class JobSpec:
    train_id: str
    release_min: float
    tasks: tuple
    train_type: str = "HOM"

    def __post_init__(self):
        if not self.train_id: raise ValueError("train_id is required")
        if not (math.isfinite(self.release_min) and self.release_min >= 0): raise ValueError("release must be >= 0")
        if not self.tasks: raise ValueError("a train needs at least one task")


@dataclass(frozen=True)
class Instance:
    name: str
    jobs: tuple
    time_step_min: float = 1.0
    safety_headway_min: float = 3.0
    metadata: dict = field(default_factory=dict)

    def __post_init__(self):
        if len({j.train_id for j in self.jobs}) != len(self.jobs): raise ValueError("train ids must be unique")
        if not self.time_step_min > 0: raise ValueError("time_step_min must be positive")
        if self.safety_headway_min < 0: raise ValueError("headway must be >= 0")

    def snap_up(self, value: float) -> float:
        if value <= EPS: return 0.0
        return math.ceil(value / self.time_step_min - EPS) * self.time_step_min

    def snapped_duration(self, task: TaskSpec) -> float:
        return self.snap_up(task.duration_min)

    @property
    def effective_headway_min(self) -> float:
        return 0.0 if self.safety_headway_min <= EPS else self.snap_up(self.safety_headway_min)

    @property
    def free_run_total(self) -> float:
        return sum(self.snapped_duration(t) for j in self.jobs for t in j.tasks)

    def job(self, train_id: str) -> JobSpec:
        for j in self.jobs:
            if j.train_id == train_id: return j
        raise KeyError(train_id)


def load_instance(path) -> Instance:
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    jobs = tuple(JobSpec(str(j["train_id"]), float(j.get("release_min", 0.0)),
                         tuple(TaskSpec(int(t["resource_id"]), float(t["duration_min"]), str(t.get("name", "")))
                               for t in j["tasks"]),
                         str(j.get("train_type", "HOM"))) for j in d["jobs"])
    return Instance(name=str(d.get("name", Path(path).stem)), jobs=jobs, time_step_min=float(d.get("time_step_min", 1.0)),
                    safety_headway_min=float(d.get("safety_headway_min", 3.0)), metadata=dict(d.get("metadata", {})))
