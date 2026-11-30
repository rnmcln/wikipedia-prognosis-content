"""Figures 1-3 (greyscale; Inter; vector EPS/PDF and 600-dpi TIFF)."""
import json, pathlib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

# Nord Polar Night and Snow Storm greys
INK, MID, LIGHT, FAINT = "#2E3440", "#4C566A", "#9AA3B2", "#D8DEE9"
plt.rcParams.update({
    "font.family": "Inter", "font.size": 7, "axes.labelsize": 7, "xtick.labelsize": 6.5,
    "ytick.labelsize": 6.5, "axes.linewidth": 0.5, "xtick.major.width": 0.5, "ytick.major.width": 0.5,
    "xtick.major.size": 2.5, "ytick.major.size": 0, "axes.edgecolor": MID, "xtick.color": MID,
    "ytick.color": INK, "axes.labelcolor": INK, "text.color": INK, "axes.spines.top": False,
    "axes.spines.right": False, "savefig.dpi": 600, "pdf.fonttype": 42, "ps.fonttype": 42,
    "lines.linewidth": 0.7,
})

ref = pd.read_csv(ROOT / "output/article_summary_reference.csv")
res = json.loads((ROOT / "output/results.json").read_text())
units = pd.read_csv(ROOT / "data/derived/units.csv")


def order(df):
    """Neuro-oncology articles first, each group ordered by rule-based count."""
    n = df[df.group == "neuro"].sort_values("surv_stats_total")
    o = df[df.group == "other"].sort_values("surv_stats_total")
    return pd.concat([o, n]).reset_index(drop=True)  # plotted bottom-up


def save(fig, name):
    for ext in ("pdf", "eps"):
        fig.savefig(OUT / f"{name}.{ext}", bbox_inches="tight")
    fig.savefig(OUT / f"{name}.tif", bbox_inches="tight", dpi=600, pil_kwargs={"compression": "tiff_lzw"})
    fig.savefig(OUT / f"{name}.png", bbox_inches="tight", dpi=300)
    plt.close(fig)


def ypos(d):
    gap = 1.2
    pos, y = [], 0.0
    prev = None
    for g in d.group:
        if prev is not None and g != prev:
            y += gap
        pos.append(y)
        y += 1
        prev = g
    return np.array(pos)


# ---------------------------------------------------------------- Figure 1
d = order(ref)
y = ypos(d)
fig = plt.figure(figsize=(6.85, 3.3))
gs = fig.add_gridspec(1, 2, width_ratios=[1.25, 1], wspace=0.45)
ax = fig.add_subplot(gs[0])
for yi, a, h in zip(y, d.surv_stats_total, d.jk_survival_statistics):
    ax.plot([min(a, h), max(a, h)], [yi, yi], color=LIGHT, lw=0.6, zorder=1)
ax.scatter(d.jk_survival_statistics, y, s=20, facecolors="white", edgecolors=INK, linewidths=0.6, zorder=3)
ax.scatter(d.surv_stats_total, y, s=9, color=INK, zorder=4, linewidths=0)
ax.set_yticks(y, d.article)
ax.set_xlabel("Survival figures per article (n)")
ax.set_xlim(-1, 30)
ax.set_ylim(-1.4, None)
ax.spines["left"].set_visible(False)
ny = y[d.group == "neuro"]
oy = y[d.group == "other"]
for yy, lab in ((ny, "Neuro-oncology"), (oy, "Comparator cancers")):
    ax.text(30, yy.max() + 0.75, lab, ha="right", va="bottom", fontsize=6.5, color=MID)
# direct labels on the bottom row
bot = d.iloc[0]
ax.text(bot.surv_stats_total - 0.3, y[0] - 0.45, "rule-based", fontsize=5.5, color=INK, va="top", ha="left")
ax.text(bot.jk_survival_statistics + 0.3, y[0] - 0.45, "manual", fontsize=5.5, color=INK, va="top", ha="right")
ax.text(-0.42, 1.0, "A", transform=ax.transAxes, fontsize=8, va="top")

bx = fig.add_subplot(gs[1])
mean = (ref.surv_stats_total + ref.jk_survival_statistics) / 2
diff = ref.surv_stats_total - ref.jk_survival_statistics
ag = res["agreement"]["survival_statistics_whole_article"]
bx.axhline(0, color=FAINT, lw=0.5, zorder=0)
bx.axhline(ag["mean_difference"], color=MID, lw=0.6)
for l in ag["loa"]:
    bx.axhline(l, color=MID, lw=0.5, ls=(0, (3, 2)))
mk = {"neuro": dict(facecolors=INK, edgecolors=INK), "other": dict(facecolors="white", edgecolors=INK)}
for g in ("neuro", "other"):
    m = ref.group == g
    bx.scatter(mean[m], diff[m], s=14, linewidths=0.6, zorder=3, marker="o" if g == "neuro" else "s", **mk[g])
