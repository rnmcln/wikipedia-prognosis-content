"""Formatted main and supplementary tables (JSON consumed by the document builder,
CSV copies for the repository)."""
import json, pathlib
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
ref = pd.read_csv(OUT / "article_summary_reference.csv")
res = json.loads((OUT / "results.json").read_text())
units = pd.read_csv(ROOT / "data/derived/units.csv")
stab = pd.read_csv(OUT / "revision_stability.csv", index_col=0)
summ = pd.read_csv(OUT / "article_summary_all_versions.csv")
meta = pd.DataFrame(json.loads((ROOT / "data/derived/revisions.json").read_text())["articles"]).set_index("title")


def mi(s, d=0, strict=False):
    s = pd.Series(s, dtype=float).dropna()

    def f(v):
        dd = d if (strict or d > 0 or float(v).is_integer()) else 1
        return f"{v:,.{dd}f}"
    return f"{f(s.median())} ({f(s.quantile(.25))} to {f(s.quantile(.75))})"


def npct(k, n):
    return f"{k} ({100 * k / n:.1f})"


order = list(ref[ref.group == "neuro"].sort_values("pageviews_2025", ascending=False).article) + \
    list(ref[ref.group == "other"].sort_values("pageviews_2025", ascending=False).article)
r = ref.set_index("article").loc[order].reset_index()

# ------------------------------------------------------------ Table 1
t1 = {"header": ["Article", "Revision ID (date)", "Prose words", "Prognosis section",
                 "Survival figures, rule-based (lead or infobox)", "Survival figures, manual",
                 "Statements with figures: population / period / total", "Median citation year",
                 "Page views 2025 (thousands)"], "rows": [], "group_rows": {}}
for g, lab in (("neuro", "Neuro-oncology"), ("other", "Comparator cancers")):
    t1["rows"].append([lab] + [""] * 8)
    for x in r[r.group == g].itertuples():
        t1["rows"].append([
            x.article, f"{x.ref_revid} ({x.ref_timestamp[:10]})", f"{x.words_prose:,}",
            "Yes" if x.has_prognosis_section else "No",
            f"{x.surv_stats_total} ({x.surv_stats_lead_or_infobox})", f"{x.jk_survival_statistics}",
            f"{x.stat_units_with_population_ref} / {x.stat_units_with_time_ref} / {x.stat_units}",
            "NA" if np.isnan(x.stat_citation_median_year) else f"{x.stat_citation_median_year:.0f}",
            f"{x.pageviews_2025 / 1000:,.1f}"])

# ------------------------------------------------------------ Table 2
G = {"neuro": ref[ref.group == "neuro"], "other": ref[ref.group == "other"], "all": ref}
cy = units[(units.version == "ref") & (units.n_surv_stats > 0)].copy()
cy["cite_years"] = cy.cite_years.apply(lambda s: json.loads(s))


def cites(d):
    ys = [y for a, l in zip(cy.article, cy.cite_years) if a in set(d.article) for y in l]
    return len(ys), sum(y <= 2016 for y in ys), float(np.median(ys))


rows = []
def add(label, fn):
    rows.append([label] + [fn(G[k]) for k in ("neuro", "other", "all")])

add("Article characteristics", lambda d: "")
add("Prose words, median (IQR)", lambda d: mi(d.words_prose, strict=True))
add("Prognosis, outcome or survival section, n", lambda d: f"{int(d.has_prognosis_section.sum())}")
add("Page views 2025, total (millions)", lambda d: f"{d.pageviews_2025.sum() / 1e6:.2f}")
add("Lead-section Flesch-Kincaid grade, median (IQR)", lambda d: mi(d.fkgl_lead, 1))
add("Prognosis-section Flesch-Kincaid grade, median (IQR)", lambda d: mi(d.fkgl_prognosis, 1) + f"; n = {int(d.fkgl_prognosis.notna().sum())}")
add("Survival figures", lambda d: "")
add("Rule-based count per article, median (IQR)", lambda d: mi(d.surv_stats_total))
add("Rule-based count per 1,000 words, median (IQR)", lambda d: mi(d.surv_stats_per_1000_words, 1))
add("Manual count per article, median (IQR)", lambda d: mi(d.jk_survival_statistics))
add("Articles with a figure in lead or infobox, n", lambda d: f"{int((d.surv_stats_lead_or_infobox > 0).sum())}")
add("Statements containing figures, n", lambda d: f"{int(d.stat_units.sum())}")
add("  naming a population or geography, n (%)", lambda d: npct(int(d.stat_units_with_population_ref.sum()), int(d.stat_units.sum())))
add("  specifying a period, n (%)", lambda d: npct(int(d.stat_units_with_time_ref.sum()), int(d.stat_units.sum())))
add("  with at least one citation, n (%)", lambda d: npct(int(d.stat_units_with_citation.sum()), int(d.stat_units.sum())))
add("Citations attached to these statements, n", lambda d: f"{cites(d)[0]}")
add("  published 2016 or earlier, n (%)", lambda d: npct(cites(d)[1], cites(d)[0]))
add("  publication year, median", lambda d: f"{cites(d)[2]:.0f}")
add("Heterogeneity and uncertainty (articles, n)", lambda d: "")
add("Heterogeneity (H)", lambda d: f"{int(d.heterogeneity_present.sum())}")
add("Individual variability (U1)", lambda d: f"{int(d.u1_present.sum())}")
add("Caveat on survival figures (U2a)", lambda d: f"{int(d.u2a_present.sum())}")
add("Evidence uncertainty (U2b)", lambda d: f"{int(d.u2b_present.sum())}")
add("Any of U1, U2a or U2b", lambda d: f"{int(d.any_uncertainty_present.sum())}")
add("Manual item: uncertainty or variability addressed", lambda d: f"{int(d.jk_uncertainty_variability.sum())}")
t2 = {"header": ["Measure", "Neuro-oncology (n = 9)", "Comparator cancers (n = 8)", "All (n = 17)"], "rows": rows,
      "subheads": ["Article characteristics", "Survival figures", "Heterogeneity and uncertainty (articles, n)"]}

