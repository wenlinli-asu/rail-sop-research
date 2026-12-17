"""Rebuild the B2 teaching plates using the verified certificates."""

from pathlib import Path
import json
from itertools import combinations
from fractions import Fraction as F
import matplotlib as mpl

mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import numpy as np

base = Path(__file__).resolve().parent
out = base / "output/pdf"
out.mkdir(exist_ok=True, parents=True)
load = lambda file: json.loads((base / "certificates" / f"{file}.json").read_text())
e = load("integer")["enumeration"]
m = load("master")
trains = ["E1", "E2", "W1", "W2"]
palette = ["#194E97", "#098280", "#BD472B", "#985A04"]
ink, gray, pale, green = "#132E44", "#496174", "#EAF1F5", "#006E62"
mpl.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "pdf.fonttype": 42})
paths = [(i, p) for i, r in enumerate([0, 2, 1, 3]) for p in combinations(range(r, 12), 3)]
weights = {k: F(v) for k, v in m["clique"]["support"]}


def text(x, y, s, size=11, color=ink, bold=False, align="left"):
    fig.text(
        x,
        y,
        s,
        va="center",
        ha=align,
        fontsize=size,
        color=color,
        weight="bold" if bold else "normal",
        linespacing=1.45,
    )


def page(n, title, note):
    global fig
    fig = plt.figure(figsize=(13, 8.5))
    text(
        0.055,
        0.948,
        "RAIL OPERATIONS     /     B2                                          SINGLE TRACK     •     PHASE 3A",
        10,
        green,
        True,
    )
    text(0.945, 0.948, f"{n}   /   4", 10, gray, True, "right")
    text(0.055, 0.88, title, 23, ink, True)
    text(0.055, 0.827, note, 11.5, gray)


def save(stem):
    pdf.savefig(fig)
    fig.savefig(base / (stem + ".png"), dpi=130)
    plt.close(fig)


def grid(rect, last, minor=False):
    ax = fig.add_axes(rect)
    ax.set(
        xlim=(-1, last + 1),
        ylim=(-0.2, 3.2),
        yticks=range(4),
        yticklabels=list("AXYB"),
        xticks=range(0, last + 1, 20 if minor else 10),
    )
    ax.axhspan(1, 2, color=pale)
    ax.grid(color="#C9D6DF", lw=0.7)
    ax.tick_params(length=0, colors=gray, labelsize=9 if minor else 10)
    ax.spines[:].set_visible(False)
    return ax


def draw(ax, i, p, w=1):
    x = [t for a in p for t in (a * 10, a * 10 + 10)]
    y = [0, 1, 1, 2, 2, 3]
    ax.plot(
        x,
        y if i < 2 else y[::-1],
        color=palette[i],
        lw=3 if w == 1 else 8 * w,
        marker="o",
        ms=5 if w == 1 else 0,
        alpha=1 if w == 1 else 0.76,
    )


