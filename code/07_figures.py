"""Figures (greyscale; Inter; vector PDF/EPS and 600-dpi TIFF).

Figure 1  article-level features and 2025 page views
Figure 2  context of statements containing estimates, by location and group,
          at three context windows
Figure 3  publication year of sources cited for statements containing estimates
Supplementary Figure 1  rule-based versus article-level manual counts
"""
import json, pathlib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "output" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
INK, MID, LIGHT, FAINT, SHADE = "#2E3440", "#4C566A", "#9AA3B2", "#D8DEE9", "#ECEFF4"
plt.rcParams.update({
    "font.family": "Inter", "font.size": 7, "axes.labelsize": 7, "xtick.labelsize": 6.5,
    "ytick.labelsize": 6.5, "axes.linewidth": 0.5, "xtick.major.width": 0.5, "ytick.major.width": 0.5,
    "xtick.major.size": 2.5, "ytick.major.size": 0, "axes.edgecolor": MID, "xtick.color": MID,
    "ytick.color": INK, "axes.labelcolor": INK, "text.color": INK, "axes.spines.top": False,
    "axes.spines.right": False, "savefig.dpi": 600, "pdf.fonttype": 42, "ps.fonttype": 42,
    "lines.linewidth": 0.7, "svg.fonttype": "none",
})
AR = pd.read_csv(ROOT / "output/article_summary_reference.csv", index_col=0)
S = pd.read_csv(ROOT / "output/statements.csv")
C = pd.read_csv(ROOT / "output/citations_reference.csv")
res = json.loads((ROOT / "output/results.json").read_text())


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight", metadata={"CreationDate": None, "ModDate": None})
    fig.savefig(OUT / f"{name}.eps", bbox_inches="tight", metadata={"CreationDate": None})
    fig.savefig(OUT / f"{name}.tif", bbox_inches="tight", dpi=600, pil_kwargs={"compression": "tiff_lzw"})
    fig.savefig(OUT / f"{name}.png", bbox_inches="tight", dpi=300)
    plt.close(fig)


def order():
    n = AR[AR.group == "neuro"].sort_values("pageviews_2025").index.tolist()
    o = AR[AR.group == "other"].sort_values("pageviews_2025").index.tolist()
    names = o + n
    y, pos, prev = 0.0, [], None
    for a in names:
        g = AR.loc[a, "group"]
        if prev is not None and g != prev:
            y += 1.2
        pos.append(y)
        y += 1
        prev = g
    return names, np.array(pos)


# ------------------------------------------------------------------ Figure 1
names, y = order()
cols = [("headline_estimate", "Lead"), ("hl_geo_W2", "Src"), ("hl_sub_W2", "Clin"), ("hl_period_W2", "Per"),
        ("jk_uncertainty_variability", "Art"), ("H", "H"), ("V_general", "Vg"), ("V_individual", "Vi"), ("E_context", "Ec"),
        ("E_caveat", "Ex")]
fig = plt.figure(figsize=(6.85, 3.3))
gs = fig.add_gridspec(1, 2, width_ratios=[1.35, 0.85], wspace=0.06)
ax = fig.add_subplot(gs[0])
for j, (c, lab) in enumerate(cols):
    v = AR.loc[names, c].astype(bool).values
    ax.scatter(np.full(v.sum(), j), y[v], s=20, color=INK, linewidths=0)
    ax.scatter(np.full((~v).sum(), j), y[~v], s=20, facecolors="white", edgecolors=LIGHT, linewidths=0.6)
ax.axvline(3.5, color=FAINT, lw=0.5)
ax.axvline(4.5, color=FAINT, lw=0.5, ls=(0, (2, 2)))
ax.set_xticks(range(len(cols)), [c[1] for c in cols], fontsize=6.5)
ax.xaxis.tick_top()
ax.tick_params(axis="x", length=0, pad=2)
ax.set_yticks(y, names)
for s in ("left", "bottom", "top"):
    ax.spines[s].set_visible(False)
ax.set_xlim(-0.6, len(cols) - 0.4)
ax.text(-0.62, 1.07, "A", transform=ax.transAxes, fontsize=8, va="top")
bx = fig.add_subplot(gs[1], sharey=ax)
v = AR.loc[names, "pageviews_2025"].values / 1000
for yi, vi in zip(y, v):
    bx.plot([0, vi], [yi, yi], color=LIGHT, lw=0.8, zorder=1, solid_capstyle="butt")
