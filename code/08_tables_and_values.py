"""Formatted tables (main and supplementary) and the value dictionary used to
fill every number in the manuscript text (output/tables.json, output/values.json).
"""
import json, pathlib
import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "output"
res = json.loads((OUT / "results.json").read_text())
AR = pd.read_csv(OUT / "article_summary_reference.csv", index_col=0)
S = pd.read_csv(OUT / "statements.csv")
E = pd.read_csv(OUT / "estimates_reference.csv")
C = pd.read_csv(OUT / "citations_reference.csv")
U = pd.read_csv(ROOT / "data/derived/units.csv")
TR = pd.read_csv(OUT / "neuro_headline_traceability.csv")
ST = pd.read_csv(OUT / "revision_stability.csv")
meta = pd.DataFrame(json.loads((ROOT / "data/derived/revisions.json").read_text())["articles"]).set_index("title")
NEURO = AR[AR.group == "neuro"].sort_values("pageviews_2025", ascending=False).index.tolist()
OTHER = AR[AR.group == "other"].sort_values("pageviews_2025", ascending=False).index.tolist()


def pct(k, n, d=1):
    return f"{100 * k / n:.{d}f}"


def npct(k, n, d=1):
    return f"{k} ({pct(k, n, d)}%)"


def iqr(s, d=0, comma=True):
    s = pd.Series(s, dtype=float).dropna()

    def f(v):
        dd = d if (d > 0 or float(v).is_integer()) else 1
        return f"{v:,.{dd}f}" if comma else f"{v:.{dd}f}"
    return f"{f(s.median())} (IQR {f(s.quantile(.25))} to {f(s.quantile(.75))})"


def num(v, d=0):
    return f"{v:,.{d}f}"


ctx = res["context"]
V = {}
# ---------------------------------------------------------------- corpus
D = res["descriptives"]
V["n_articles"] = "17"
V["words_total"] = num(AR.words_prose.sum())
V["words_median_iqr"] = iqr(AR.words_prose)
V["words_neuro_median"] = num(AR.loc[NEURO, "words_prose"].median())
V["words_other_median"] = num(AR.loc[OTHER, "words_prose"].median())
V["prog_section_neuro"] = str(int(AR.loc[NEURO, "prognosis_section"].sum()))
V["views_total_m"] = f"{D['all']['views'] / 1e6:.2f}"
V["views_neuro_m"] = f"{D['neuro']['views'] / 1e6:.2f}"
V["views_neuro_pct"] = pct(D["neuro"]["views"], D["all"]["views"])
V["views_gbm_m"] = f"{D['glioblastoma_views'] / 1e6:.2f}"
V["views_gbm_pct_neuro"] = pct(D["glioblastoma_views"], D["neuro"]["views"])
# ---------------------------------------------------------------- estimates
a = ctx["all"]["all"]
V["n_est"] = str(a["estimates"])
V["n_stmt"] = str(a["statements"])
V["n_est_neuro"] = str(ctx["neuro"]["all"]["estimates"])
V["n_stmt_neuro"] = str(ctx["neuro"]["all"]["statements"])
V["n_est_other"] = str(ctx["other"]["all"]["estimates"])
V["n_stmt_other"] = str(ctx["other"]["all"]["statements"])
V["est_per_article"] = iqr(AR.estimates)
V["est_range"] = f"{int(AR.estimates.min())} to {int(AR.estimates.max())}"
V["est_per_1000"] = iqr(AR.estimates_per_1000_words, 1)
V["est_per_1000_neuro"] = f"{AR.loc[NEURO, 'estimates_per_1000_words'].median():.1f}"
V["est_per_1000_other"] = f"{AR.loc[OTHER, 'estimates_per_1000_words'].median():.1f}"
V["est_neuro_median"] = num(AR.loc[NEURO, "estimates"].median())
_m = AR.loc[OTHER, "estimates"].median()
V["est_other_median"] = num(_m, 0 if float(_m).is_integer() else 1)
V["est_tables"] = str(int(AR.estimates_tables.sum()))
V["est_tables_gbm_astro"] = str(int(AR.loc[["Glioblastoma", "Astrocytoma"], "estimates_tables"].sum()))
h = ctx["all"]["headline"]
V["n_est_hl"] = str(h["estimates"])
V["n_stmt_hl"] = str(h["statements"])
V["n_art_hl"] = str(D["all"]["headline_estimate"])
V["n_art_hl_neuro"] = str(D["neuro"]["headline_estimate"])
V["n_est_hl_neuro"] = str(ctx["neuro"]["headline"]["estimates"])
V["n_stmt_hl_neuro"] = str(ctx["neuro"]["headline"]["statements"])
V["views_hl_pct"] = pct(D["all"]["views_headline_estimate"], D["all"]["views"])
V["views_hl_neuro_pct"] = pct(D["neuro"]["views_headline_estimate"], D["neuro"]["views"])
# endpoints
ep = res["endpoints"]
V["ep_unspec"] = npct(ep["all"].get("survival, unspecified", 0), ep["n_all"])
V["ep_spec"] = npct(ep["specified_all"], ep["n_all"])
V["ep_spec_neuro"] = npct(ep["specified_neuro"], ep["n_neuro"])
V["ep_spec_hl"] = npct(ep["specified_headline"], ep["n_headline"])
V["ep_multi_articles"] = str(ep["articles_with_more_than_one_endpoint"])
for k, lab in [("mortality or death", "ep_mort"), ("progression- or event-free survival", "ep_pfs"),
               ("cure or remission", "ep_cure"), ("relative or net survival", "ep_rel"),
               ("recurrence or relapse", "ep_rec"), ("overall survival", "ep_os"), ("life expectancy", "ep_le"),
               ("disease-specific survival", "ep_dss"), ("other or ambiguous", "ep_other")]:
    V[lab] = str(ep["all"].get(k, 0))
