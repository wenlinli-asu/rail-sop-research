#!/bin/bash
# New (ours): the two steps of upstream run_sop.sh (nocut mode), for macOS, with binaries built outside the clone.
# upstream run_sop.sh uses GNU `timeout` and `date +%s.%N`, which macOS lacks; the steps and flags are the same:
#   route_list <inst> <N> <root> <list> --ng 12 --max-labels 40000000 --time-limit 600
#   route_item_dp <list> --prune --time-limit 600
# Builds the two tools into bin/ on first use (bin/ and out/ are git-ignored):  clang++ -O3 -march=native -std=c++17 -o bin/route_list     ../../../upstream/sop-vrptw-routeopt/ours/src/route_list.cpp
#                clang++ -O3 -march=native -std=c++17 -o bin/route_item_dp  ../../../upstream/sop-vrptw-routeopt/ours/src/route_item_dp.cpp
# Usage: bash run_r112_macos.sh [N=25] [INSTANCE=R112]
set -e
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PKG="$HERE/../../../upstream/sop-vrptw-routeopt"
N=${1:-25}; I=${2:-R112}
OUT="$HERE/out/n$N"; mkdir -p "$OUT"
CXX=${CXX:-$(command -v clang++ || command -v g++)}
mkdir -p "$HERE/bin"
for t in route_list route_item_dp; do
    [ -x "$HERE/bin/$t" ] || "$CXX" -O3 -march=native -std=c++17 -o "$HERE/bin/$t" "$PKG/ours/src/$t.cpp"
done
L="$OUT/${I}_routes.txt"
s=$(python3 -c 'import time;print(time.time())')
"$HERE/bin/route_list" "$PKG/data/n$N/$I.txt" "$N" "$PKG/inputs/root_lp/n$N/$I.txt" "$L" --ng 12 --max-labels 40000000 --time-limit 600 \
    > "$OUT/${I}_list.json" 2> "$OUT/${I}_list.err"
e=$(python3 -c 'import time;print(time.time())'); echo "list_wall $(python3 -c "print('%.3f' % ($e-$s))")" >> "$OUT/${I}_list.err"
s=$(python3 -c 'import time;print(time.time())')
"$HERE/bin/route_item_dp" "$L" --prune --time-limit 600 > "$OUT/${I}_dp.txt" 2>&1
e=$(python3 -c 'import time;print(time.time())'); echo "dp_wall $(python3 -c "print('%.3f' % ($e-$s))")" >> "$OUT/${I}_dp.txt"
echo "== ours";     cat "$OUT/${I}_list.json"; grep -E '^(ub|routes_read|dp_nodes|best_true_cost)' "$OUT/${I}_dp.txt"
echo "== reported"; cat "$PKG/logs/nocut_n$N/${I}_list.json"; grep -E '^(ub|routes_read|dp_nodes|best_true_cost)' "$PKG/logs/nocut_n$N/${I}_dp.txt"