bx.scatter(v, y, s=12, color=INK, linewidths=0, zorder=2)
bx.set_xlim(0, 1150)
bx.set_xticks([0, 250, 500, 750, 1000], ["0", "250", "500", "750", "1,000"])
bx.set_xlabel("User page views, 2025 (thousands)")
bx.tick_params(axis="y", labelleft=False)
bx.spines["left"].set_visible(False)
for idxs, lab in ((AR.loc[names, "group"].values == "neuro", "Neuro-oncology"),
                  (AR.loc[names, "group"].values == "other", "Comparator cancers")):
    bx.text(1150, y[idxs].max() + 0.7, lab, ha="right", va="bottom", fontsize=6.5, color=MID)
bx.text(0.0, 1.07, "B", transform=bx.transAxes, fontsize=8, va="top")
save(fig, "Figure1")

# ------------------------------------------------------------------ Figure 2
rows = [("geography", "Geographical or registry source"), ("subgroup", "Clinical subgroup or treatment"),
        ("diagnostic_setting", "Molecular diagnosis or disease setting"), ("period", "Period"), ("citation", "Citation")]
groups = [("neuro", "Neuro-oncology"), ("other", "Comparator cancers")]
locs = [("headline", "Lead or infobox"), ("body", "Remaining article")]
fig, axes = plt.subplots(1, 2, figsize=(6.85, 3.1), sharey=True)
fig.subplots_adjust(wspace=0.22)
for k, (g, glab) in enumerate(groups):
    ax = axes[k]
    yy = 0
    yt, yl = [], []
    for f, flab in rows:
        for li, (loc, llab) in enumerate(locs):
            d = S[(S.group == g) & (S.headline == (loc == "headline"))]
            n = len(d)
            p = [100 * d[f"{f}_W{w}"].mean() for w in (1, 2, 3)]
            yv = yy - 0.32 * li
            ax.plot([min(p), max(p)], [yv, yv], color=LIGHT, lw=0.9, zorder=1)
            ax.plot([p[1], p[1]], [yv - 0.09, yv + 0.09], color=MID, lw=0.6, zorder=2)
            mk = dict(s=16, zorder=3, linewidths=0.6)
            if loc == "headline":
                ax.scatter([p[0]], [yv], color=INK, **mk)
            else:
                ax.scatter([p[0]], [yv], facecolors="white", edgecolors=INK, **mk)
            ax.scatter([p[2]], [yv], marker="|", s=30, color=INK, zorder=3, linewidths=0.8)
            ax.text(106, yv, f"n = {n}", fontsize=5.5, color=MID, va="center", clip_on=False)
        yt.append(yy - 0.16)
        yl.append(flab)
        yy -= 1
    ax.set_xlim(-2, 100)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xlabel("Statements containing estimates (%)")
    ax.spines["left"].set_visible(False)
    ax.text(0.0, 1.03, glab, transform=ax.transAxes, fontsize=7, color=INK, va="bottom")
    ax.set_yticks(yt, yl)
axes[0].text(-0.62, 1.12, "A", transform=axes[0].transAxes, fontsize=8, va="top")
axes[1].text(-0.08, 1.12, "B", transform=axes[1].transAxes, fontsize=8, va="top")
# direct key on first row of panel A
d0 = S[(S.group == "neuro") & S.headline]
axes[0].annotate("lead or infobox", xy=(100 * d0.geography_W1.mean(), 0), xytext=(42, 0.42),
                 fontsize=5.5, color=INK, arrowprops=dict(arrowstyle="-", lw=0.4, color=MID))
d1 = S[(S.group == "neuro") & ~S.headline]
axes[0].annotate("remaining article", xy=(100 * d1.geography_W1.mean(), -0.32), xytext=(42, -0.75),
                 fontsize=5.5, color=INK, arrowprops=dict(arrowstyle="-", lw=0.4, color=MID))
save(fig, "Figure2")

# ------------------------------------------------------------------ Figure 3
names, y = order()
ymap = dict(zip(names, y))
rng = np.random.default_rng(20260130)
fig, ax = plt.subplots(figsize=(3.6, 3.3))
ax.axvspan(1980, 2016.5, color=SHADE, lw=0, zorder=0)
for a in names:
    g = C[(C.article == a) & C.pub_year.notna()]
    if len(g):
        jit = rng.uniform(-0.22, 0.22, len(g))
        ax.scatter(g.pub_year, ymap[a] + jit, s=5, facecolors="none", edgecolors=MID, linewidths=0.45, zorder=2)
        ax.plot([g.pub_year.median()] * 2, [ymap[a] - 0.35, ymap[a] + 0.35], color=INK, lw=1.0, zorder=3)
    nund = int(((C.article == a) & C.pub_year.isna()).sum())
    if nund:
        ax.text(2029.3, ymap[a], str(nund), fontsize=5.5, color=MID, va="center", ha="center")