# context
for g in ("all", "neuro", "other"):
    for loc in ("all", "headline", "body"):
        c = ctx[g][loc]
        n = c["statements"]
        for f in ("geography", "period", "subgroup", "population", "diagnostic_setting", "time_origin", "citation",
                  "neither_geo_nor_period", "neither_pop_nor_period"):
            for w in (1, 2, 3):
                V[f"{g}_{loc}_{f}_W{w}"] = npct(c[f"{f}_W{w}"], n)
                V[f"{g}_{loc}_{f}_W{w}_n"] = str(c[f"{f}_W{w}"])
        V[f"{g}_{loc}_all4_W1"] = npct(c["all_four_W1"], n)
        V[f"{g}_{loc}_all4_W3"] = npct(c["all_four_W3"], n)
        V[f"{g}_{loc}_n"] = str(n)
alc = res["article_level_context"]
V["art_geo_W1"] = f"{alc['geography_W1']['median'] * 100:.0f}% (range {alc['geography_W1']['min'] * 100:.0f}% to {alc['geography_W1']['max'] * 100:.0f}%)"
V["art_geo_W1_zero"] = str(alc["geography_W1"]["articles_zero"])
V["art_period_W1"] = f"{alc['period_W1']['median'] * 100:.0f}% (range {alc['period_W1']['min'] * 100:.0f}% to {alc['period_W1']['max'] * 100:.0f}%)"
V["art_period_W1_zero"] = str(alc["period_W1"]["articles_zero"])
V["art_geo_W3_zero"] = str(alc["geography_W3"]["articles_zero"])
V["art_period_W3_zero"] = str(alc["period_W3"]["articles_zero"])
# citations
ca = res["citations"]["all"]
V["cit_occ"] = str(ca["occurrences"])
V["cit_unique"] = str(ca["unique_sources"])
V["cit_dated"] = npct(ca["occ_determinable"], ca["occurrences"])
V["cit_undated"] = str(ca["occ_indeterminate"])
V["cit_undated_access"] = str(ca["year_source"].get("indeterminate (access or archive date only)", 0))
V["cit_median"] = f"{ca['occ_median_year']:.0f} (IQR {ca['occ_q1']:.0f} to {ca['occ_q3']:.0f})"
V["cit_le2016"] = npct(ca["occ_le2016"], ca["occ_determinable"])
V["cit_uniq_dated"] = str(ca["uniq_determinable"])
V["cit_uniq_median"] = f"{ca['uniq_median_year']:.0f}"
V["cit_uniq_le2016"] = npct(ca["uniq_le2016"], ca["uniq_determinable"])
V["cit_disagree"] = str(ca["coins_external_disagreements"])
V["cit_disagree_max"] = f"{ca['disagreement_max_years']:.0f}"
V["cit_coins"] = str(ca["year_source"].get("structured citation metadata", 0))
cn, co = res["citations"]["neuro"], res["citations"]["other"]
V["cit_neuro_le2016"] = npct(cn["occ_le2016"], cn["occ_determinable"])
V["cit_other_le2016"] = npct(co["occ_le2016"], co["occ_determinable"])
V["cit_neuro_median"] = f"{cn['occ_median_year']:.0f}"
V["cit_other_median"] = f"{co['occ_median_year']:.0f}"
st = ca["source_types_unique"]
V["src_registry"] = str(st.get("registry or statistics resource", 0))
V["src_journal"] = str(st.get("other journal article", 0))
V["src_book"] = str(st.get("book or chapter", 0))
V["src_review"] = str(st.get("review or meta-analysis", 0))
V["src_web"] = str(st.get("web page or other", 0))
V["src_trial"] = str(st.get("clinical trial", 0))
V["src_guideline"] = str(st.get("guideline or consensus", 0))
# neuro headline traceability
tr = res["neuro_headline_trace"]
V["tr_est"] = str(tr["estimates"])
V["tr_cited"] = str(tr["cited"])
yrs = tr["source_years"]
V["tr_year_range"] = f"{min(yrs)} to {max(yrs)}"
V["tr_geo_W1"] = str(tr["with_geography_W1"])
V["tr_period_W3"] = str(tr["with_period_W3"])
V["tr_le2016_est"] = str(int(TR.source_years.fillna("").apply(
    lambda s: any(int(y) <= 2016 for y in s.split(" | ") if y)).sum()))