bx.set_xlabel("Mean of rule-based and manual count")
bx.set_ylabel("Rule-based minus manual count")
xr = bx.get_xlim()
bx.set_xlim(0, 28)
bx.text(27.5, ag["mean_difference"] + 0.6, f"mean {ag['mean_difference']:+.1f}", ha="right", va="bottom", fontsize=6, color=MID)
bx.text(27.5, ag["loa"][1] + 0.6, f"+1.96 SD {ag['loa'][1]:.1f}", ha="right", va="bottom", fontsize=6, color=MID)
bx.text(27.5, ag["loa"][0] - 0.6, f"−1.96 SD {ag['loa'][0]:.1f}", ha="right", va="top", fontsize=6, color=MID)
# label the two largest absolute disagreements
for idx in diff.abs().sort_values(ascending=False).index[:3]:
    bx.annotate(ref.article[idx], xy=(mean[idx], diff[idx]), xytext=(4, 0), textcoords="offset points",
                fontsize=5.8, color=MID, va="center")
bx.text(1.5, -12.0, "filled circles: neuro-oncology\nopen squares: comparator", fontsize=5.8, color=MID, va="bottom")
bx.set_ylim(-14, 24)
bx.text(-0.27, 1.0, "B", transform=bx.transAxes, fontsize=8, va="top")
save(fig, "Figure1")

# ---------------------------------------------------------------- Figure 2
d = order(ref)
y = ypos(d)
cols = [("surv_stats_lead_or_infobox", "Lead", lambda r: r > 0),
        ("heterogeneity_present", "H", bool),
        ("u1_present", "U1", bool),
        ("u2a_present", "U2a", bool),
        ("u2b_present", "U2b", bool),
        ("jk_uncertainty_variability", "Manual", bool)]
fig = plt.figure(figsize=(6.85, 3.3))
gs = fig.add_gridspec(1, 2, width_ratios=[1.1, 1], wspace=0.08)
ax = fig.add_subplot(gs[0])
for j, (c, lab, f) in enumerate(cols):
    v = d[c].apply(f).values
    ax.scatter(np.full(len(y), j)[v], y[v], s=22, color=INK, linewidths=0)
    ax.scatter(np.full(len(y), j)[~v], y[~v], s=22, facecolors="white", edgecolors=LIGHT, linewidths=0.6)
ax.axvline(len(cols) - 1.5, color=FAINT, lw=0.5)
ax.set_xticks(range(len(cols)), [c[1] for c in cols], fontsize=6.5)
ax.xaxis.tick_top()
ax.tick_params(axis="x", length=0, pad=2)
ax.set_yticks(y, d.article)
for s in ("left", "bottom", "top"):
    ax.spines[s].set_visible(False)
ax.set_xlim(-0.6, len(cols) - 0.4)
ax.text(-0.62, 1.07, "A", transform=ax.transAxes, fontsize=8, va="top")
bx = fig.add_subplot(gs[1], sharey=ax)
bx.scatter(d.pageviews_2025 / 1000, y, s=14, color=INK, linewidths=0)
for yi, v in zip(y, d.pageviews_2025 / 1000):
    bx.plot([1, v], [yi, yi], color=FAINT, lw=0.6, zorder=0)
bx.set_xscale("log")
bx.set_xlim(10, 2000)
bx.set_xticks([10, 100, 1000], ["10", "100", "1,000"])
bx.minorticks_off()
for yy, lab in ((y[d.group == "neuro"], "Neuro-oncology"), (y[d.group == "other"], "Comparator cancers")):
    bx.text(2000, yy.max() + 0.7, lab, ha="right", va="bottom", fontsize=6.5, color=MID)
bx.set_xlabel("User page views, 2025 (thousands)")
bx.tick_params(axis="y", labelleft=False)
bx.spines["left"].set_visible(False)
bx.text(0.0, 1.07, "B", transform=bx.transAxes, fontsize=8, va="top")
save(fig, "Figure2")

# ---------------------------------------------------------------- Figure 3
su = units[(units.version == "ref") & (units.n_surv_stats > 0)].copy()
su["cite_years"] = su.cite_years.apply(lambda s: json.loads(s.replace("'", '"')) if isinstance(s, str) else [])
rows = [(a, yv) for a, ys in zip(su.article, su.cite_years) for yv in ys]
cy = pd.DataFrame(rows, columns=["article", "year"])
d = order(ref)
y = ypos(d)
ymap = dict(zip(d.article, y))
rng = np.random.default_rng(20260130)
fig, ax = plt.subplots(figsize=(3.35, 3.3))
ax.axvspan(1980, 2016.5, color="#ECEFF4", lw=0, zorder=0)
for a, g in cy.groupby("article"):
    jit = rng.uniform(-0.22, 0.22, len(g))
    ax.scatter(g.year, ymap[a] + jit, s=5, facecolors="none", edgecolors=MID, linewidths=0.45, zorder=2)
    ax.plot([g.year.median()] * 2, [ymap[a] - 0.35, ymap[a] + 0.35], color=INK, lw=1.0, zorder=3)
missing = [a for a in d.article if a not in set(cy.article)]
for a in missing:
    ax.text(1996, ymap[a], "no cited figures", fontsize=5.5, color=LIGHT, va="center")
ax.set_yticks(y, d.article)
ax.set_xlim(1989, 2027)
ax.set_xticks([1990, 1995, 2000, 2005, 2010, 2015, 2020, 2025], ["1990", "", "2000", "", "2010", "", "2020", ""])
ax.set_xlabel("Publication year of sources cited for survival figures")
ax.spines["left"].set_visible(False)
ax.text(2016.2, y.max() + 1.0, "≥10 years before\nreference date", ha="right", va="bottom", fontsize=5.8, color=MID)
ax.set_ylim(-0.8, y.max() + 2.6)
save(fig, "Figure3")
print("figures written")
