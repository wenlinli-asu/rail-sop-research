"""Rebuild the two teaching pages from the checked meet10 witnesses."""
import json
from pathlib import Path
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import FancyBboxPatch
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
w = json.loads((HERE / "witnesses.json").read_text())["meet10"]
ink, gray, rule = "#172E42", "#435C70", "#CDD9E2"
east, west, teal = "#195BAC", "#AD4B18", "#006D62"
mpl.rcParams.update({"font.family": "DejaVu Sans", "pdf.fonttype": 42})


def text(x, y, s, size=11, color=ink, bold=False, align="left"):
    fig.text(x, y, s, fontsize=size, color=color, weight="bold" if bold else "normal",
             ha=align, va="center", linespacing=1.35)


def page(n, title, subtitle):
    global fig
    fig = plt.figure(figsize=(12, 8))
    text(.055, .95, "RAIL OPERATIONS     /     SINGLE TRACK                                        MEET10     •     PHASE 1", 10, teal, True)
    text(.945, .95, f"{n}   /   2", 10, gray, True, "right")
    text(.055, .885, title, 23, ink, True)
    text(.055, .829, subtitle, 12, gray)


def line(x, y, a, b):
    fig.add_artist(Line2D([x, a], [y, b], color=rule, lw=1.4, zorder=0.5, transform=fig.transFigure))


def panel(x, title, desc, paths):
    text(x, .75, title, 15, ink, True)
    text(x, .71, desc, 10.5, gray)
    ax = fig.add_axes([x+.025, .402, .382, .264])
    ax.axhspan(1, 2, color="#ECF3F7")
    ax.set(yticks=[0, 1, 2, 3], yticklabels=list("AXYB"), ylim=(-.16, 3.16))
    bars = fig.add_axes([x+.025, .227, .382, .092])
    bars.set(yticks=[1, 0], yticklabels=["E", "W"], ylim=(-.5, 1.5))
    for a in (ax, bars):
        a.set(xlim=(-1, 61), xticks=range(0, 61, 10))
        a.tick_params(length=0, labelsize=10, colors=gray)
        a.set_axisbelow(True)
        a.grid(axis="x", color=rule, lw=.65)
        a.spines[:].set_visible(False)
    ax.grid(axis="y", color=rule, lw=.65)
    ax.tick_params(labelbottom=False)
    for train, color, start, direction in [("E", east, 0, 1), ("W", west, 3, -1)]:
        for j, (a, b, c) in enumerate(paths[train]):
            ys = [start+direction*i for i in (0, 1, 1, 2, 2, 3)]
            ax.plot([a, a+10, b, b+10, c, c+10], ys, lw=2.6, color=color,
                    ls="--" if j else "-", marker="o", markersize=4, clip_on=False)
            row = int(train == "E")
            bars.barh(row, 20, left=b, height=.78, color=color, edgecolor="white", lw=1)
            bars.text(b+10, row, "½" if len(paths[train]) == 2 else "1",
                      color="white", ha="center", va="center", fontsize=11, weight="bold")
    if len(paths["E"]) == 1:
        ax.plot(30, 2, "o", ms=10, color=teal, mec="white", mew=1.5)
        ax.annotate("Pass at Y, 30", xy=(30, 2), xytext=(37, 1.38), color=teal, fontsize=10,
                    weight="bold", arrowprops={"arrowstyle": "-", "color": teal})
    text(x, .358, "XY   /   Protected intervals and path weights", 10, gray, True)


def box(x, y, width, height, title, body, fill="#EEF4F7"):
    fig.add_artist(FancyBboxPatch((x, y), width, height, boxstyle="round,pad=.005,rounding_size=.009",
                                  transform=fig.transFigure, fc=fill, ec="none"))
    text(x+width/2, y+height*.71, title, 12, ink, True, "center")
    text(x+width/2, y+height*.31, body, 10.4, gray, False, "center")


with PdfPages(HERE / "output/pdf/meet10.pdf", metadata={"CreationDate": None}) as pdf:
    page(1, "Why half a train saves ten minutes",
         "A–X–Y–B   •   10 min running + 10 min clearance per section   •   one waiting place at X and Y   •   finish by 60")
    text(.055, .787, "E    A → B    ready at 0", 10.5, east, True)
    text(.287, .787, "W    B → A    ready at 10", 10.5, west, True)
    text(.945, .787, "Minimize total arrival delay, in minutes", 10.5, gray, False, "right")
    panel(.055, "LP optimum   /   20 min", "Each train splits equally between two nonstop paths.", w["fractional"])
    panel(.535, "Integer optimum   /   30 min", "E waits at Y from 20 to 40. W departs ten minutes late.",
          {k: [p] for k, p in w["integer"].items()})
    text(.5, .17, "Time from the start of the planning horizon (min)", 10, gray, False, "center")
    line(.055, .146, .945, .146)
    text(.055, .111, "Why the split fits", 12, teal, True)
    text(.055, .063, "The two paths of each train start 20 minutes apart. Their protected intervals just touch on every section.\nEach train therefore contributes at most ½ at any minute. All four cross-train pairings still conflict on XY or YB.", 11)
    pdf.savefig(fig)
    fig.savefig(HERE / "timetable.png", dpi=144)
    plt.close(fig)

    page(2, "A short proof by meet order",
         "A hand-built decision tree for the delay objective. The HiGHS log records one processed node after presolve.")
    text(.055, .77, "1     Price two section-minutes", 14, teal, True)
    text(.055, .711, "Charge 10 for using XY at minute 29 and 10 for using YB at minute 29. Each train pays at least 20 in delay\nplus prices. Deduct the two capacity charges to get 20 + 20 − 20 = 20. The fractional paths attain this bound.", 11)
    text(.055, .635, "2     Choose who enters XY first", 14, teal, True)
    line(.50, .571, .21, .495)
    line(.50, .571, .676, .495)
    line(.676, .399, .508, .332)
    line(.676, .399, .806, .332)
    box(.375, .545, .25, .062, "Order on XY", "LP bound 20")
    box(.055, .39, .31, .105, "W first   /   delay ≥ 30", "W enters at 20 or later.\nE enters at 40 or later.")
    box(.407, .39, .538, .105, "E first   /   meet at Y", "Both trains waiting would overlap at Y.\nOnly one can wait, so at least one must pass through.")
    box(.365, .216, .276, .115, "E passes   /   delay ≥ 30", "E enters XY at or after 20.\nW enters XY at or after 40.")
    box(.669, .216, .276, .115, "W passes   /   delay ≥ 30", "W enters YB at or after 20.\nE enters YB at or after 40.", "#DDF2EB")
    text(.055, .298, "A feasible leaf", 12, teal, True)
    text(.055, .25, "The green leaf attains 30.\nE loses 20 minutes and W loses 10.", 10.8)
    line(.055, .177, .945, .177)
    text(.055, .144, "3     What second-order pricing detects", 13, teal, True)
    text(.055, .079, "With both trains waiting at Y from 20 to 30, a 20-minute plan violates ten rows. At the prices above, the exact\naugmented minimum is 20 + 10 min(ρ, 1). At ρ = 1 that illegal plan ties the legal optimum. The proof in the report\ncovers every path and every integer slack. A single candidate cost cannot certify the minimum.", 10.8)
    pdf.savefig(fig)
    fig.savefig(HERE / "meet_order.png", dpi=144)
    plt.close(fig)