V["tr_registry_est"] = str(int(TR.source_types.fillna("").str.contains("registry").sum()))
# constructs
for g in ("all", "neuro", "other"):
    for k in ("H", "V_general", "V_general_unattributed", "V_individual", "E_context", "E_caveat", "E_evidence",
              "U1_initial", "U2a_initial", "jk_uncertainty_variability", "any_V_or_E", "V_individual_strict"):
        V[f"{g}_{k}"] = str(D[g][k])
V["views_E_caveat_pct"] = pct(D["all"]["views_E_caveat"], D["all"]["views"])
V["views_E_caveat_neuro_pct"] = pct(D["neuro"]["views_E_caveat"], D["neuro"]["views"])
V["views_Vi_neuro_pct"] = pct(D["neuro"]["views_V_individual"], D["neuro"]["views"])
V["views_hl_period_neuro"] = str(D["neuro"]["views_headline_period_W2"])
V["views_hl_geo_neuro_pct"] = pct(D["neuro"]["views_headline_geo_W2"], D["neuro"]["views"])
V["views_hl_geo_pct"] = pct(D["all"]["views_headline_geo_W2"], D["all"]["views"])
V["views_hl_period_pct"] = pct(D["all"]["views_headline_period_W2"], D["all"]["views"])
V["views_other_pct"] = pct(D["other"]["views"], D["all"]["views"])
# readability
V["fkgl_lead"] = iqr(AR.fkgl_lead, 1)
V["fre_lead"] = iqr(AR.fre_lead, 1)
V["fkgl_prog"] = iqr(AR.fkgl_prognosis, 1)
V["n_prog_read"] = str(int(AR.fkgl_prognosis.notna().sum()))
# terminology
who = res["who_terminology"]
V["who_legacy"] = str(sum(1 for a in who if who[a]["legacy_terms"]))
V["who_current"] = str(sum(1 for a in who if who[a]["current_terms"]))
V["who_2021"] = str(sum(1 for a in who if any(t in who[a]["current_terms"] for t in ("2021", "cns5", "fifth edition"))))
# manual comparison
m = res["manual_comparison"]
mw = m["estimates_whole"]
V["man_total"] = str(mw["manual_total"])
V["man_median"] = num(mw["manual_median"])
V["man_ccc"] = f"{mw['ccc']:.2f} (95% CI {mw['ccc_ci'][0]:.2f} to {mw['ccc_ci'][1]:.2f})"
V["man_md"] = f"{mw['mean_diff']:.1f}"
V["man_loa"] = f"{mw['loa'][0]:.1f} to {mw['loa'][1]:.1f}"
mp = m["estimates_prognosis_scope"]
V["man_ccc_scope"] = f"{mp['ccc']:.2f} (95% CI {mp['ccc_ci'][0]:.2f} to {mp['ccc_ci'][1]:.2f})"
V["man_md_scope"] = f"{mp['mean_diff']:.1f}"
V["man_ccc_eval"] = f"{m['evaluative_all']['ccc']:.2f}"
V["man_rho_len_rule"] = f"{m['length_rule_spearman']:.2f}"
V["man_rho_len_man"] = f"{m['length_manual_spearman']:.2f}"
# stability
s = res["stability"]
V["stab_revised"] = str(s["revised_by_nov"])
V["stab_changed"] = str(s["estimate_count_changed"])
V["stab_tot"] = f"{s['estimates_ref_total']} to {s['estimates_cur_total']}"
V["stab_window_edited"] = str(s["edited_in_window"])
V["stab_constructs_changed"] = str(sum(s["construct_changes"].values()))
_ref = U[U.version == "ref"]
V["est_initial_total"] = str(int(_ref.n_estimates_initial.sum()))
V["est_initial_diff"] = str(int(_ref.n_estimates_initial.sum() - _ref.n_estimates.sum()))

