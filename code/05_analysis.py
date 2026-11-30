"""Article-level summaries, agreement with the manual coding, group comparison,
revision-stability analysis and exposure.

All resampling uses a fixed seed. Outputs are written to output/.
"""
import json, re, pathlib, sys
import numpy as np
import pandas as pd
import pyphen
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)
SEED = 20260130
B = 10000
REF_YEAR = 2026
PROG_SECTION = re.compile(r"prognos|outlook|survival|outcome", re.I)
POP_REF = re.compile(
    r"\b(?:united states|u\.s\.|us\b|\(us|uk\b|united kingdom|england|europe\w*|germany|india|japan|"
    r"australia|canada|china|korea|worldwide|globally|global|world|seer|cbtrus|national cancer institute|"
    r"nci\b|registry|population[- ]based|countr\w+)", re.I)
TIME_REF = re.compile(r"\b(?:19|20)\d{2}\b|\bhistorical\w*\b|\bcurrent(?:ly)?\b|\brecent\w*\b|\bsince\b", re.I)
CNS5 = re.compile(r"2021 (?:who|world health organization)|who 2021|(?:who )?cns5|fifth edition|5th edition", re.I)

_DIC = pyphen.Pyphen(lang="en_US")
_WORD = re.compile(r"[A-Za-z]+(?:['-][A-Za-z]+)*")


def _syllables(word):
    return max(1, len(_DIC.inserted(word.lower()).split("-")))


def readability(text):
    """Flesch-Kincaid grade level and Flesch reading ease; syllables from
    Hyphen (en_US) dictionaries, sentences delimited by terminal punctuation."""
    words = _WORD.findall(text)
    sents = max(1, len(re.findall(r"[.!?]+(?:\s|$)", text)))
    if not words:
        return np.nan, np.nan
    syl = sum(_syllables(w) for w in words)
    wps, spw = len(words) / sents, syl / len(words)
    return 0.39 * wps + 11.8 * spw - 15.59, 206.835 - 1.015 * wps - 84.6 * spw


units = pd.read_csv(ROOT / "data/derived/units.csv")
units["cite_years"] = units["cite_years"].apply(lambda s: json.loads(s.replace("'", '"')) if isinstance(s, str) else [])
jk = pd.read_csv(ROOT / "data/human_coding/rater_jk_page_level.csv")
meta = pd.DataFrame(json.loads((ROOT / "data/derived/revisions.json").read_text())["articles"])
pv = pd.read_csv(ROOT / "data/derived/pageviews_2025_monthly.csv")


def text_of(df):
    return " ".join(df["text"].tolist())


def article_summary(df):
    prose = df[df.unit_type.isin(["prose", "list_item", "caption"])]
    prog_scope = df[df.lead | df.section.str.contains(PROG_SECTION) | (df.unit_type == "infobox")]
    stat_units = df[df.n_surv_stats > 0]
    lead_text = text_of(df[df.lead & (df.unit_type == "prose")])
    prog_text = text_of(prose[prose.section.str.contains(PROG_SECTION)])
    cited = [y for ys in stat_units.cite_years for y in ys]
    words = int(prose.n_words.sum())
    s = {
        "words_prose": words,
        "units": len(df),
        "has_prognosis_section": bool(df.section.str.contains(PROG_SECTION).any()),
        "surv_stats_total": int(df.n_surv_stats.sum()),
        "surv_stats_prose": int(df.loc[df.unit_type.isin(["prose", "list_item", "caption"]), "n_surv_stats"].sum()),
        "surv_stats_tables": int(df.loc[df.unit_type == "table_row", "n_surv_stats"].sum()),
        "surv_stats_infobox": int(df.loc[df.unit_type == "infobox", "n_surv_stats"].sum()),
        "surv_stats_lead_or_infobox": int(df.loc[df.lead, "n_surv_stats"].sum()),
        "surv_stats_prognosis_scope": int(prog_scope.n_surv_stats.sum()),
        "surv_stats_per_1000_words": 1000 * df.n_surv_stats.sum() / words if words else np.nan,
        "stat_units": len(stat_units),
        "stat_units_with_population_ref": int(stat_units.text.str.contains(POP_REF).sum()),
        "stat_units_with_time_ref": int(stat_units.text.str.contains(TIME_REF).sum()),
        "stat_units_with_citation": int(stat_units.cite_years.apply(len).gt(0).sum()),
        "stat_citation_years_n": len(cited),
        "stat_citation_median_year": float(np.median(cited)) if cited else np.nan,
        "stat_citations_ge10y": int(sum(y <= REF_YEAR - 10 for y in cited)),
        "neg_terms": int(df.n_neg.sum()),
        "pos_terms": int(df.n_pos.sum()),
        "valenced_total": int(df.n_neg.sum() + df.n_pos.sum()),
        "neg_terms_prognosis_scope": int(prog_scope.n_neg.sum()),
        "pos_terms_prognosis_scope": int(prog_scope.n_pos.sum()),
        "heterogeneity_units": int(df.heterogeneity.sum()),
        "u1_units": int(df.u1_individual_variability.sum()),
        "u2a_units": int(df.u2a_figure_caveat.sum()),
        "u2b_units": int(df.u2b_evidence_uncertainty.sum()),
        "u1_v1_units": int(df.u1_v1.sum()), "u2a_v1_units": int(df.u2a_v1.sum()),
        "fkgl_lead": readability(lead_text)[0] if lead_text else np.nan,
        "fre_lead": readability(lead_text)[1] if lead_text else np.nan,
        "fkgl_prognosis": readability(prog_text)[0] if len(prog_text.split()) >= 30 else np.nan,
        "fre_prognosis": readability(prog_text)[1] if len(prog_text.split()) >= 30 else np.nan,
        "who_cns5_reference": bool(CNS5.search(text_of(df))),
    }
    for k in ("heterogeneity", "u1", "u2a", "u2b"):
        s[f"{k}_present"] = s[f"{k}_units"] > 0
    s["any_uncertainty_present"] = s["u1_present"] or s["u2a_present"] or s["u2b_present"]
    s["u1_v1_present"] = s["u1_v1_units"] > 0
    s["u2a_v1_present"] = s["u2a_v1_units"] > 0
    return pd.Series(s)