with PdfPages(out / "B2.pdf", metadata={"CreationDate": None}) as pdf:
    page(
        1,
        "Four trains, two passing stations and a gap after clique cuts",
        "Ten-minute runs, ten minutes of post-exit clearance and ten minutes between station arrivals. All times are in minutes.",
    )
    text(0.055, 0.764, "Integer optimum     /     100 minutes of delay", 15, green, True)
    schedule = [[0, 1, 6], [2, 7, 8], [2, 3, 4], [4, 5, 6]]
    assert schedule in e["optima"]
    ax = grid([0.076, 0.44, 0.568, 0.27], 100)
    for i, p in enumerate(schedule):
        draw(ax, i, p)
    for x, y in [(30, 2), (50, 2), (40, 1), (60, 1)]:
        ax.plot(x, y, "o", color=ink, ms=8, mec="white", mew=1)
    text(0.696, 0.699, "Train      Ready      Starts in route order      Delay", 10, gray, True)
    for i, (p, r) in enumerate(zip(schedule, [0, 2, 1, 3])):
        y = 0.652 - i * 0.042
        text(0.696, y, trains[i], 11, palette[i], True)
        text(0.765, y, str(10 * r), 11, ink, False, "right")
        text(0.84, y, " / ".join(str(10 * v) for v in p), 11, ink, False, "center")
        text(0.93, y, str(10 * (p[-1] - r - 2)), 11, ink, True, "right")
    text(0.696, 0.452, "The westbound pair passes E1 at Y\nand E2 at X. Dots mark the four meets.", 10.5, gray)
    text(0.055, 0.354, "Complete clique LP     /     91⅔ minutes of delay", 15, green, True)
    text(
        0.055,
        0.309,
        "Each panel shows one train’s path mixture. Line width indicates ⅙ or ⅓ per path. Coincident runs overlap.",
        11,
        gray,
    )
    for i in range(4):
        x = 0.071 + i * 0.226
        text(x, 0.263, trains[i] + "     " + ("A → B" if i < 2 else "B → A"), 11, palette[i], True)
        ax = grid([x, 0.093, 0.192, 0.142], 100, True)
        for k, w in weights.items():
            if paths[k][0] == i:
                draw(ax, i, paths[k][1], float(w))
    text(
        0.5,
        0.035,
        "Time from start (min)   •   The 120-minute horizon extends beyond the last movement drawn.",
        10,
        gray,
        False,
        "center",
    )
    save("timetable")

    page(
        2,
        "The six paths that expose the remaining conflict",
        "An edge joins paths that cannot both be selected. Each circle gives the path ID and its fractional weight.",
    )
    text(0.055, 0.745, "A five-cycle with a common neighbor", 15, green, True)
    wheel = m["graph"]["wheel"]
    rim, hub = wheel["rim"], wheel["hub"]
    ax = fig.add_axes([0.042, 0.301, 0.395, 0.408])
    ax.set_aspect("equal")
    ax.axis("off")
    theta = np.pi / 2 + np.arange(6) * 2 * np.pi / 5
    v = np.column_stack((np.cos(theta), np.sin(theta)))
    ax.plot(*v.T, color=ink, lw=2)
    for x, y in v[:-1]:
        ax.plot([0, x], [0, y], color="#8FADBE", lw=1.8)
    for j, (x, y) in zip(rim + [hub], list(v[:-1]) + [(0, 0)]):
        ax.add_patch(plt.Circle((x, y), 0.215, color=palette[paths[j][0]], zorder=3))
        ax.text(x, y, f"{j}\n{weights[j]}", color="white", weight="bold", ha="center", va="center", fontsize=10)
    ax.set(xlim=(-1.24, 1.24), ylim=(-1.12, 1.26))
    text(0.055, 0.252, "Rim mass  3/2      +      twice hub mass  2/3", 12, ink, True)
    text(0.055, 0.19, "13/6  >  2", 20, palette[2], True)
    text(
        0.055,
        0.11,
        "Choosing the hub excludes every rim path.\nOtherwise at most two rim paths fit. Every clique\npasses, but the wheel inequality fails by 1/6.",
        11,
        gray,
    )
    text(0.51, 0.745, "Exact augmented bounds", 15, green, True)
    ax = fig.add_axes([0.552, 0.35, 0.373, 0.33])
    for xx, yy, label, c in [
        ([0, 0.5, 1, 2], [80, 95, 100, 100], "Optimized prices", green),
        ([0, 1, 2], [80, 100, 100], "Balanced LP prices", palette[0]),
        ([0, 2], [80, 100], "Returned LP prices", palette[2]),
    ]:
        ax.plot(xx, yy, lw=2.6, marker="o", color=c, label=label, ls="--" if c == palette[0] else "-")
    ax.axhline(275 / 3, color=gray, ls=":", lw=2)
    ax.text(1.97, 90.2, "All cliques   91⅔", ha="right", fontsize=10, color=gray)
    ax.set(xticks=[0, 0.5, 1, 1.5, 2], yticks=[80, 85, 90, 95, 100], xlim=(-0.03, 2.03), ylim=(79, 102))
    ax.spines[["right", "top"]].set_visible(False)
    ax.set_ylabel("Lower bound (min)")
    ax.set_xlabel("Normalized penalty p")
    ax.legend(loc="lower right", frameon=False, fontsize=9)
    text(0.51, 0.226, "The starting LP value does not determine the threshold.", 11.4, ink, True)
    text(
        0.51,
        0.132,
        "Both LP price vectors start at 80. One reaches 100 at 1,\nthe other at 2. Optimizing prices at each penalty first beats\nthe clique LP just above 7/18. Bound evaluation costs\nare outside this mathematical comparison.",
        11,
        gray,
    )
    save("structure")

    page(
        3,
        "One decision proves the 100-minute minimum",
        "On the ten-minute grid, both child LPs have a matching integer timetable. The triples below give starts in minutes.",
    )
    text(0.5, 0.746, "Does E1 enter XY at minute 10?", 16, ink, True, "center")
    text(0.5, 0.705, "Root LP   80       /       With all cliques   91⅔", 11, gray, False, "center")
    for x, label, note, section, reason, witness in [
        (0.277, "No", "No other train can reach XY before minute 20.", "XY",
         "Each train needs at least ten more minutes\nto start its last section after it enters XY.",
         "E1   0 / 60 / 70       E2   70 / 80 / 90\nW1 10 / 20 / 30      W2   30 / 40 / 50"),
        (0.723, "Yes", "E1 arrives at Y at minute 20. W1 cannot also\narrive then, so it cannot enter YB at minute 10.", "YB",
         "YB is last for both eastbound trains. Each westbound\ntrain needs at least 20 minutes to start its last section.",
         "E1   0 / 10 / 60       E2   20 / 70 / 80\nW1 20 / 30 / 40      W2   40 / 50 / 60"),
    ]:
        fig.add_artist(plt.Line2D([0.5, x], [0.679, 0.614], color="#83A4B6", lw=1.7))
        text(x, 0.58, f"{label}     /     Earliest {section} entry ≥ 20", 14, green, True, "center")
        text(x, 0.51, note, 10.8, gray, False, "center")
        text(x, 0.435, f"Sum of {section} starts ≥ 20 + 40 + 60 + 80 = 200", 11.3, ink, True, "center")
        text(x, 0.365, reason, 10.6, gray, False, "center")
        text(x, 0.282, "Delay ≥ 200 + 40 − 140 = 100", 13, green, True, "center")
        text(x, 0.203, witness, 11.5, ink, False, "center")
    text(0.055, 0.109, "Why this also bounds each child LP", 12, green, True)
    text(0.055, 0.058, "For any allowed section start, add 60, 40 or 20 if its protection covers minute 30, 50 or 70, respectively.\nThe result is at least 80 per train. Unit capacities limit the total added to 120, leaving 4 × 80 − 120 = 200.", 10.8, gray)
    save("split")

    page(
        4,
        "A complete proof by order on the middle section",
        "These are disjoint cases from enumeration. Each leaf gives a middle-section order and the least feasible delay in minutes.",
    )
    text(
        0.5,
        0.746,
        "All orders     •     390,898 feasible timetables     •     minimum 100",
        14,
        ink,
        True,
        "center",
    )
    for i, tr in enumerate(trains):
        x = 0.155 + i * 0.23
        branch = [(order.split(), z * 10) for order, _, z in e["by_order"] if order.startswith(tr)]
        fig.add_artist(plt.Line2D([0.5, x], [0.718, 0.653], color="#A4BBC9", lw=1.3))
        text(x, 0.613, f"{tr} first     ≥ {min(z for _,z in branch)}", 13, palette[i], True, "center")
        for j, (order, z) in enumerate(branch):
            y = 0.55 - j * 0.065
            fig.add_artist(
                plt.Rectangle(
                    (x - 0.103, y - 0.026), 0.206, 0.052, fc="#DCF2E9" if z == 100 else pale, ec="none", zorder=0
                )
            )
            text(x - 0.092, y, "  ".join(order), 10.4, ink)
            text(x + 0.091, y, str(z), 11, green if z == 100 else ink, True, "right")
    text(
        0.055,
        0.137,
        "Seven orders attain 100 minutes. Together they contain 24 optimal schedules on the ten-minute grid.",
        12,
        green,
        True,
    )
    text(
        0.055,
        0.078,
        "The diagram partitions the exhaustive search. HiGHS separately reported one processed node in each compact MILP solve.\nIts internal cuts, restarts and subproblems are recorded in the native logs.",
        10.8,
        gray,
    )
    save("orders")