# Supplementary Data 1 and 2
_flag = ["H", "V_general", "V_individual", "E_context", "E_caveat", "E_evidence", "U1_initial", "U2a_initial", "U2b_initial"]
_sd1 = _ref[(_ref.n_estimates > 0) | (_ref.n_estimates_initial > 0) | (_ref.n_neg > 0) | (_ref.n_pos > 0) | _ref[_flag].any(axis=1)]
_sd1 = _sd1.assign(location=np.where(_sd1.unit_type == "infobox", "infobox", np.where(_sd1.lead, "lead", "body")))
_sd1[["article", "group", "revid", "unit_id", "section", "unit_type", "location", "text", "n_estimates", "estimates",
      "n_estimates_initial", "neg_terms", "pos_terms"] + _flag + ["V_general_attributed", "cue_geography", "cue_subgroup",
      "cue_period", "cue_time_origin", "cite_ids"]].to_csv(OUT / "Supplementary_Data_1.csv", index=False)
E[["article", "group", "revid", "unit_id", "estimate_idx", "value", "kind", "endpoint", "headline", "section", "unit_type"]].to_csv(
    OUT / "Supplementary_Data_2.csv", index=False)
V["n_units_flagged"] = str(len(_sd1))
assert len(E) == int(V["n_est"])
SURVF = ["survival, unspecified", "overall survival", "relative or net survival", "disease-specific survival"]
_sf = E[E.endpoint.isin(SURVF)]
V["surv_family_n"] = str(len(_sf))
V["surv_family_explicit"] = npct(int(_sf.endpoint.isin(SURVF[1:]).sum()), len(_sf))
V["n_other_endpoint"] = str(int((E.endpoint == "other or ambiguous").sum()))
V["cit_missing"] = str(ca["year_source"].get("missing", 0))
_r0 = U[U.version == "ref"]
V["est_initial_removed"] = str(int((_r0.n_estimates_initial - _r0.n_estimates).clip(lower=0).sum()))
V["est_initial_added"] = str(int((_r0.n_estimates - _r0.n_estimates_initial).clip(lower=0).sum()))
# content stability: statements whose text differs between versions
def _stmt_texts(ver):
    d = U[(U.version == ver) & (U.n_estimates > 0)]
    return {a: set(g.text) for a, g in d.groupby("article")}
_ref_t, _win_t, _cur_t = _stmt_texts("ref"), _stmt_texts("winend"), _stmt_texts("cur")
_win_arts = set(U[U.version == "winend"].article)
V["stab_window_stmt_changed"] = str(sum(len(_ref_t.get(a, set()) - _win_t.get(a, set())) for a in _ref_t if a in _win_arts))
V["stab_window_art_text_changed"] = str(sum(1 for a in _ref_t if a in _win_arts and _ref_t.get(a, set()) != _win_t.get(a, set())))
V["stab_cur_stmt_changed"] = str(sum(len(_ref_t.get(a, set()) - _cur_t.get(a, set())) for a in _ref_t))
V["stab_cur_art_text_changed"] = str(sum(1 for a in _ref_t if _ref_t.get(a, set()) != _cur_t.get(a, set())))
# references used in the Discussion
V["gbm_headline_n"] = str(int(AR.loc["Glioblastoma", "estimates_headline"]))
import re as _re
V = {k: _re.sub(r"(?<![\w.])-(?=\d)", "\u2212", v) for k, v in V.items()}
(OUT / "values.json").write_text(json.dumps(V, indent=1, ensure_ascii=False))

# ================================================================= tables
T = {}
# Table 1
rows = []
for g, lab in (("neuro", "Neuro-oncology"), (None, None)):
    pass
t1rows = []
for lab, names in (("Neuro-oncology", NEURO), ("Comparator cancers", OTHER)):
    t1rows.append([lab] + [""] * 7)
    for a in names:
        x = AR.loc[a]
        ce = C[C.article == a]
        und = int(ce.pub_year.isna().sum())
        med = ce.pub_year.median()
        t1rows.append([a, f"{int(x.ref_revid)} ({str(x.ref_timestamp)[:10]})", f"{int(x.words_prose):,}",
                       "Yes" if x.prognosis_section else "No",
                       f"{int(x.estimates)} ({int(x.estimates_headline)})", str(int(x.statements)),
                       ("NA" if np.isnan(med) else f"{med:.0f}") + (f" ({und})" if und else ""),
                       f"{x.pageviews_2025 / 1000:,.1f}"])
