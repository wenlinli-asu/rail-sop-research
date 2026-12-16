"""Independent certificate replay using only the standard library. No joint search."""
from collections import Counter
from fractions import Fraction
from itertools import combinations_with_replacement, product
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent


def menus(name, case):
    """Build *individual* paths by cumulative delays, with absolute half-open intervals."""
    if name == "T5":
        for k, ready in {"u1": 0, "u2": 3, "d1": 1, "d2": 6}.items():
            first, last = ("AX", "XB") if k[0] == "u" else ("XB", "AX")
            for d, w in product(range(0, 13, 2), range(0, 9, 2)):
                s = ready + d
                yield k, f"{k}:delay{d}:dwell{w}", d+w, [
                    (first, s, s+6), ("X", s+5, s+5+w), (last, s+5+w, s+11+w)]
        return
    for k, ready in case["ready"].items():
        line = ["AX", "X", "XY", "Y", "YB"]
        if k.startswith("W"):
            line.reverse()
        delays = range(0, case["horizon"] - ready - 30 + 1, case["step"])
        for i, j, l in combinations_with_replacement(delays, 3):
            if case["max_departure_delay"] is not None and i > case["max_departure_delay"]:
                continue
            if case["max_dwell"] is not None and max(j-i, l-j) > case["max_dwell"]:
                continue
            a, b, c = ready+i, ready+10+j, ready+20+l
            spans = [(a, a+20), (a+10, b), (b, b+20), (b+10, c), (c, c+20)]
            yield k, f"{k}:s={(a, b, c)}", l, [(r, *s) for r, s in zip(line, spans)]


def cost(paths, weights, caps):
    total, mass, load = 0, Counter(), Counter()
    for path, weight in weights.items():
        assert weight > 0
        k, delay, spans = paths[path]
        mass[k] += weight
        total += weight * delay
        for r, start, end in spans:
            for t in range(start, end):
                load[r, t] += weight
    assert mass == {k: 1 for k, _, _ in paths.values()}
    assert all(q <= caps.get(r, 1) for (r, _), q in load.items())
    return total


def dual(paths, prices, caps):
    assert all(u >= 0 for _, _, u in prices)
    minima = {}
    for k, delay, spans in paths.values():
        pc = delay + sum(u for resource, t, u in prices
                         if any(resource == r and start <= t < end for r, start, end in spans))
        minima[k] = min(pc, minima.get(k, pc))
    return sum(minima.values()) - sum(u * caps.get(r, 1) for r, _, u in prices)


def infeasible(name, paths):
    # Each train must hit a listed row, or a forced row of the other train eliminates a path.
    if name in ("by49", "third_train"):
        times = [29] if name == "by49" else [29, 49]
        assert len({k for k, _, _ in paths.values()}) > len(times)
        assert all(any(b <= t < e for t in times) for _, _, spans in paths.values()
                   for r, b, e in spans if r == "XY")
    else:
        assert name == "T5_menu"
        for t in range(29, 44, 2):
            k, row = ("W", "YB") if t % 4 == 1 else ("E", "XY")
            for path, (train, _, spans) in list(paths.items()):
                covers = any(r == row and b <= t < e for r, b, e in spans)
                if train == k:
                    assert covers
                elif covers:
                    del paths[path]
        assert not any(k == "W" for k, _, _ in paths.values())


def main():
    if not __debug__:
        raise SystemExit("Run without -O")
    data = json.loads((HERE / "cases.json").read_text())
    assert (data["run"], data["clearance"], data["route_east"]) == (10, 10, ["AX", "XY", "YB"])
    rows = [json.loads(line, parse_float=Fraction) for line in (HERE / "logs/solutions.jsonl").read_text().splitlines()]
    assert [r["case"] for r in rows] == ["T5", *data["cases"]]
    for r in rows:
        name = r["case"]
        case = data["defaults"] | data["cases"].get(name, {})
        caps = {"X": 2} if name == "T5" else case["waiting_places"]
        paths = {p: (k, d, s) for k, p, d, s in menus(name, case)}
        assert Counter(k for k, _, _ in paths.values()) == r["columns"]
        if r["lp"] is None:
            assert r["ip"] is None
            infeasible(name, paths)
            print(name, "LP infeasibility certified")
            continue
        lp = cost(paths, r["support"], caps)
        assert lp == dual(paths, r["prices"], caps) == r["lr"] == r["lp"]
        ip = cost(paths, Counter(r["integer"]), caps)
        assert ip == r["ip"] == r.get("solver_best_bound", ip)
        # Independent lower bounds proved in README, using the two possible orders.
        if name in ("offset5", "meet10", "extra_X", "fixed_starts"):
            assert ip == 20 + case["ready"]["W"] and caps["Y"] == 1
        else:
            assert ip == lp
        print(name, "LP = LR", lp, "integer", ip)
        if name == "meet10":
            w = json.loads((HERE / "witnesses.json").read_text())[name]
            support = {f"{k}:s={tuple(s)}": Fraction(w["weight_per_path"])
                       for k, alternatives in w["fractional"].items() for s in alternatives}
            integer = {f"{k}:s={tuple(s)}": 1 for k, s in w["integer"].items()}
            assert cost(paths, support, caps) == dual(paths, w["prices"], caps) == lp == 20
            assert cost(paths, integer, caps) == ip == 30
            print("  hand certificates verified on", len(paths), "individual paths")


if __name__ == "__main__":
    main()
