"""Teaching story and actual solver trees. Run after bench.py and both audits."""

import json
import math
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor

W, H = 840, 590
pdf = canvas.Canvas("output/pdf/phase3b.pdf", pagesize=(W, H), invariant=1)
pdf.setTitle("Case B2 | Four trains and a choice at Y")
ink, light, muted, teal, red, blue, amber = (
    "#132E44",
    "#E5EFF3",
    "#476174",
    "#007967",
    "#B03D32",
    "#225EAB",
    "#986314",
)
trace = lambda n, m: json.loads(Path(f"traces/{n:02}_{m}.json").read_text())


def tx(x, y, s, size=12, color=ink, bold=False, align="left"):
    pdf.setFont("Helvetica-Bold" if bold else "Helvetica", size)
    pdf.setFillColor(HexColor(color))
    fn = {
        "left": pdf.drawString,
        "right": pdf.drawRightString,
        "center": pdf.drawCentredString,
    }[align]
    for j, line in enumerate(str(s).split("\n")):
        fn(x, H - y - 1.36 * size * j, line)


def line(a, b, x, y, color=light, w=1):
    pdf.setStrokeColor(HexColor(color))
    pdf.setLineWidth(w)
    pdf.line(a, H - b, x, H - y)


def header(i, title, sub):
    tx(
        40,
        36,
        "RAIL OPERATIONS     /     PHASE 3B                                        CASE B2",
        10,
        teal,
        True,
    )
    tx(800, 36, f"{i:02}    /    06", 10, muted, True, "right")
    tx(40, 83, title, 25, ink, True)
    tx(40, 107, sub, 12, muted)
    line(40, 125, 800, 125)


def finish(note):
    line(40, 546, 800, 546)
    tx(40, 565, note, 9.5, muted)
    pdf.showPage()


def mid(x, y, s, size=12, col=ink, bold=False):
    tx(x, y, s, size, col, bold, "center")


def table(x, y, widths, heads, rows, dy=25, size=11):
    for i, row in enumerate([heads] + rows):
        v = x
        for j, (w, s) in enumerate(zip(widths, row)):
            tx(
                v if j == 0 else v + w - 5,
                y,
                str(s),
                size,
                teal if i == 0 else ink,
                i == 0,
                "left" if j == 0 else "right",
            )
            v += w
        line(x, y + 7, v, y + 7)
        y += dy


header(
    1,
    "Four trains share a single track",
    "A and B are terminals. X and Y allow trains travelling in opposite directions to pass.",
)
colors = [blue, teal, red, amber]
names = ["E1", "E2", "W1", "W2"]
plan = [[0, 1, 6], [2, 7, 8], [2, 3, 4], [4, 5, 6]]
assert (
    plan
    in json.load(open("../phase3a_b2/certificates/integer.json"))["enumeration"][
        "optima"
    ]
)
tx(40, 161, "A feasible timetable", 16, teal, True)
for k, s in enumerate("AXYB"):
    y = 351 - k * 52
    tx(44, y + 3, s, 12, muted, True)
    line(65, y, 465, y)
for t in range(11):
    x = 65 + t * 40
    line(x, 195, x, 351)
    mid(x, 369, 10 * t, 10, muted)
for i, p in enumerate(plan):
    xy = [
        (65 + 40 * (t + u), 351 - 52 * ((leg + u) if i < 2 else (3 - leg - u)))
        for leg, t in enumerate(p)
        for u in (0, 1)
    ]
    for (x, y), (a, b) in zip(xy, xy[1:]):
        line(x, y, a, b, colors[i], 2.6)
for x, y in [(3, 2), (5, 2), (4, 1), (6, 1)]:
    pdf.setFillColor(HexColor(ink))
    pdf.circle(65 + 40 * x, H - (351 - 52 * y), 3.5, fill=1, stroke=0)