T["table1"] = {"header": ["Article", "Revision ID (date)", "Prose words", "Prognosis section",
                          "Estimates (lead or infobox)", "Statements with estimates",
                          "Median source year (undated)", "Page views 2025 (thousands)"], "rows": t1rows}

# Table 2: principal results
def cell(g, loc, f, w):
    c = ctx[g][loc]
    return f"{c[f + f'_W{w}']}/{c['statements']} ({pct(c[f + f'_W{w}'], c['statements'], 0)}%)"


GROUPS3 = ("neuro", "other", "all")


def cnt(g, loc, f, w):
    c = ctx[g][loc]
    return f"{c[f + f'_W{w}']} ({pct(c[f + f'_W{w}'], c['statements'], 0)}%)"


SPEC = ["progression- or event-free survival", "relative or net survival", "disease-specific survival",
        "overall survival", "recurrence or relapse", "cure or remission", "mortality or death", "life expectancy"]
t2 = []
t2.append(["Numerical prognostic estimates", "", "", ""])
for lab_, fn in [
    ("Survival or prognostic figures, article-level assessment", lambda g: str(int(AR.loc[NEURO if g == 'neuro' else OTHER if g == 'other' else AR.index, 'jk_survival_statistics'].sum()))),
    ("Estimates; statements containing estimates", lambda g: f"{ctx[g]['all']['estimates']}; {ctx[g]['all']['statements']}"),
    ("Estimates per article, median (IQR)", lambda g: iqr(AR.loc[NEURO if g == 'neuro' else OTHER if g == 'other' else AR.index, 'estimates']).replace("IQR ", "")),
    ("Articles with estimates in lead or infobox", lambda g: str(D[g]["headline_estimate"])),
    ("Estimates in lead or infobox", lambda g: str(ctx[g]["headline"]["estimates"])),
    ("Endpoint stated beyond generic survival terms", lambda g: npct(
        int(E[(E.group == g) | (g == 'all')].endpoint.isin(SPEC).sum()), int(((E.group == g) | (g == 'all')).sum()), 0)),
]:
    t2.append([lab_] + [fn(g) for g in GROUPS3])
for loc, ltxt in (("headline", "lead or infobox"), ("body", "remaining article")):
    t2.append([f"Statements in {ltxt}: cue in sentence; in paragraph", "", "", ""])
    t2.append(["Statements, n"] + [str(ctx[g][loc]["statements"]) for g in GROUPS3])
    for f, lab_ in [("geography", "Geographical or registry source"), ("subgroup", "Clinical subgroup or treatment"),
                    ("diagnostic_setting", "Molecular diagnosis or disease setting"), ("period", "Period"),
                    ("citation", "Citation")]:
        t2.append([lab_] + [f"{cnt(g, loc, f, 1)}; {cnt(g, loc, f, 3)}" for g in GROUPS3])
t2.append(["Cited sources (citation occurrences)", "", "", ""])
for lab_, fn in [
    ("Occurrences; unique sources", lambda g: f"{res['citations'][g]['occurrences']}; {res['citations'][g]['unique_sources']}"),
    ("Publication year determinable", lambda g: npct(res['citations'][g]['occ_determinable'], res['citations'][g]['occurrences'], 0)),
    ("Published 2016 or earlier, of dated", lambda g: npct(res['citations'][g]['occ_le2016'], res['citations'][g]['occ_determinable'], 0)),
]:
    t2.append([lab_] + [fn(g) for g in GROUPS3])
t2.append(["Heterogeneity and uncertainty (articles)", "", "", ""])
t2.append(["Uncertainty or variability addressed (article-level assessment)"] + [str(D[g]["jk_uncertainty_variability"]) for g in GROUPS3])
for k, lab_ in [("H", "Heterogeneity (H)"), ("V_general", "General variability or uncertainty (Vg)"),
                ("V_individual", "Individual variability (Vi), broader definition"),
                ("V_individual_strict", "Individual variability (Vi), strict definition"),
                ("E_context", "Contextual qualification of estimates (Ec)"),
                ("E_caveat", "Explicit interpretive caveat (Ex)"), ("E_evidence", "Evidence uncertainty (Ee)")]:
    t2.append([lab_] + [str(D[g][k]) for g in GROUPS3])