summ = (units.groupby(["article", "group", "version"]).apply(article_summary, include_groups=False)
        .reset_index())
summ.to_csv(OUT / "article_summary_all_versions.csv", index=False)
ref = summ[summ.version == "ref"].merge(jk, on="article").merge(
    meta[["title", "ref_revid", "ref_timestamp", "cur_revid", "cur_timestamp"]].rename(columns={"title": "article"}),
    on="article")
views = pv.groupby("article")["views"].sum().rename("pageviews_2025")
ref = ref.merge(views, on="article")
ref = ref.sort_values(["group", "article"]).reset_index(drop=True)
ref.to_csv(OUT / "article_summary_reference.csv", index=False)

rng = np.random.default_rng(SEED)
results = {"seed": SEED, "bootstrap_replicates": B}


# ------------------------------------------------------------ agreement
def lin_ccc(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    sxy = np.mean((x - x.mean()) * (y - y.mean()))
    return 2 * sxy / (x.var() + y.var() + (x.mean() - y.mean()) ** 2)


def boot_ci(fn, x, y, B=B):
    n = len(x)
    vals = []
    for _ in range(B):
        i = rng.integers(0, n, n)
        v = fn(np.asarray(x)[i], np.asarray(y)[i])
        if np.isfinite(v):
            vals.append(v)
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def spearman(x, y):
    if np.std(x) == 0 or np.std(y) == 0:
        return np.nan
    return stats.spearmanr(x, y).statistic


def agreement(x_auto, y_human, label):
    x, y = np.asarray(x_auto, float), np.asarray(y_human, float)
    d = x - y
    sd = d.std(ddof=1)
    rho = stats.spearmanr(x, y)
    res = {
        "n": int(len(x)),
        "human_total": int(y.sum()), "auto_total": int(x.sum()),
        "human_median": float(np.median(y)), "auto_median": float(np.median(x)),
        "human_range": [int(y.min()), int(y.max())], "auto_range": [int(x.min()), int(x.max())],
        "spearman_rho": float(rho.statistic), "spearman_p": float(rho.pvalue),
        "spearman_ci": boot_ci(spearman, x, y),
        "ccc": float(lin_ccc(x, y)), "ccc_ci": boot_ci(lin_ccc, x, y),
        "mean_difference": float(d.mean()), "loa": [float(d.mean() - 1.96 * sd), float(d.mean() + 1.96 * sd)],
        "median_abs_difference": float(np.median(np.abs(d))),
        "pages_exact": int((d == 0).sum()), "pages_within_2": int((np.abs(d) <= 2).sum()),
        "wilcoxon_signed_rank_p": float(stats.wilcoxon(x, y, zero_method="wilcox").pvalue) if np.any(d != 0) else np.nan,
    }
    results.setdefault("agreement", {})[label] = res


agreement(ref.surv_stats_total, ref.jk_survival_statistics, "survival_statistics_whole_article")
agreement(ref.surv_stats_prognosis_scope, ref.jk_survival_statistics, "survival_statistics_prognosis_scope")
agreement(ref.valenced_total, ref.jk_valenced_terms_total, "valenced_terms_total")
agreement(ref.neg_terms, ref.jk_negative_terms, "negative_terms")
agreement(ref.pos_terms, ref.jk_positive_neutral_terms, "positive_neutral_terms")


def ac1_binary(a, b):
    a, b = np.asarray(a, int), np.asarray(b, int)
    pa = np.mean(a == b)
    pi = (a.mean() + b.mean()) / 2
    pe = 2 * pi * (1 - pi)
    return (pa - pe) / (1 - pe) if pe < 1 else np.nan


binary = {}
for col, lab in [("heterogeneity_present", "heterogeneity"), ("u1_present", "U1_individual_variability"),
                 ("u2a_present", "U2a_figure_caveat"), ("u2b_present", "U2b_evidence_uncertainty"),
                 ("any_uncertainty_present", "any_uncertainty_U1_U2a_U2b")]:
    human = ref.jk_heterogeneity if col == "heterogeneity_present" else ref.jk_uncertainty_variability
    a = ref[col].astype(int).values
    binary[lab] = {"auto_positive": int(a.sum()), "human_positive": int(human.sum()), "n": int(len(a)),
                   "percent_agreement": float(np.mean(a == human.values)),
                   "gwet_ac1": float(ac1_binary(a, human.values)),
                   "cohen_kappa": "undefined (no variation in human codes)" if human.nunique() == 1 else None}
results["binary_agreement"] = binary

# ------------------------------------------------------------ descriptives
def describe(series):
    s = pd.Series(series, dtype=float).dropna()
    return {"median": float(s.median()), "q1": float(s.quantile(.25)), "q3": float(s.quantile(.75)),
            "min": float(s.min()), "max": float(s.max()), "sum": float(s.sum()), "n": int(len(s))}


desc = {}
cols = ["words_prose", "surv_stats_total", "surv_stats_per_1000_words", "surv_stats_lead_or_infobox",
        "surv_stats_tables", "stat_units", "neg_terms", "pos_terms", "heterogeneity_units", "u1_units",
        "u2a_units", "u2b_units", "fkgl_lead", "fre_lead", "fkgl_prognosis", "stat_citation_median_year",
        "pageviews_2025", "jk_survival_statistics", "jk_negative_terms", "jk_positive_neutral_terms"]
for g, d in [("all", ref), ("neuro", ref[ref.group == "neuro"]), ("other", ref[ref.group == "other"])]:
    desc[g] = {c: describe(d[c]) for c in cols}
    desc[g]["n_articles"] = int(len(d))
    for b in ["has_prognosis_section", "heterogeneity_present", "u1_present", "u2a_present", "u2b_present",
              "any_uncertainty_present", "who_cns5_reference", "u1_v1_present", "u2a_v1_present"]:
        desc[g][b] = int(d[b].sum())
    su = d.stat_units.sum()
    desc[g]["stat_units_total"] = int(su)
    desc[g]["stat_units_population_ref_pct"] = float(100 * d.stat_units_with_population_ref.sum() / su)
    desc[g]["stat_units_time_ref_pct"] = float(100 * d.stat_units_with_time_ref.sum() / su)
    desc[g]["stat_units_cited_pct"] = float(100 * d.stat_units_with_citation.sum() / su)
    desc[g]["stat_citations_n"] = int(d.stat_citation_years_n.sum())
    desc[g]["stat_citations_ge10y"] = int(d.stat_citations_ge10y.sum())
    desc[g]["lead_has_survival_figure"] = int((d.surv_stats_lead_or_infobox > 0).sum())
results["descriptives"] = desc

# pooled citation years for survival statements
cy = units[(units.version == "ref") & (units.n_surv_stats > 0)].merge(ref[["article"]], on="article")
pooled = [y for ys in cy.cite_years for y in ys]
results["survival_statement_citations"] = {
    "n": len(pooled), "median_year": float(np.median(pooled)),
    "iqr": [float(np.percentile(pooled, 25)), float(np.percentile(pooled, 75))],
    "pct_ge10y": float(100 * np.mean(np.array(pooled) <= REF_YEAR - 10))}

# ------------------------------------------------------------ group comparison
def hodges_lehmann(x, y):
    return float(np.median(np.subtract.outer(np.asarray(x, float), np.asarray(y, float))))


def hl_ci(x, y, B=B):
    vals = [hodges_lehmann(rng.choice(x, len(x)), rng.choice(y, len(y))) for _ in range(B)]
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


comp = {}
N, O = ref[ref.group == "neuro"], ref[ref.group == "other"]
for c in ["surv_stats_total", "surv_stats_per_1000_words", "jk_survival_statistics", "neg_terms",
          "jk_negative_terms", "words_prose", "fkgl_lead", "u1_units", "u2a_units", "pageviews_2025",
          "stat_citation_median_year"]:
    x, y = N[c].dropna().values, O[c].dropna().values
    mw = stats.mannwhitneyu(x, y, alternative="two-sided", method="exact")
    comp[c] = {"neuro_median": float(np.median(x)), "other_median": float(np.median(y)),
               "hl_difference": hodges_lehmann(x, y), "hl_ci": hl_ci(x, y), "mw_exact_p": float(mw.pvalue)}
for b in ["u2a_present", "u1_present", "has_prognosis_section"]:
    t = pd.crosstab(ref.group, ref[b]).reindex(index=["neuro", "other"], columns=[False, True], fill_value=0)
    comp[b] = {"table_neuro_other_[no,yes]": t.values.tolist(), "fisher_p": float(stats.fisher_exact(t.values).pvalue)}
results["group_comparison"] = comp

# association between article length and survival figures (all 17)
r = stats.spearmanr(ref.words_prose, ref.surv_stats_total)
results["length_vs_survival_figures"] = {"spearman_rho": float(r.statistic), "p": float(r.pvalue)}
r2 = stats.spearmanr(ref.words_prose, ref.jk_survival_statistics)
results["length_vs_jk_survival_figures"] = {"spearman_rho": float(r2.statistic), "p": float(r2.pvalue)}

# ------------------------------------------------------------ exposure
tot = ref.pageviews_2025.sum()
results["exposure"] = {
    "total_views_2025": int(tot),
    "neuro_views_2025": int(N.pageviews_2025.sum()),
    "views_on_pages_without_u2a_pct": float(100 * ref.loc[~ref.u2a_present, "pageviews_2025"].sum() / tot),
    "neuro_views_on_pages_without_u2a_pct": float(100 * N.loc[~N.u2a_present, "pageviews_2025"].sum() / N.pageviews_2025.sum()),
    "views_on_pages_with_survival_figure_in_lead_pct": float(
        100 * ref.loc[ref.surv_stats_lead_or_infobox > 0, "pageviews_2025"].sum() / tot),
}

# ------------------------------------------------------------ stability
cur = summ[summ.version == "cur"].set_index("article")
refi = summ[summ.version == "ref"].set_index("article")
stab = pd.DataFrame({
    "ref_revid": meta.set_index("title").ref_revid, "cur_revid": meta.set_index("title").cur_revid,
    "bytes_ref": meta.set_index("title").ref_bytes, "bytes_cur": meta.set_index("title").cur_bytes,
    "surv_ref": refi.surv_stats_total, "surv_cur": cur.surv_stats_total,
    "neg_ref": refi.neg_terms, "neg_cur": cur.neg_terms, "pos_ref": refi.pos_terms, "pos_cur": cur.pos_terms,
    "u2a_ref": refi.u2a_present, "u2a_cur": cur.u2a_present, "u1_ref": refi.u1_present, "u1_cur": cur.u1_present,
})
stab["revised"] = stab.ref_revid != stab.cur_revid
stab.to_csv(OUT / "revision_stability.csv")
results["stability"] = {
    "articles_revised_since_reference": int(stab.revised.sum()),
    "articles_with_changed_survival_count": int((stab.surv_ref != stab.surv_cur).sum()),
    "survival_total_ref": int(stab.surv_ref.sum()), "survival_total_cur": int(stab.surv_cur.sum()),
    "max_abs_change_survival": int((stab.surv_cur - stab.surv_ref).abs().max()),
    "u2a_status_changed": int((stab.u2a_ref != stab.u2a_cur).sum()),
    "u1_status_changed": int((stab.u1_ref != stab.u1_cur).sum()),
}

# window sensitivity: replace reference version by end-of-window version where different
if "winend" in set(summ.version):
    w = summ[summ.version == "winend"].set_index("article")
    alt = ref.set_index("article").copy()
    for a in w.index:
        for c in ["surv_stats_total", "surv_stats_prognosis_scope", "valenced_total", "neg_terms", "pos_terms"]:
            alt.loc[a, c] = w.loc[a, c]
    sens = {}
    for c, h in [("surv_stats_total", "jk_survival_statistics"), ("valenced_total", "jk_valenced_terms_total"),
                 ("neg_terms", "jk_negative_terms")]:
        sens[c] = {"spearman_rho": float(stats.spearmanr(alt[c], alt[h]).statistic),
                   "ccc": float(lin_ccc(alt[c], alt[h])),
                   "articles_replaced": list(w.index)}
    results["coding_window_sensitivity"] = sens

(OUT / "results.json").write_text(json.dumps(results, indent=1, default=float))
print(json.dumps(results, indent=1, default=float)[:6000])
