"""Physical refinements. h = post-exit clearance (Zhou-Zhong (5)), g = arrival headway at a station (their (6), Type I),
Type II = opposing departures (their appendix). LP and IP come from the compact model; the IP is re-checked by enumeration,
and the LP by the full-column master in the lines marked *. All values are minutes of delay."""
import csv, sys
from model import *
import milp, enumerate_all, master_lp

rowsout = []
def run(name, I, full=False, group=""):
    if I.tracks is None: lp = milp.solve(I, relax=True)["z"]; ip = milp.solve(I)["z"]
    else: lp = master_lp.lp(I)["z"]; ip = enumerate_all.solve(I)["z"]
    en = enumerate_all.solve(I)["z"] if I.T <= 70 else ip
    assert (ip is None) == (en is None) and (ip is None or abs(ip - en) < 1e-6), (name, ip, en)
    if full and I.tracks is None:
        f = master_lp.lp(I)["z"]; assert (f is None) == (lp is None) and (f is None or abs(f - lp) < 1e-6), (name, f, lp)
    gap = None if ip is None or lp is None else round(ip - lp, 4); rowsout.append((group, name, None if lp is None else round(lp, 4), None if ip is None else round(ip, 4), gap))
    print(f"  {name:58s} LP {lp if lp is None else round(lp,4)}  IP {ip if ip is None else round(ip,4)}  gap {gap}{' *' if full else ''}", flush=True)

one, two = (("X", 1), ("Y", 1)), (("X", 2), ("Y", 2)); G = (0, 1, 2, 5, 9, 10, 12, 15, 20)
print("A. Phase 1 model (one waiting place) + arrival headway g");
for g in G: run(f"places 1, g={g}", vary(g_arr=g), g in (5, 10), "A")
print("B. Zhou-Zhong 2007 model: no station track limit, arrival headway g (they note g >= h = 10 is typical)")
for g in G: run(f"no place limit, g={g}", vary(places=two, g_arr=g), g in (0, 5, 10), "B")
print("C. opposing departures separated too (Type I + II)")
for g in (1, 5, 10): run(f"places 1, g_arr=g_dep={g}", vary(g_arr=g, g_dep=g), g == 10, "C"); run(f"no place limit, g_arr=g_dep={g}", vary(places=two, g_arr=g, g_dep=g), False, "C")
for g in (1, 5, 10): run(f"places 1, Type II only, g_dep={g}", vary(g_dep=g), False, "C"); run(f"no place limit, Type II only, g_dep={g}", vary(places=two, g_dep=g), False, "C")
print("D. tracks instead of waiting places: a through train also needs a track (for 1 minute)")
for tr in (1, 2):
    for g in (0, 10): run(f"{tr} track(s) in all at X and Y, either may hold a train, g={g}", vary(tracks=tr, g_arr=g), False, "D")
print("E. clearance: post-exit h (start separation 10+h). h=0 is the reading 'ten minutes entry to entry'")
for h in (0, 1, 2, 5, 8, 10): run(f"places 1, g=0, h={h}", vary(clear=h), False, "E"); run(f"no place limit, g=h={h}", vary(places=two, clear=h, g_arr=h), False, "E")
print("F. their case-study ratio g=3, h=2")
run("places 1, h=2, g=3", vary(clear=2, g_arr=3), True, "F"); run("no place limit, h=2, g=3", vary(places=two, clear=2, g_arr=3), True, "F")
print("G. west release d: Phase 1 model | Zhou-Zhong g=10")
for d in range(0, 21): run(f"places 1, g=0, d={d}", vary(ready=(("E", 0), ("W", d))), False, "G1"); run(f"no place limit, g=10, d={d}", vary(ready=(("E", 0), ("W", d)), places=two, g_arr=10), False, "G2")
print("H. horizon")
for T in (50, 60, 70, 90, 120): run(f"places 1, g=0, T={T}", vary(T=T), False, "H"); run(f"no place limit, g=10, T={T}", vary(T=T, places=two, g_arr=10), False, "H")
csv.writer(open("logs/sensitivity.csv", "w")).writerows([("group", "case", "LP", "IP", "gap"), *rowsout])