t2.append(["Sensitivity analysis: initial rule set", "", "", ""])
t2.append(["Estimates"] + [str(int(U[(U.version == "ref") & ((U.group == g) | (g == "all"))].n_estimates_initial.sum())) for g in GROUPS3])
t2.append(["U1 (variability) / U2a (caveat or qualification), articles"] + [f"{D[g]['U1_initial']} / {D[g]['U2a_initial']}" for g in GROUPS3])
T["table2"] = {"header": ["Measure", f"Neuro-oncology (n = 9)", f"Comparator cancers (n = 8)", "All (n = 17)"],
               "rows": t2, "subheads": [r[0] for r in t2 if r[1:] == ["", "", ""]]}

# Supplementary tables ------------------------------------------------
lab = {"H": "H", "V_general": "Vg", "V_individual": "Vi", "E_context": "Ec", "E_caveat": "Ex", "E_evidence": "Ee"}
ref = U[U.version == "ref"]
rows = []
for r in ref[ref[["V_general", "V_individual", "E_context", "E_caveat", "E_evidence"]].any(axis=1)].itertuples():
    cs = [lab[c] for c in ["V_general", "V_individual", "E_context", "E_caveat", "E_evidence"] if getattr(r, c)]
    if r.V_general and r.V_general_attributed:
        cs[cs.index("Vg")] = "Vg (attributed)"
    rows.append([r.article, r.section, ", ".join(cs), r.text])
grp = dict(zip(AR.index, AR.group))
rows.sort(key=lambda z: (grp[z[0]] != "neuro", z[0]))
T["S1"] = {"header": ["Article", "Section", "Construct", "Statement"], "rows": rows}

er = []
for k in ["survival, unspecified", "overall survival", "relative or net survival", "disease-specific survival",
          "progression- or event-free survival", "recurrence or relapse", "cure or remission", "mortality or death",
          "life expectancy", "other or ambiguous"]:
    er.append([k] + [str(ep[g].get(k, 0)) for g in ("neuro", "other", "headline", "all")])
T["S2"] = {"header": ["Endpoint category", "Neuro-oncology", "Comparator", "Lead or infobox", "All"], "rows": er}

wr = []
for g, gl in (("neuro", "Neuro-oncology"), ("other", "Comparator"), ("all", "All")):
    for loc, ll in (("headline", "lead or infobox"), ("body", "remaining article"), ("all", "all")):
        c = ctx[g][loc]
        n = c["statements"]
        wr.append([f"{gl}, {ll}", str(n)] + [
            " / ".join(str(c[f"{f}_W{w}"]) for w in (1, 2, 3)) for f in
            ("geography", "subgroup", "diagnostic_setting", "period", "time_origin", "citation")]
            + [f"{c['endpoint_specified']}", " / ".join(str(c[f'all_four_W{w}']) for w in (1, 2, 3))])
T["S3"] = {"header": ["Statements", "n", "Geographical or registry source", "Clinical subgroup or treatment",
                      "Molecular diagnosis or disease setting", "Period", "Time origin", "Citation",
                      "Endpoint stated", "All four profile components"],
           "rows": wr}

src = []
for g, gl in (("neuro", "Neuro-oncology"), ("other", "Comparator"), ("all", "All")):
    c = res["citations"][g]
    src.append([gl, str(c["occurrences"]), str(c["unique_sources"]), str(c["occ_determinable"]),
                str(c["occ_indeterminate"]), f"{c['occ_median_year']:.0f}",
                npct(c["occ_le2016"], c["occ_determinable"]),
                f"{c['uniq_median_year']:.0f}", npct(c["uniq_le2016"], c["uniq_determinable"]),
                "; ".join(f"{k} {v}" for k, v in c["source_types_unique"].items())])
T["S4"] = {"header": ["Group", "Occurrences", "Unique sources", "Dated occurrences", "Undated", "Median year",
                      "2016 or earlier", "Median year (unique)", "2016 or earlier (unique)", "Source types (unique)"],
           "rows": src}

T["S5"] = {"header": ["Article", "Location", "Estimate", "Endpoint", "Statement", "Source years", "Source types"],
           "rows": [[r.article, r.location, r.estimate, r.endpoint, r.statement,
                     r.source_years if isinstance(r.source_years, str) else "undated",
                     r.source_types] for r in TR.itertuples()]}
T["S6"] = {"header": ["Article", "Legacy designations found", "Current designations found"],
           "rows": [[a, who[a]["legacy_terms"] or "none", who[a]["current_terms"] or "none"] for a in NEURO]}
