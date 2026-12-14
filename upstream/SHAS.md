# Upstream repositories (git submodules pinned to these commits; read-only; nothing edited, nothing built inside them)

Get them with `git submodule update --init` (or `git clone --recurse-submodules`). This repository does not copy any of their source.

| Repo | URL | Commit (HEAD of main) | Date | Licence |
|---|---|---|---|---|
| second-order-pricing | https://github.com/asu-trans-ai-lab/second-order-pricing | `72a2e4aec62296e89e86d61ab672b80cf78c7d96` ("Version 8.10 (10 December 2026)", the only commit) | 2026-12-12 23:06 -0700 | Code MIT, text CC BY 4.0. **Both are marked "placeholder, to be confirmed by the author"** (LICENSE, LICENSE-docs, README §Licence) |
| sop-vrptw-routeopt | https://github.com/asu-trans-ai-lab/sop-vrptw-routeopt | `e42766570334fdc5ab8f01b07dd4ceb573cdb11f` ("Teach the method first; results after", 3 commits) | 2026-12-12 23:14 -0700 | GPL-3.0 for the whole repo (LICENSE; source/COPYING; RouteOpt is GPL-3.0). The RouteOpt binaries (`ro/`) are not included |

Check: `git -C upstream/<repo> rev-parse HEAD` and `git -C upstream/<repo> status` (should be clean).
The VRPTW tools are compiled into `experiments/E0_reproduction/vrptw/bin/` (git-ignored), not inside the submodule.

## second-order-pricing vs the V8.10.1 package (the author's distributed copy, checked locally)

Comparison of the public repository with the `repository/` folder of the V8.10.1 package (`diff -rq`):

* `sop/core.py`: **byte-identical** (`cmp` passes).
* `sop/`: identical except 3 non-code lines: `apps/blocking4.py` docstring ("Zhou's lecture" -> "a lecture");
  `figures/v6/fig_v2_K.py`, `fig_v2_bowl.py`: a default output path (absolute in V8.10.1 -> a relative name).
* `experiments/`: identical except `large_scale/large_scale_v86.py`, whose default `SOP_V3` path is absolute in
  V8.10.1 and relative in the public repo; the package copy also holds run outputs and data that are not in the
  public repo.
* The package's other copy, `SOP_V3_package/code/sop/core.py`, differs from upstream only in the module docstring
  (Chinese labels -> English); with comments and docstrings stripped the code is the same.

**Verdict: same code.** The public repo is the V8.10.1 package's `repository/` with machine-specific paths removed
and one docstring reworded; no algorithmic change.