mid(265, 390, "Minutes from start", 10, muted)
tx(500, 161, "Read the three starts in route order", 14, teal, True)
table(
    502,
    193,
    [53, 57, 116, 65],
    ["Train", "Ready", "Entries", "Delay"],
    [
        [names[i], r * 10, " / ".join(str(10 * t) for t in p), 10 * (p[-1] - 2 - r)]
        for i, (p, r) in enumerate(zip(plan, [0, 2, 1, 3]))
    ],
    26,
)
tx(
    502,
    334,
    "E1 waits at Y and E2 waits at X.\nThe westbound pair passes both trains.\nThe four dots mark these meets.",
    12,
    muted,
)
tx(40, 426, "What makes two moves conflict?", 14, ink, True)
tx(
    40,
    452,
    "A run takes ten minutes. The section then stays protected for ten more, in either direction. Arrivals at X or Y must\nbe ten minutes apart. Every train may wait at its origin or at intermediate stations. All must finish by minute 120.",
    12,
)
tx(
    40,
    509,
    "Delay = arrival minus readiness minus 30 minutes per train. This timetable costs 100 minutes.",
    13,
    teal,
    True,
)
finish(
    "Physical reference    Zhou and Zhong (2007), equations (1)–(7).   /   The experiment uses ten-minute decisions and equal speeds."
)
header(
    2,
    "Price one train at a time",
    "Select one path per train. A capacity row limits each section slot and each intermediate arrival slot to one.",
)
tx(40, 158, "Seven restricted masters", 15, teal, True)
root = [v for v in trace(4, "bp")["rmp"] if not v[0]]
assert len(root) == 7
table(
    40,
    188,
    [64, 80, 91, 105],
    ["Round", "Paths", "RMP", "Lower bound"],
    [
        [i + 1, k, f"{10*z:.2f}", f"{max(0,b/1e7):.2f}"]
        for i, (_, k, z, b, _) in enumerate(root)
    ],
    26,
)
tx(420, 158, "Why the bound is valid", 15, teal, True)
tx(
    420,
    187,
    "Each master gives unit prices for the shared slots.\nFor every train, scan every allowed path and minimize\ndelay plus the prices of its claims. Sum those minima\nand subtract the total price of the available capacity.",
    12,
)
tx(
    420,
    279,
    "A costly artificial column keeps the restricted model\nsolvable. Early prices can be poor, so we also retain\nthe zero lower bound from nonnegative delay.",
    12,
)
tx(420, 363, "The final master needs 26 of 589 paths.", 13, teal, True)
tx(40, 423, "An explicit fractional timetable", 15, ink, True)
tx(
    40,
    450,
    "Give each train half weight on a free run at readiness and half on a free run 40 minutes later. Each direction uses\nat most half of any resource. Four trains lose 20 minutes each in expectation. This attains the priced bound of 80.",
    12,
)
tx(
    40,
    508,
    "The seed used in the comparison sends the eastbound convoy first. It already supplies an upper bound of 100.",
    12,
    muted,
)
finish(
    "Recorded root iterations    traces/04_bp.json   /   The restricted objective by itself does not certify a lower bound."
)
header(
    3,
    "What survives the clique cuts?",
    "A clique consists of pairwise incompatible paths. Their total weight may be at most one.",
)
tx(40, 159, "A wheel in the clique solution", 15, teal, True)
m = json.load(open("../phase3a_b2/certificates/master.json"))
wheel = m["graph"]["wheel"]
w = dict(m["clique"]["support"])
rim = wheel["rim"]
hub = wheel["hub"]
coords = [
    (
        209 + 110 * math.sin(2 * math.pi * i / 5),
        306 - 110 * math.cos(2 * math.pi * i / 5),
    )
    for i in range(5)
]
for i, (x, y) in enumerate(coords):
    line(x, y, *coords[i - 1], ink, 2)
    line(x, y, 209, 306, "#8CAAB9", 1.4)
for j, (x, y) in zip(rim + [hub], coords + [(209, 306)]):
    pdf.setFillColor(HexColor(red if j == hub else blue))
    pdf.circle(x, H - y, 21, fill=1, stroke=0)
    mid(x, y - 2, j, 11, "#FFFFFF", True)
    mid(x, y + 11, w[j], 10, "#FFFFFF")