mrows = []
for k, l in [("estimates_whole", "Estimates, whole article"), ("estimates_prognosis_scope", "Estimates, lead, infobox and prognosis sections"),
             ("evaluative_all", "Evaluative terms, all"), ("evaluative_negative", "Evaluative terms, negative"),
             ("evaluative_positive", "Evaluative terms, positive or neutral")]:
    x = m[k]
    mrows.append([l, str(x["manual_total"]), str(x["rule_total"]),
                  f"{x['spearman']:.2f} ({x['spearman_ci'][0]:.2f} to {x['spearman_ci'][1]:.2f})",
                  f"{x['ccc']:.2f} ({x['ccc_ci'][0]:.2f} to {x['ccc_ci'][1]:.2f})",
                  f"{x['mean_diff']:.1f} ({x['loa'][0]:.1f} to {x['loa'][1]:.1f})"])
T["S7"] = {"header": ["Measure", "Manual total", "Rule-based total", "Spearman ρ (95% CI)", "CCC (95% CI)",
                      "Mean difference (limits of agreement)"], "rows": mrows}
T["S8"] = {"header": ["Article", "Estimates, manual", "Estimates, rule-based", "Negative terms, manual",
                      "Negative terms, rule-based", "Positive or neutral, manual", "Positive or neutral, rule-based"],
           "rows": [[a, str(int(AR.loc[a, "jk_survival_statistics"])), str(int(AR.loc[a, "estimates"])),
                     str(int(AR.loc[a, "jk_negative_terms"])), str(int(AR.loc[a, "neg_terms"])),
                     str(int(AR.loc[a, "jk_positive_neutral_terms"])), str(int(AR.loc[a, "pos_terms"]))]
                    for a in NEURO + OTHER]}
yn = lambda v: "Yes" if v else "No"
T["S9"] = {"header": ["Article", "U1 (initial)", "U2a (initial)", "Vg", "Vi (broader)", "Vi (strict)", "Ec", "Ex", "Ee"],
           "rows": [[a] + [yn(AR.loc[a, c]) for c in ["U1_initial", "U2a_initial", "V_general", "V_individual", "V_individual_strict",
                                                       "E_context", "E_caveat", "E_evidence"]] for a in NEURO + OTHER]}
srows = []
for r in ST.set_index("article").loc[NEURO + OTHER].reset_index().itertuples():
    srows.append([r.article, str(r.edits_to_window_end), f"{r.estimates_ref} / {r.estimates_winend}",
                  f"{r.cur_revid} ({r.cur_date})", f"{r.estimates_ref} / {r.estimates_cur}",
                  "unchanged" if all(getattr(r, f"{c}_ref") == getattr(r, f"{c}_cur") for c in
                                     ["V_individual", "E_context", "E_caveat", "V_general"]) else "changed"])
T["S10"] = {"header": ["Article", "Edits 22 to 28 Jan 2026", "Estimates (reference / 28 Jan)",
                       "Revision of 30 Nov 2026", "Estimates (reference / 30 Nov)", "Constructs"], "rows": srows}

# Table 4: consultation approaches (corpus observations computed; citations as keys resolved at build)
nh = ctx["neuro"]["headline"]
T["table4"] = {"header": ["Feature of the online text", "Observation in this corpus", "Possible difficulty (hypothetical)", "Approach in consultation"],
    "rows": [
        ["Typical or median survival without its distribution",
         "Glioblastoma lead: typical survival of 10 to 13 months, with no statement that individual outcomes vary",
         "Figure read as an expected or maximum survival time",
         "Clarify what the figure represents (for example a median); explain that it describes a population distribution and, if the patient wishes, describe a range of scenarios [@gould,@kirkeboen,@kiely,@nahm]"],
        ["Clinical population incompletely specified",
         f"No neuro-oncology lead or infobox statement named a molecular diagnosis or disease setting; {nh['geography_W1']} of {nh['statements']} named a geographical or registry source",
         "Estimate assumed to apply to everyone with the diagnosis",
         "Establish the integrated diagnosis and disease setting, and determine whether the population underlying the estimate is clinically relevant to the patient [@louis,@weller,@sperduto]"],
        ["Period not stated",
         f"No period stated for any of the {nh['statements']} neuro-oncology lead or infobox statements, even at paragraph level",
         "Older estimates taken to reflect current diagnosis and treatment",
         "Discuss changes in classification and treatment since the source cohort was diagnosed [@louis,@weller]"],
        ["Non-identical estimates for the same quantity",
         "Glioblastoma five-year survival given as below 10%, fewer than 5 to 10%, fewer than 1 to 3% and 6.8%",
         "Perceived contradiction; uncertainty about which figure to trust",
         "Establish whether differences reflect population, endpoint, period or source accuracy before discussing which estimates are relevant to the patient [@gilligan]"],
        ["Prognostic factors without individual variability",
         f"Heterogeneity in {D['all']['H']} of 17 articles; individual variability in {D['all']['V_individual']} (broader definition)",
         "Subgroup membership read as determining the individual outcome",
         "Explain that outcomes vary within clinically similar groups [@han,@kirkeboen]"],
        ["Different endpoints in one article",
         f"More than one endpoint category in {ep['articles_with_more_than_one_endpoint']} articles; generic survival terms for {ep['all'].get('survival, unspecified', 0)} of {ep['n_all']} estimates",
         "Survival, progression-free survival and recurrence treated as interchangeable",
         "Name the endpoint and its time origin when discussing any figure"],
        ["Technical prognostic text",
         f"Median Flesch-Kincaid grade {AR.fkgl_prognosis.median():.1f} in prognosis sections",
         "Difficulty interpreting the text without support",
         "Use plain language and check understanding [@gilligan]"],
        ["Estimates encountered before preferences are known",
         f"Estimates in the lead or infobox of {D['neuro']['headline_estimate']} of 9 neuro-oncology articles",
         "Information exceeds the level of detail the patient wished to receive",
         "Ask what has been read and establish information preferences before further discussion [@malmstrom,@applebaum,@gilligan]"],
    ]}

