"""One new process per method and instance, sequential execution."""

import os
import sys
import csv
import json
import resource
import subprocess
from contextlib import contextmanager
from pathlib import Path
from time import perf_counter
from math import isfinite

for k in (
    "OMP_NUM_THREADS",
    "OPENBLAS_NUM_THREADS",
    "VECLIB_MAXIMUM_THREADS",
    "MKL_NUM_THREADS",
):
    os.environ[k] = "1"
import numpy as np
import highspy as hs
from rail import Search, seed, validate, UNIT
from dynamic import joint

sys.path.insert(0, "../../validation/phase2_independent")
from milp import build
from model import Inst

LIMIT = 12
SIZES = (2, 4, 6, 8, 12, 16)
METHODS = (
    "bp",
    "strong",
    "clique",
    "wheel",
    "sop",
    "combined",
    "split",
    "weak_sop",
    "milp",
    "joint",
)


class Run:
    def __init__(self, n, method):
        self.start = perf_counter()
        self.n = n
        self.T = 2 * n + 4
        self.method = method
        self.plan = seed(n)
        self.ub = validate(self.plan, n, self.T)
        self.lb = self.active = 0
        self.other = self.ub * UNIT
        self.data = dict(
            n=n,
            method=method,
            horizon=self.T,
            root=None,
            root_stages=[],
            nodes=0,
            pricing=0,
            conditional_scans=0,
            probes=0,
            rounds=0,
            separation=0,
            odd_calls=0,
            cut_s=0,
            sop_s=0,
            cuts=[],
            trajectory=[[0, 0, self.ub]],
            rmp=[],
            tree=[],
            status="running",
        )
        self.cert = {}
        self.tag = f"{n:02}_{method}"

    def elapsed(self):
        return perf_counter() - self.start

    @contextmanager
    def timer(self, name):
        t = perf_counter()
        try:
            yield
        finally:
            self.data[name] += perf_counter() - t

    def check(self):
        if self.elapsed() > LIMIT:
            raise TimeoutError

    def update(self, key):
        self.active = max(self.active, key)
        new = min(self.active, self.other, self.ub * UNIT)
        if new > self.lb:
            self.lb = new
            self.data["trajectory"].append([self.elapsed(), new / UNIT, self.ub])

    def priced(self, branch, cert):
        key = tuple(map(tuple, branch))
        if key not in self.cert or cert["lb"] > self.cert[key]["lb"]:
            self.cert[key] = dict(domain=branch, **cert)
        if self.current == branch:
            self.update(cert["lb"])

    def finish(self):
        self.data["status"] = "optimal"
        self.lb = self.ub * UNIT
        self.data["trajectory"].append([self.elapsed(), self.ub, self.ub])

    def hard(self):
        self.data["root"] = 0
        self.data["layers"] = []

        def record(t, count, value):
            self.data["layers"].append([t, count, value])
            self.update(value * UNIT)

        z = joint(self.n, self.T, self.ub, self.check, record)
        assert z == self.ub
        self.finish()

    def compact(self):
        names = [
            "E" + str(i // 2 + 1) if i % 2 == 0 else "W" + str(i // 2 + 1)
            for i in range(self.n)
        ]
        inst = Inst(
            ready=tuple(zip(names, range(self.n))),
            T=self.T,
            run=1,
            clear=1,
            g_arr=1,
            places=(("X", self.n), ("Y", self.n)),
        )
        # Charge a separate continuous solve to report the native LP before MIP cuts.
        lp, _ = build(inst, relax=True)
        lp.setOptionValue("threads", 1)
        lp.run()
        assert lp.getModelStatus() == hs.HighsModelStatus.kOptimal
        self.data["root"] = lp.getObjectiveValue()
        self.update(round(self.data["root"] * UNIT))
        h, v = build(inst)
        log = Path("logs") / (self.tag + ".log")
        log.write_text("")
        for k, val in [
            ("threads", 1),
            ("mip_rel_gap", 0.0),
            ("mip_abs_gap", 0.0),
            ("mip_feasibility_tolerance", 1e-8),
            ("log_file", str(log)),
            ("log_to_console", False),
            ("output_flag", True),
            ("mip_min_logging_interval", 0.1),
        ]:
            assert h.setOptionValue(k, val) == hs.HighsStatus.kOk
        cols = [
            v[name, k, t]
            for name, row in zip(names, self.plan)
            for k, t in enumerate(row)
        ]
        full = np.zeros(len(v))
        full[cols] = 1
        assert (
            h.setSolution(len(v), np.arange(len(v), dtype=np.int32), full)
            == hs.HighsStatus.kOk
        )

        def progress(event):
            info = event.data_out
            if isfinite(info.mip_dual_bound):
                self.update(round(info.mip_dual_bound * UNIT))

        h.cbMipLogging.subscribe(progress)
        h.setOptionValue("time_limit", max(0.01, LIMIT - self.elapsed()))
        h.run()
        info = h.getInfo()
        self.data.update(
            nodes=info.mip_node_count,
            solver_bound=info.mip_dual_bound,
            solver_primal=info.objective_function_value,
        )
        assert abs(info.objective_function_value - self.ub) < 1e-6
        vals = h.getSolution().col_value
        plan = [
            [t for (i, k, t), j in v.items() if i == name and vals[j] > 0.5]
            for name in names
        ]
        assert validate(plan, self.n, self.T) == self.ub
        self.data["solver_plan"] = plan
        self.update(round(info.mip_dual_bound * UNIT))
        assert self.lb / UNIT <= info.mip_dual_bound + 1e-6
        if h.getModelStatus() == hs.HighsModelStatus.kTimeLimit:
            raise TimeoutError
        assert h.getModelStatus() == hs.HighsModelStatus.kOptimal
        self.finish()

    def solve(self):
        d = self.data
        try:
            if self.method == "milp":
                self.compact()
            elif self.method == "joint":
                self.hard()
            else:
                d["tree"].append(dict(parent=None, status="queued", lb=0))
                Search(self.n, self.T, self.method, self).solve()
        except TimeoutError:
            d["status"] = "timeout"
        except MemoryError as e:
            assert str(e) == "layer guard"
            d["status"] = "state_limit"
        assert self.ub == validate(self.plan, self.n, self.T)
        d.update(
            ub=self.ub,
            lb=self.lb / UNIT,
            plan=self.plan,
            elapsed=self.elapsed(),
            rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            / (2**20 if sys.platform == "darwin" else 1024),
            dual=list(self.cert.values()),
        )
        if self.method not in ("milp", "joint"):
            root = self.cert.get(())
            if root:
                d["root"] = max(d["root"] or 0, root["lb"] / UNIT)
        d["trajectory"].append([d["elapsed"], d["lb"], self.ub])
        Path("traces", self.tag + ".json").write_text(
            json.dumps(d, separators=(",", ":"), allow_nan=False)
        )
        print(
            self.tag,
            d["status"],
            d["root"],
            d["lb"],
            self.ub,
            d["nodes"],
            d["pricing"],
            round(d["elapsed"], 4),
            flush=True,
        )


def report():
    with open("results.csv", "w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            "n method status root_min ub_min lb_min gap_pct primal_gap_pct dual_gap_pct nodes probes pricing conditional_scans rounds separation odd_calls cuts cut_s sop_s solve_s peak_MiB wall_s trace".split()
        )
        for src in sorted(Path("traces").glob("*.json")):
            d = json.loads(src.read_text())
            n = d["n"]
            ip = n * (n + 1) // 2
            out.writerow(
                [
                    n,
                    d["method"],
                    d["status"],
                    "" if d["root"] is None else round(10 * d["root"], 7),
                    10 * d["ub"],
                    round(10 * d["lb"], 7),
                    round(100 * (d["ub"] - d["lb"]) / d["ub"], 6),
                    round(100 * (d["ub"] - ip) / ip, 6),
                    round(100 * (ip - d["lb"]) / ip, 6),
                    *(
                        d[k]
                        for k in (
                            "nodes",
                            "probes",
                            "pricing",
                            "conditional_scans",
                            "rounds",
                            "separation",
                            "odd_calls",
                        )
                    ),
                    len(d["cuts"]),
                    *(round(d[k], 6) for k in ("cut_s", "sop_s", "elapsed", "rss")),
                    d.get("wall_s", ""),
                    str(src),
                ]
            )


if __name__ == "__main__":
    if len(sys.argv) == 3:
        Run(int(sys.argv[1]), sys.argv[2]).solve()
    elif len(sys.argv) == 2 and sys.argv[1] == "report":
        report()
    else:
        for n in SIZES:
            for m in METHODS + (("exact_sop",) if n <= 4 else ()):
                started = perf_counter()
                subprocess.run([sys.executable, "-B", __file__, str(n), m], check=True)
                wall = perf_counter() - started
                trace = Path("traces", f"{n:02}_{m}.json")
                d = json.loads(trace.read_text())
                d["wall_s"] = round(wall, 6)
                trace.write_text(json.dumps(d, separators=(",", ":")))
        report()