mid(209, 453, "ID above weight   /   red hub 340", 11, muted)
tx(400, 159, "A valid inequality with a violated point", 15, teal, True)
tx(
    400,
    189,
    "If 340 runs, no rim path fits. Otherwise at most two\nnonadjacent paths fit on the five-cycle. The rim mass\nplus twice the hub mass must therefore be at most 2.",
    12,
)
tx(400, 270, "3/2  +  2 × 1/3  =  13/6  >  2", 18, red, True)
tx(400, 319, "The optimum can move", 15, teal, True)
tx(
    400,
    349,
    "Adding this inequality excludes the point. A different\nfractional timetable still costs 91.67 minutes. Even after\nseparating every odd hole and single-hub odd wheel,\nthe exact value remains 275/3 minutes.",
    12,
)
tx(
    40,
    492,
    "The final solution has 19 positive paths. A separate shortest-path test certifies every odd-cycle and wheel inequality.",
    11.7,
    ink,
    True,
)
tx(
    40,
    519,
    "An integer schedule on this grid has delay in multiples of ten. Rounding 91.67 up to 100 already closes the gap.",
    12,
    teal,
)
finish(
    "IDs use the Phase 3A certificate order.   /   Certificates and the parity-graph proof appear in CERTIFICATES.md."
)
header(
    4,
    "From a mathematical envelope to a timed algorithm",
    "SOP minimizes over entire train choices and integer slacks. Every feasible timetable can make its residual zero.",
)
tx(40, 162, "Best possible physical-row prices", 15, teal, True)
X = lambda p: 64 + 310 * p
Y = lambda q: 345 - (q - 80) * 7.1
for q in (80, 85, 90, 95, 100):
    line(64, Y(q), 374, Y(q))
    tx(55, Y(q) + 4, q, 10, muted, False, "right")
for p in (0, 0.25, 0.5, 0.75, 1):
    mid(X(p), 365, p, 10, muted)
line(64, Y(275 / 3), 374, Y(275 / 3), red, 1.4)
tx(69, Y(275 / 3) - 6, "All wheels   91.67", 10, red, True)
line(64, Y(80), X(0.5), Y(95), teal, 3)
line(X(0.5), Y(95), X(1), Y(100), teal, 3)
mid(219, 388, "Normalized penalty p", 11, muted)
tx(416, 162, "Three ways to evaluate B2", 15, teal, True)
tx(
    416,
    194,
    "At p = 1 an exact time-based DP keeps counts for all\nsix directional legs plus the preceding section loads.\nThe certified augmented minimum is 100 minutes.",
    12,
)
tx(
    416,
    266,
    "A cheaper DP keeps a single section, prior starts and\nthe possibility of a Y conflict. At p = 1 it guarantees\nonly 60. The ordinary LP is stronger at 80.",
    12,
)
tx(
    416,
    339,
    "At p = 3, the same relaxed DP guarantees 100.\nThe larger penalty follows from a section price bound.\nThe calculation uses this corridor’s structure.",
    12,
)
tx(
    40,
    440,
    "The optimized envelope in minutes is the minimum of 80 + 30p, 90 + 10p and 100.",
    14,
    teal,
    True,
)
tx(
    40,
    477,
    "The best bound first exceeds the wheel LP above p = 7/18. At p = 1 an infeasible selection still ties for the minimum.\nChecking the actual schedule remains essential. Each timed method pays for its complete DP evaluation.",
    12,
)
finish(
    "For a row width of D minutes, use paper coefficient D × p with minute costs. The upstream code takes twice that coefficient."
)


header(
    5,
    "One branch settles B2",
    "Actual search records. Labels show unrounded lower bounds in minutes. The common incumbent is 100.",
)


