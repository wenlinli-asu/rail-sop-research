"""Phase 1. Replay T5 first, then screen the declared corridor cases with existing solvers."""
import csv
import json
import os
import platform
import sys
from math import isclose
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
sys.dont_write_bytecode = True
import highspy
import numpy as np
import scipy
from adapters.timetabling import column, make_instance, schedules
from experiments.milp import build_highs
from sop import core
from sop.apps import single_track

LOG = HERE / "logs"


def corridor(name, data, case):
    line = data["route_east"]
    run = data["run"]
    ids = list(range(len(line)))
    jobs = [(k, t, [(i, run) for i in (ids if k.startswith("E") else ids[::-1])])
            for k, t in case["ready"].items()]
    inst = make_instance(name, jobs, headway=data["clearance"])
    cols = []
    for job in inst.jobs:
        for starts, delay in schedules(inst, job, horizon=case["horizon"]):
            waits = [starts[0] - job.release_min] + [b-a-run for a, b in zip(starts, starts[1:])]
            if any(w % case["step"] for w in waits):
                continue
            if case["max_departure_delay"] is not None and waits[0] > case["max_departure_delay"]:
                continue
            if case["max_dwell"] is not None and max(waits[1:]) > case["max_dwell"]:
                continue
            base = column(inst, job, starts, delay)
            usage = [((line[i], t), v) for (_, i, t), v in base.h]
            for task, a, b in zip(job.tasks, starts, starts[1:]):
                station = line[task.resource_id][1 if job.train_id.startswith("E") else 0]
                usage.extend(((station, t), 1) for t in range(a + run, b))
            cols.append(core.Column(job.train_id, float(delay), h=tuple(usage), name=base.name))
    rows = sorted({key for col in cols for key, _ in col.h})
    assert {c.k for c in cols} == set(case["ready"])
    return core.Problem(name, cols, caps={r: case["waiting_places"].get(r[0], 1) for r in rows})


def solve(name, p):
    record = dict(case=name, columns={k: len(cols) for k, cols in p.by_k.items()}, rows=len(p.R))
    z, x, mu = core.dw_lp(p)
    if x is None:  # dw_lp uses the same sentinel for all non-optimal statuses
        h = build_highs(p, integer=False)
        h.run()
        assert h.getModelStatus() == highspy.HighsModelStatus.kInfeasible
        record.update(lp_status="Infeasible", lp=None, ip=None, ip_status="Infeasible by LP")
        return record
    lr, _ = core.lagrangian(p, mu)
    assert isclose(z, lr, abs_tol=1e-7)
    record.update(lp_status="Optimal", lp=z, lr=lr,
                  support={p.cols[j].name: float(w) for j, w in x.items()},
                  prices=sorted([*p.R[i][1], float(u)] for i, u in enumerate(mu) if u > 1e-9))
    if name == "T5":
        v, sel, stats = core.exact(p)
        assert not stats["timed_out"] and p.feasible(sel) and v == z == 22
        record.update(ip_status="Optimal", ip=v, integer=[p.cols[j].name for j in sel], exact=stats)
    else:
        # Existing path model only. Keep the solver's bound separate from the schedule cost.
        h = build_highs(p)
        h.setOptionValue("mip_rel_gap", 0.0)
        h.setOptionValue("mip_abs_gap", 0.0)
        h.setOptionValue("log_to_console", False)
        h.setOptionValue("output_flag", True)
        logfile = LOG / f"{name}.log"
        logfile.write_text("")
        h.setOptionValue("log_file", str(logfile))
        h.run()
        status = h.getModelStatus()
        if status == highspy.HighsModelStatus.kInfeasible:
            record.update(ip_status="Infeasible", ip=None)
        else:
            assert status == highspy.HighsModelStatus.kOptimal
            sel = [j for j, w in enumerate(h.getSolution().col_value) if w > 0.5]
            v = p.objective(sel)
            bound = h.getInfo().mip_dual_bound
            assert p.feasible(sel) and isclose(bound, v, abs_tol=1e-7) and z <= v + 1e-7
            record.update(ip_status="Optimal", ip=v, solver_best_bound=bound,
                          integer=[p.cols[j].name for j in sel])
    return record


if __name__ == "__main__":
    LOG.mkdir(exist_ok=True)
    data = json.loads((HERE / "cases.json").read_text())
    print(platform.python_version(), np.__version__, scipy.__version__, highspy.Highs().version(),
          "PYTHONHASHSEED", os.getenv("PYTHONHASHSEED"))
    with (LOG / "solutions.jsonl").open("w") as raw, (HERE / "comparison.csv").open("w") as table:
        writer = csv.writer(table, lineterminator="\n")
        writer.writerow(["case", "columns", "rows", "LP_status", "LP", "LR", "IP_status", "IP",
                         "solver_best_bound", "IP_minus_LP"])
        for name in ["T5", *data["cases"]]:
            p = single_track.build() if name == "T5" else corridor(name, data, data["defaults"] | data["cases"][name])
            r = solve(name, p)
            print(json.dumps(r, allow_nan=False), file=raw, flush=True)
            row = [name, len(p.cols), len(p.R), r["lp_status"], r["lp"], r.get("lr"), r["ip_status"],
                   r["ip"], r.get("solver_best_bound"), None if r["ip"] is None else r["ip"] - r["lp"]]
            writer.writerow(row)
            print(*row, flush=True)