# ------------------------------------------------------------ Table 3
u = units[(units.version == "ref") & (units.u1_individual_variability | units.u2a_figure_caveat)].copy()
abridge = {
    "Recursive partitioning analysis (RPA) class: III": "Table columns headed \"Historical Median Survival Time\" and \"Historical 1-Year/3-Year/5-Year Survival\" for recursive partitioning analysis classes III to VI",
}
t3rows = []
seen_rpa = False
cat_order = []
for x in u.sort_values(["group", "article", "unit_id"]).itertuples():
    cat = "U1" if x.u1_individual_variability and not x.u2a_figure_caveat else ("U2a" if not x.u1_individual_variability else "U1, U2a")
    txt = x.text
    if txt.startswith("Recursive partitioning analysis"):
        if seen_rpa:
            continue
        seen_rpa = True
        txt = abridge["Recursive partitioning analysis (RPA) class: III"]
        quote = False
    else:
        quote = True
        if len(txt) > 230:
            # abridge long sentences at a clause boundary
            cut = txt[:230].rsplit(",", 1)[0]
            txt = cut + " [...]"
    t3rows.append([x.article, x.section, cat, txt, quote])
grp = dict(zip(ref.article, ref.group))
t3rows.sort(key=lambda z: (grp[z[0]] != "neuro", z[0]))
t3 = {"header": ["Article", "Section", "Construct", "Statement"], "rows": t3rows}

# ------------------------------------------------------------ Supplementary tables
ag = res["agreement"]
lab = {"survival_statistics_whole_article": "Survival figures, whole article",
       "survival_statistics_prognosis_scope": "Survival figures, lead, infobox and prognosis sections",
       "valenced_terms_total": "Evaluative terms, all", "negative_terms": "Evaluative terms, negative",
       "positive_neutral_terms": "Evaluative terms, positive or neutral"}
s1 = {"header": ["Measure", "Manual total", "Rule-based total", "Spearman ρ (95% CI)", "CCC (95% CI)",
                 "Mean difference (95% LoA)", "Wilcoxon P"], "rows": []}
for k, l in lab.items():
    a = ag[k]
    s1["rows"].append([l, str(a["human_total"]), str(a["auto_total"]),
                       f"{a['spearman_rho']:.2f} ({a['spearman_ci'][0]:.2f} to {a['spearman_ci'][1]:.2f})",
                       f"{a['ccc']:.2f} ({a['ccc_ci'][0]:.2f} to {a['ccc_ci'][1]:.2f})",
                       f"{a['mean_difference']:.1f} ({a['loa'][0]:.1f} to {a['loa'][1]:.1f})",
                       f"{a['wilcoxon_signed_rank_p']:.3f}"])
s1b = {"header": ["Article", "Negative, manual", "Negative, rule-based", "Positive or neutral, manual",
                  "Positive or neutral, rule-based"],
       "rows": [[x.article, str(x.jk_negative_terms), str(x.neg_terms), str(x.jk_positive_neutral_terms), str(x.pos_terms)]
                for x in r.itertuples()]}
w = summ[summ.version == "winend"].set_index("article")
s2 = {"header": ["Article", "Edits 22 to 28 Jan 2026", "End-of-window revision", "Survival figures (reference / end of window)",
                 "Evaluative terms (reference / end of window)"], "rows": []}
for a in order:
    m = meta.loc[a]
    n = int(m.get("n_edits_ref_to_window_end", 0) or 0)
    if n:
        s2["rows"].append([a, str(n), f"{m.winend_revid} ({m.winend_timestamp[:10]})",
                           f"{int(ref.set_index('article').loc[a, 'surv_stats_total'])} / {int(w.loc[a, 'surv_stats_total'])}",
                           f"{int(ref.set_index('article').loc[a, 'valenced_total'])} / {int(w.loc[a, 'valenced_total'])}"])
s3 = {"header": ["Article", "Current revision (date)", "Survival figures (Jan / Nov)", "U1 (Jan / Nov)", "U2a (Jan / Nov)"], "rows": []}
yn = lambda v: "Yes" if v else "No"
for a in order:
    x = stab.loc[a]
    s3["rows"].append([a, f"{meta.loc[a, 'cur_revid']} ({meta.loc[a, 'cur_timestamp'][:10]})",
                       f"{int(x.surv_ref)} / {int(x.surv_cur)}", f"{yn(x.u1_ref)} / {yn(x.u1_cur)}", f"{yn(x.u2a_ref)} / {yn(x.u2a_cur)}"])
s4 = {"header": ["Article", "U1, frozen rules", "U1, revised rules", "U2a, frozen rules", "U2a, revised rules"],
      "rows": [[x.article, yn(x.u1_v1_present), yn(x.u1_present), yn(x.u2a_v1_present), yn(x.u2a_present)] for x in r.itertuples()]}

tables = {"table1": t1, "table2": t2, "table3": t3, "S1": s1, "S1b": s1b, "S2": s2, "S3": s3, "S4": s4}
(OUT / "tables.json").write_text(json.dumps(tables, indent=1, ensure_ascii=False))
for k, t in tables.items():
    pd.DataFrame([row[:len(t["header"])] for row in t["rows"]], columns=t["header"]).to_csv(OUT / f"table_{k}.csv", index=False)
print("tables written", {k: len(v["rows"]) for k, v in tables.items()})