def tree(x, title, method):
    d = trace(4, method)
    nodes = d["tree"]
    assert nodes[0]["split"] == [0, 1, 1] and len(nodes) == 3
    mid(x, 162, title, 15, teal, True)
    mid(x, 202, f"Root    {10*d['root']:.0f}", 13, ink, True)
    mid(x, 222, "E1 enters XY at minute 10?", 11, muted)
    for node in nodes[1:]:
        side = node["side"]
        v = x + (-88 if not side else 88)
        line(x, 231, v, 273, "#82A3B4", 1.5)
        mid(
            v,
            291,
            ("Yes" if side else "No") + f"    {node['lb']/1e7:.0f}",
            13,
            ink,
            True,
        )
        mid(
            v,
            310,
            "Solved child" if node["status"] == "fathomed" else "Pruned after probe",
            10.5,
            muted,
        )
    mid(
        x,
        345,
        f"{d['nodes']} processed    /    {d['probes']} probes    /    {d['pricing']} pricing calls",
        12,
        teal,
        True,
    )


tree(220, "Traditional branch-and-price", "bp")
tree(613, "Strong branching", "strong")
tx(40, 397, "Why both child LPs reach 100", 15, ink, True)
tx(
    40,
    423,
    "Choosing no forces every XY start to minute 20 or later. Choosing yes reserves the Y arrival at 20, forcing every YB start to 20 or later.\nOn the relevant section, add prices 60, 40 and 20 to protection at minutes 30, 50 and 70. Every allowed start plus\nits prices is at least 80. Capacity limits the sum of those prices to 120, so the four starts sum to at least 200.",
    12,
)
tx(
    40,
    504,
    "Reaching the last section adds at least 40 in total. Subtract 140 in free-flow last starts. The minimum is 100.",
    12.5,
    teal,
    True,
)
finish(
    "The analytical tree is separate in Phase 3A, split.png.   /   Strong branching counts both trial child solves in its runtime."
)
header(
    6,
    "The cost of closing the gap",
    "One fresh process per run. Times in milliseconds include column generation, separation, probing and DP work.",
)
methods = [
    ("Traditional B&P", "bp"),
    ("Strong branching", "strong"),
    ("Clique B&P", "clique"),
    ("Odd-hole and wheel cuts", "wheel"),
    ("Exact SOP DP", "exact_sop"),
    ("Relaxed SOP at p = 1", "weak_sop"),
    ("Relaxed SOP at p = 3", "sop"),
    ("Cuts plus relaxed SOP", "combined"),
    ("Linear split", "split"),
    ("Compact MILP", "milp"),
    ("Labelled joint DP", "joint"),
]
rows = []
for name, meth in methods:
    d = trace(4, meth)
    rows.append(
        [
            name,
            f"{10*d['root']:.2f}",
            d["nodes"] if meth != "joint" else "-",
            d["pricing"] or "-",
            f"{d['cut_s']*1000:.2f}" if d["cut_s"] else "-",
            f"{d['sop_s']*1000:.2f}" if d["sop_s"] else "-",
            f"{d['elapsed']*1000:.2f}",
        ]
    )
table(
    40,
    156,
    [220, 89, 75, 89, 91, 97, 96],
    [
        "B2 method",
        "Root (min)",
        "Nodes",
        "Calls",
        "Cuts (ms)",
        "SOP (ms)",
        "Total (ms)",
    ],
    rows,
    22.2,
    11.2,
)
tx(40, 439, "The same simple split remains exact through 16 trains.", 14, teal, True)
tx(
    40,
    467,
    "All six sizes begin with an optimal feasible convoy. The experiment measures proof cost. On this family the linear\nsplit provides the same bound as the scaled SOP relaxation. The observed times do not establish a speed advantage.",
    12,
)
tx(
    40,
    518,
    "The 16-train MILP reaches the time limit. The labelled DP reaches its state limit at 12 and 16 trains.",
    11.7,
    muted,
)
finish(
    "The MILP root is its continuous relaxation. The joint DP starts at zero.   /   Full data and process wall times are in results.csv."
)
pdf.save()