ax.text(2029.3, y.max() + 1.0, "undated", fontsize=5.5, color=MID, ha="center", va="bottom")
ax.set_yticks(y, names)
ax.set_xlim(1989, 2030.5)
ax.set_xticks([1990, 2000, 2010, 2020], ["1990", "2000", "2010", "2020"])
ax.set_xlabel("Publication year of cited source")
ax.spines["left"].set_visible(False)
ax.text(2016.2, y.max() + 1.0, "published 2016\nor earlier", ha="right", va="bottom", fontsize=5.8, color=MID)
ax.set_ylim(-0.8, y.max() + 2.6)
save(fig, "SupplementaryFigure2")

# ------------------------------------------------------------------ Supplementary Figure 1
d = AR.copy()
n_ = d[d.group == "neuro"].sort_values("estimates").index.tolist()
o_ = d[d.group == "other"].sort_values("estimates").index.tolist()
nm = o_ + n_
yy, pos, prev = 0.0, [], None
for a in nm:
    if prev is not None and d.loc[a, "group"] != prev:
        yy += 1.2
    pos.append(yy)
    yy += 1
    prev = d.loc[a, "group"]
pos = np.array(pos)
fig = plt.figure(figsize=(6.85, 3.3))
gs = fig.add_gridspec(1, 2, width_ratios=[1.25, 1], wspace=0.45)
ax = fig.add_subplot(gs[0])
for yi, a in zip(pos, nm):
    r = d.loc[a]
    ax.plot([min(r.estimates, r.jk_survival_statistics), max(r.estimates, r.jk_survival_statistics)], [yi, yi], color=LIGHT, lw=0.6)
ax.scatter(d.loc[nm, "jk_survival_statistics"], pos, s=20, facecolors="white", edgecolors=INK, linewidths=0.6, zorder=3)
ax.scatter(d.loc[nm, "estimates"], pos, s=9, color=INK, zorder=4, linewidths=0)
ax.set_yticks(pos, nm)
ax.set_xlim(-1, 30)
ax.set_ylim(-1.4, None)
ax.spines["left"].set_visible(False)
ax.set_xlabel("Numerical estimates per article (n)")
b0 = d.loc[nm[0]]
ax.text(b0.estimates - 0.3, pos[0] - 0.45, "rule-based", fontsize=5.5, va="top", ha="left")
ax.text(b0.jk_survival_statistics + 0.3, pos[0] - 0.45, "manual", fontsize=5.5, va="top", ha="right")
ax.text(-0.42, 1.0, "A", transform=ax.transAxes, fontsize=8, va="top")
bx = fig.add_subplot(gs[1])
mean = (d.estimates + d.jk_survival_statistics) / 2
diff = d.estimates - d.jk_survival_statistics
ag = res["manual_comparison"]["estimates_whole"]
bx.axhline(0, color=FAINT, lw=0.5)
bx.axhline(ag["mean_diff"], color=MID, lw=0.6)
for l in ag["loa"]:
    bx.axhline(l, color=MID, lw=0.5, ls=(0, (3, 2)))
for g, mkr in (("neuro", "o"), ("other", "s")):
    m = d.group == g
    bx.scatter(mean[m], diff[m], s=14, marker=mkr, linewidths=0.6, zorder=3,
               facecolors=INK if g == "neuro" else "white", edgecolors=INK)
bx.set_xlim(0, 28)
bx.set_ylim(-14, 24)
bx.set_xlabel("Mean of the two counts")
bx.set_ylabel("Rule-based minus manual count")
bx.text(27.5, ag["mean_diff"] + 0.6, f"mean {ag['mean_diff']:+.1f}", ha="right", va="bottom", fontsize=6, color=MID)
bx.text(27.5, ag["loa"][1] + 0.6, f"upper limit {ag['loa'][1]:.1f}", ha="right", va="bottom", fontsize=6, color=MID)
bx.text(27.5, ag["loa"][0] - 0.6, "lower limit " + f"{ag['loa'][0]:.1f}".replace("-", "\u2212"), ha="right", va="top", fontsize=6, color=MID)
for i in diff.abs().sort_values(ascending=False).index[:3]:
    bx.annotate(i, xy=(mean[i], diff[i]), xytext=(4, 0), textcoords="offset points", fontsize=5.8, color=MID, va="center")
bx.text(1.5, -12, "circles: neuro-oncology\nsquares: comparator", fontsize=5.8, color=MID, va="bottom")
bx.text(-0.27, 1.0, "B", transform=bx.transAxes, fontsize=8, va="top")
save(fig, "SupplementaryFigure1")
print("figures written")