# Table 3: neuro-oncology lead and infobox statements with estimates
Sx = S[(S.group == "neuro") & S.headline].copy()
Ex_ = E[(E.group == "neuro") & E.headline]
C_ = C[C.group == "neuro"] if "group" in C.columns else C
t3 = []
order_a = [a for a in NEURO if a in set(Sx.article)]
for a in order_a:
    for r in Sx[Sx.article == a].itertuples():
        ests = Ex_[(Ex_.article == a) & (Ex_.unit_id == r.unit_id)]
        cits = C[(C.article == a) & (C.unit_id == r.unit_id)].drop_duplicates("source_key")
        yrs = sorted(int(y) for y in cits.pub_year.dropna())
        types = sorted(set(cits.source_type))
        src = "; ".join(f"{t}" for t in types) + (f" ({', '.join(map(str, yrs))})" if yrs else " (undated)")
        loc_ = "Infobox" if r.unit_type == "infobox" else "Lead"
        quals = []
        if r.geography_W3:
            quals.append("geographical source")
        if r.subgroup_W1:
            quals.append("clinical subgroup or treatment")
        if r.diagnostic_setting_W3:
            quals.append("molecular diagnosis or setting")
        t3.append([a, loc_, ", ".join(ests.value.str.replace("–", " to ", regex=False)),
                   "; ".join(sorted(set(ests.endpoint))), ", ".join(quals) or "none",
                   "yes" if r.period_W3 else "no", src])
T["table3"] = {"header": ["Article", "Location", "Estimates", "Endpoint category", "Context cues (sentence or paragraph)", "Period stated", "Cited sources (publication years)"],
               "rows": t3}

T["S11"] = {"header": ["Item (original German)", "English translation", "Response"], "rows": [
    ["Anzahl expliziter Überlebenskennzahlen (z.B. medianes Überleben, 5-Jahres-Überleben)",
     "Number of explicit survival figures (e.g. median survival, 5-year survival)", "Count; free-text note"],
    ["Negative prognostische Begriffe vorhanden (ja/nein)", "Negative prognostic terms present (yes/no)", "Yes or no; free-text note"],
    ["Falls ja: Anzahl negativer Begriffe", "If yes: number of negative terms", "Count; note on positive or neutral terms"],
    ["Heterogenität der Prognose thematisiert (ja/nein)", "Heterogeneity of prognosis addressed (yes/no)", "Yes or no"],
    ["Unsicherheit / Variabilität explizit thematisiert (ja/nein)", "Uncertainty or variability explicitly addressed (yes/no)", "Yes or no"],
]}
for _t in T.values():
    _t["rows"] = [[_re.sub(r"(?<![\w.])-(?=\d)", "\u2212", c) if isinstance(c, str) else c for c in r] for r in _t["rows"]]
(OUT / "tables.json").write_text(json.dumps(T, indent=1, ensure_ascii=False))
for k, t in T.items():
    pd.DataFrame([r[:len(t["header"])] for r in t["rows"]], columns=t["header"]).to_csv(OUT / f"table_{k}.csv", index=False)
print(len(V), "values;", {k: len(v["rows"]) for k, v in T.items()})
