"""Article-, statement- and estimate-level analyses.

Primary analysis: final rule set applied to the reference revisions.
Context is assessed in three nested windows:
  W1  the statement (sentence, list-item sentence, table row with column
      headers and caption, or infobox row)
  W2  W1 plus the preceding and following sentence of the same paragraph or
      list item
  W3  the whole paragraph or list item; for list items and table rows, also
      the paragraph immediately preceding the list or table
All resampling uses a fixed seed. Outputs: output/*.csv, output/results.json.
"""
import json, re, sys, pathlib
import numpy as np
import pandas as pd
import pyphen
from scipy import stats

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
import prognosis_rules as R  # noqa: E402

OUT = ROOT / "output"
OUT.mkdir(exist_ok=True)
SEED, B = 20260130, 10000
rng = np.random.default_rng(SEED)

units = pd.read_csv(ROOT / "data/derived/units.csv")
est = pd.read_csv(ROOT / "data/derived/estimates.csv")
cit = pd.read_csv(ROOT / "data/derived/citations.csv", dtype={"pmid": str})
jk = pd.read_csv(ROOT / "data/human_coding/rater_jk_page_level.csv")
meta = pd.DataFrame(json.loads((ROOT / "data/derived/revisions.json").read_text())["articles"])
pv = pd.read_csv(ROOT / "data/derived/pageviews_2025_monthly.csv")
views = pv.groupby("article")["views"].sum()
GROUP = dict(zip(meta.title, meta.group))
NEURO = [a for a in meta.title if GROUP[a] == "neuro"]
OTHER = [a for a in meta.title if GROUP[a] == "other"]
CONSTRUCTS = ["H", "V_general", "V_general_attributed", "V_individual", "V_individual_strict", "E_context", "E_caveat", "E_evidence"]
res = {"seed": SEED, "bootstrap_replicates": B}


def frac(k, n):
    return float(k) / n if n else float("nan")


# ================================================================ context windows
ref = units[units.version == "ref"].copy()
ref["cites"] = ref.cite_ids.apply(json.loads)
ref["has_cite"] = ref.cites.apply(len) > 0
by_block = {k: g.sort_values("sent_idx") for k, g in ref.groupby(["article", "block_id"])}


def window_units(r, w):
    blk = by_block[(r.article, r.block_id)]
    if w == 1 or r.unit_type in ("infobox", "caption"):
        sel = blk[blk.unit_id == r.unit_id]
    elif w == 2:
        if r.unit_type == "table_row":
            sel = blk[blk.unit_id == r.unit_id]
        else:
            sel = blk[(blk.sent_idx >= r.sent_idx - 1) & (blk.sent_idx <= r.sent_idx + 1)]
    else:
        if r.unit_type == "table_row":
            sel = blk[blk.unit_id == r.unit_id]
        else:
            sel = blk
        if pd.notna(r.prev_block_id) and r.unit_type in ("list_item", "table_row"):
            prev = by_block.get((r.article, int(r.prev_block_id)))
            if prev is not None:
                sel = pd.concat([prev, sel])
    return sel


S = ref[ref.n_estimates > 0].copy()  # statements containing estimates
E = est[est.version == "ref"].copy()
E["specified"] = E.endpoint.isin(R.ENDPOINT_SPECIFIED)
spec_by_stmt = E.groupby(["article", "unit_id"]).specified.all()
rows = []
for r in S.itertuples():
    rec = {"article": r.article, "unit_id": r.unit_id}
    for w in (1, 2, 3):
        sel = window_units(r, w)
        txt = " ".join(sel.text)
        cues = R.context_cues(txt)
        rec[f"geography_W{w}"] = cues["geography"]
        rec[f"subgroup_W{w}"] = cues["subgroup"]
        rec[f"population_W{w}"] = cues["geography"] or cues["subgroup"]
        rec[f"diagnostic_setting_W{w}"] = cues["diagnostic_setting"]
        rec[f"period_W{w}"] = cues["period"]
        rec[f"time_origin_W{w}"] = cues["time_origin"]
        rec[f"citation_W{w}"] = bool(sel.has_cite.any())
    rec["endpoint_specified"] = bool(spec_by_stmt.loc[(r.article, r.unit_id)])
    rows.append(rec)
ctx = pd.DataFrame(rows)
S = S.merge(ctx, on=["article", "unit_id"])
S["headline"] = S.lead  # lead prose or infobox
for w in (1, 2, 3):
    S[f"profile_W{w}"] = (S[f"population_W{w}"].astype(int) + S[f"period_W{w}"].astype(int)
                          + S.endpoint_specified.astype(int) + S[f"citation_W{w}"].astype(int))
    S[f"neither_pop_nor_period_W{w}"] = ~S[f"population_W{w}"] & ~S[f"period_W{w}"]
    S[f"neither_geo_nor_period_W{w}"] = ~S[f"geography_W{w}"] & ~S[f"period_W{w}"]
# explicit caveat in the same section as the statement
cav_sec = set(map(tuple, ref.loc[ref.E_caveat, ["article", "section"]].values))
S["caveat_same_section"] = [(a, s) in cav_sec for a, s in zip(S.article, S.section)]
S.to_csv(OUT / "statements.csv", index=False)
E = E.merge(S[["article", "unit_id", "headline", "section", "unit_type"]], on=["article", "unit_id"])
E.to_csv(OUT / "estimates_reference.csv", index=False)

FLAGS = ["geography", "subgroup", "population", "diagnostic_setting", "period", "time_origin", "citation"]


def context_summary(d):
    out = {"statements": int(len(d)), "estimates": int(d.n_estimates.sum())}
    for w in (1, 2, 3):
        for f in FLAGS:
            out[f"{f}_W{w}"] = int(d[f"{f}_W{w}"].sum())
        out[f"neither_pop_nor_period_W{w}"] = int(d[f"neither_pop_nor_period_W{w}"].sum())
        out[f"neither_geo_nor_period_W{w}"] = int(d[f"neither_geo_nor_period_W{w}"].sum())
        out[f"profile_W{w}"] = {str(k): int(v) for k, v in d[f"profile_W{w}"].value_counts().sort_index().items()}
        out[f"all_four_W{w}"] = int((d[f"profile_W{w}"] == 4).sum())
    out["endpoint_specified"] = int(d.endpoint_specified.sum())
    out["caveat_same_section"] = int(d.caveat_same_section.sum())
    return out


ctxres = {}
for g, gd in (("all", S), ("neuro", S[S.group == "neuro"]), ("other", S[S.group == "other"])):
    ctxres[g] = {"all": context_summary(gd), "headline": context_summary(gd[gd.headline]),
                 "body": context_summary(gd[~gd.headline])}
res["context"] = ctxres

# article-level distribution of statement-level proportions (clustering by article)
art_ctx = S.groupby("article").agg(
    statements=("unit_id", "size"),
    geography_W1=("geography_W1", "mean"), period_W1=("period_W1", "mean"),
    population_W1=("population_W1", "mean"), neither_geo_nor_period_W1=("neither_geo_nor_period_W1", "mean"),
    geography_W3=("geography_W3", "mean"), period_W3=("period_W3", "mean"),
    neither_geo_nor_period_W3=("neither_geo_nor_period_W3", "mean"),
    citation_W1=("citation_W1", "mean"), endpoint_specified=("endpoint_specified", "mean"))
art_ctx.to_csv(OUT / "article_context.csv")
res["article_level_context"] = {
    c: {"median": float(art_ctx[c].median()), "min": float(art_ctx[c].min()), "max": float(art_ctx[c].max()),
        "articles_zero": int((art_ctx[c] == 0).sum())}
    for c in art_ctx.columns if c != "statements"}

# endpoints
res["endpoints"] = {
    "all": E.endpoint.value_counts().to_dict(),
    "neuro": E[E.group == "neuro"].endpoint.value_counts().to_dict(),
    "other": E[E.group == "other"].endpoint.value_counts().to_dict(),
    "headline": E[E.headline].endpoint.value_counts().to_dict(),
    "specified_all": int(E.specified.sum()), "n_all": int(len(E)),
    "specified_neuro": int(E[E.group == "neuro"].specified.sum()), "n_neuro": int((E.group == "neuro").sum()),
    "specified_headline": int(E[E.headline].specified.sum()), "n_headline": int(E.headline.sum()),
    "articles_with_more_than_one_endpoint": int((E.groupby("article").endpoint.nunique() > 1).sum()),
}

# ================================================================ citations
C = cit.copy()
C["determinable"] = C.pub_year.notna()
C["old"] = C.pub_year <= 2016


def cite_summary(d):
    det = d[d.determinable]
    uniq = d.drop_duplicates("source_key")
    udet = uniq[uniq.determinable]
    return {
        "occurrences": int(len(d)), "unique_sources": int(d.source_key.nunique()),
        "occ_determinable": int(len(det)), "occ_indeterminate": int((~d.determinable).sum()),
        "occ_median_year": float(det.pub_year.median()) if len(det) else None,
        "occ_q1": float(det.pub_year.quantile(.25)) if len(det) else None,
        "occ_q3": float(det.pub_year.quantile(.75)) if len(det) else None,
        "occ_le2016": int(det.old.sum()),
        "uniq_determinable": int(len(udet)), "uniq_median_year": float(udet.pub_year.median()) if len(udet) else None,
        "uniq_le2016": int(udet.old.sum()),
        "source_types_unique": uniq.source_type.value_counts().to_dict(),
        "year_source": d.pub_year_source.value_counts().to_dict(),
        "coins_external_disagreements": int(d.year_disagreement.sum()),
        "disagreement_max_years": float((d.coins_year - d[["crossref_year", "pubmed_year"]].bfill(axis=1).iloc[:, 0]).abs().max()),
    }


res["citations"] = {"all": cite_summary(C), "neuro": cite_summary(C[C.group == "neuro"]),
                    "other": cite_summary(C[C.group == "other"])}
hl_units = set(map(tuple, S.loc[S.headline, ["article", "unit_id"]].values))
C["headline"] = [(a, u) in hl_units for a, u in zip(C.article, C.unit_id)]
res["citations"]["headline"] = cite_summary(C[C.headline])
res["citations"]["neuro_headline"] = cite_summary(C[C.headline & (C.group == "neuro")])
C.to_csv(OUT / "citations_reference.csv", index=False)

# source traceability of neuro-oncology headline estimates (metadata only)
trace = []
for r in E[(E.group == "neuro") & E.headline].itertuples():
    st = S[(S.article == r.article) & (S.unit_id == r.unit_id)].iloc[0]
    cc = C[(C.article == r.article) & (C.unit_id == r.unit_id)]
    trace.append({
        "article": r.article, "location": "infobox" if st.unit_type == "infobox" else "lead",
        "estimate": r.value, "endpoint": r.endpoint, "statement": st.text,
        "n_citations": int(len(cc)),
        "source_titles": " | ".join(sorted(set(cc.title.fillna("").astype(str)))),
        "source_years": " | ".join(str(int(y)) for y in sorted(set(cc.pub_year.dropna()))),
        "source_types": " | ".join(sorted(set(cc.source_type))),
        "source_dois": " | ".join(sorted(set(cc.doi.dropna().astype(str)))),
        "source_pmids": " | ".join(sorted(set(cc.pmid.dropna().astype(str)))),
        "geography_W1": st.geography_W1, "period_W1": st.period_W1, "geography_W3": st.geography_W3,
        "period_W3": st.period_W3,
    })
trace = pd.DataFrame(trace)
trace.to_csv(OUT / "neuro_headline_traceability.csv", index=False)
res["neuro_headline_trace"] = {
    "estimates": int(len(trace)), "articles": int(trace.article.nunique()) if len(trace) else 0,
    "cited": int((trace.n_citations > 0).sum()),
    "source_years": sorted(set(int(y) for s in trace.source_years for y in s.split(" | ") if y)),
    "source_types": trace.source_types.value_counts().to_dict(),
    "with_geography_W1": int(trace.geography_W1.sum()), "with_period_W1": int(trace.period_W1.sum()),
    "with_geography_W3": int(trace.geography_W3.sum()), "with_period_W3": int(trace.period_W3.sum()),
}

# ================================================================ article level
_DIC = pyphen.Pyphen(lang="en_US")
_WORD = re.compile(r"[A-Za-z]+(?:['-][A-Za-z]+)*")


def readability(text):
    words = _WORD.findall(text)
    sents = max(1, len(re.findall(r"[.!?]+(?:\s|$)", text)))
    if not words:
        return np.nan, np.nan
    syl = sum(max(1, len(_DIC.inserted(w.lower()).split("-"))) for w in words)
    wps, spw = len(words) / sents, syl / len(words)
    return 0.39 * wps + 11.8 * spw - 15.59, 206.835 - 1.015 * wps - 84.6 * spw


LEGACY = re.compile(r"anaplastic astrocytoma|anaplastic oligodendroglioma|glioblastoma multiforme|"
                    r"secondary glioblastoma|primary glioblastoma|oligoastrocytoma|primitive neuroectodermal|"
                    r"\bpnets?\b|(?:who )?grade (?:ii|iii|iv)\b", re.I)
CURRENT = re.compile(r"cns who grade|idh[- ]mutant|idh[- ]wild[- ]?type|1p/19q[- ]codeleted|"
                     r"wnt[- ]activated|shh[- ]activated|zfta|\bpfa\b|\bpfb\b|mn1|h3 k27|"
                     r"2021 (?:who|world health organization)|who 2021|cns5|fifth edition", re.I)


def article_row(a, d, version):
    prose = d[d.unit_type.isin(["prose", "list_item", "caption"])]
    lead_text = " ".join(d[d.lead & (d.unit_type == "prose")].text)
    prog_text = " ".join(prose[prose.prognosis_section].text)
    st = d[d.n_estimates > 0]
    row = {"article": a, "group": GROUP[a], "version": version,
           "words_prose": int(prose.n_words.sum()),
           "prognosis_section": bool(d.prognosis_section.any()),
           "estimates": int(d.n_estimates.sum()), "statements": int(len(st)),
           "estimates_headline": int(d.loc[d.lead, "n_estimates"].sum()),
           "estimates_tables": int(d.loc[d.unit_type == "table_row", "n_estimates"].sum()),
           "estimates_prognosis_scope": int(d.loc[d.lead | d.prognosis_section | (d.unit_type == "infobox"), "n_estimates"].sum()),
           "neg_terms": int(d.n_neg.sum()), "pos_terms": int(d.n_pos.sum()),
           "fkgl_lead": readability(lead_text)[0] if lead_text else np.nan,
           "fre_lead": readability(lead_text)[1] if lead_text else np.nan,
           "fkgl_prognosis": readability(prog_text)[0] if len(prog_text.split()) >= 30 else np.nan,
           "legacy_terms": "; ".join(sorted(set(m.group(0).lower() for t in d.text for m in LEGACY.finditer(t)))),
           "current_terms": "; ".join(sorted(set(m.group(0).lower() for t in d.text for m in CURRENT.finditer(t))))}
    for c in CONSTRUCTS + ["U1_initial", "U2a_initial", "U2b_initial"]:
        row[c] = bool(d[c].any())
        row[c + "_n"] = int(d[c].sum())
    row["V_general_unattributed"] = bool((d.V_general & ~d.V_general_attributed).any())
    row["estimates_per_1000_words"] = 1000 * row["estimates"] / row["words_prose"]
    return row


arts = []
for (a, v), d in units.groupby(["article", "version"]):
    arts.append(article_row(a, d, v))
A = pd.DataFrame(arts)
A.to_csv(OUT / "article_summary_all_versions.csv", index=False)
AR = A[A.version == "ref"].merge(jk, on="article").set_index("article")
AR["pageviews_2025"] = views
AR["headline_estimate"] = AR.estimates_headline > 0
hd = S[S.headline].groupby("article").agg(hl_geo_W2=("geography_W2", "any"), hl_period_W2=("period_W2", "any"),
                                          hl_sub_W2=("subgroup_W2", "any"), hl_dx_W2=("diagnostic_setting_W2", "any"))
AR = AR.join(hd)
_hl = ["hl_geo_W2", "hl_period_W2", "hl_sub_W2", "hl_dx_W2"]
AR[_hl] = AR[_hl].fillna(False).astype(bool)
AR["E_caveat_headline"] = [bool(((S.article == a) & S.headline & S.caveat_same_section).any()) for a in AR.index]
AR = AR.join(meta.set_index("title")[["ref_revid", "ref_timestamp", "cur_revid", "cur_timestamp"]])
ctx_art = S.groupby("article").agg(st_geo_W1=("geography_W1", "sum"), st_period_W1=("period_W1", "sum"))
AR = AR.join(ctx_art)
AR["stat_citation_median_year"] = C.groupby("article").pub_year.median()
AR = AR.loc[NEURO + OTHER]
AR.to_csv(OUT / "article_summary_reference.csv")

# assertions: internal consistency of counts
assert AR.estimates.sum() == len(E) == S.n_estimates.sum()
assert AR.statements.sum() == len(S)
assert ctxres["all"]["headline"]["statements"] + ctxres["all"]["body"]["statements"] == len(S)
assert ctxres["neuro"]["all"]["statements"] + ctxres["other"]["all"]["statements"] == len(S)
assert sum(res["endpoints"]["all"].values()) == len(E)


def describe(s):
    s = pd.Series(s, dtype=float).dropna()
    return {"median": float(s.median()), "q1": float(s.quantile(.25)), "q3": float(s.quantile(.75)),
            "min": float(s.min()), "max": float(s.max()), "sum": float(s.sum()), "n": int(len(s))}


desc = {}
for g, d in (("all", AR), ("neuro", AR[AR.group == "neuro"]), ("other", AR[AR.group == "other"])):
    x = {c: describe(d[c]) for c in ["words_prose", "estimates", "statements", "estimates_per_1000_words",
                                     "estimates_headline", "fkgl_lead", "fre_lead", "fkgl_prognosis",
                                     "pageviews_2025", "jk_survival_statistics", "stat_citation_median_year"]}
    x["n_articles"] = int(len(d))
    for b in CONSTRUCTS + ["V_general_unattributed", "U1_initial", "U2a_initial", "U2b_initial",
                           "prognosis_section", "headline_estimate", "jk_uncertainty_variability", "jk_heterogeneity"]:
        x[b] = int(d[b].sum())
    x["any_V_or_E"] = int((d.V_general | d.V_individual | d.E_context | d.E_caveat | d.E_evidence).sum())
    x["views"] = int(d.pageviews_2025.sum())
    x["views_headline_estimate"] = int(d.loc[d.headline_estimate, "pageviews_2025"].sum())
    x["views_headline_geo_W2"] = int(d.loc[d.hl_geo_W2, "pageviews_2025"].sum())
    x["views_headline_period_W2"] = int(d.loc[d.hl_period_W2, "pageviews_2025"].sum())
    x["views_E_caveat"] = int(d.loc[d.E_caveat, "pageviews_2025"].sum())
    x["views_E_caveat_headline"] = int(d.loc[d.E_caveat_headline, "pageviews_2025"].sum())
    x["views_V_individual"] = int(d.loc[d.V_individual, "pageviews_2025"].sum())
    desc[g] = x
desc["glioblastoma_views"] = int(AR.loc["Glioblastoma", "pageviews_2025"])
res["descriptives"] = desc
res["who_terminology"] = AR.loc[NEURO, ["legacy_terms", "current_terms"]].to_dict(orient="index")

# ================================================================ manual comparison (exploratory)


def lin_ccc(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    sxy = np.mean((x - x.mean()) * (y - y.mean()))
    return 2 * sxy / (x.var() + y.var() + (x.mean() - y.mean()) ** 2)


def boot(fn, x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    vals = []
    for _ in range(B):
        i = rng.integers(0, len(x), len(x))
        if np.std(x[i]) > 0 and np.std(y[i]) > 0:
            vals.append(fn(x[i], y[i]))
    return [float(np.percentile(vals, 2.5)), float(np.percentile(vals, 97.5))]


def compare(xa, yh):
    x, y = np.asarray(xa, float), np.asarray(yh, float)
    d = x - y
    sd = d.std(ddof=1)
    return {"rule_total": int(x.sum()), "manual_total": int(y.sum()),
            "rule_median": float(np.median(x)), "manual_median": float(np.median(y)),
            "spearman": float(stats.spearmanr(x, y).statistic),
            "spearman_ci": boot(lambda a, b: stats.spearmanr(a, b).statistic, x, y),
            "ccc": float(lin_ccc(x, y)), "ccc_ci": boot(lin_ccc, x, y),
            "mean_diff": float(d.mean()), "loa": [float(d.mean() - 1.96 * sd), float(d.mean() + 1.96 * sd)]}


res["manual_comparison"] = {
    "estimates_whole": compare(AR.estimates, AR.jk_survival_statistics),
    "estimates_prognosis_scope": compare(AR.estimates_prognosis_scope, AR.jk_survival_statistics),
    "evaluative_all": compare(AR.neg_terms + AR.pos_terms, AR.jk_valenced_terms_total),
    "evaluative_negative": compare(AR.neg_terms, AR.jk_negative_terms),
    "evaluative_positive": compare(AR.pos_terms, AR.jk_positive_neutral_terms),
    "length_rule_spearman": float(stats.spearmanr(AR.words_prose, AR.estimates).statistic),
    "length_manual_spearman": float(stats.spearmanr(AR.words_prose, AR.jk_survival_statistics).statistic),
    "manual_uncertainty_positive": int(AR.jk_uncertainty_variability.sum()),
    "manual_heterogeneity_positive": int(AR.jk_heterogeneity.sum()),
}

# ================================================================ stability
st_rows = []
for a in NEURO + OTHER:
    r0 = A[(A.article == a) & (A.version == "ref")].iloc[0]
    r1 = A[(A.article == a) & (A.version == "cur")].iloc[0]
    rw = A[(A.article == a) & (A.version == "winend")]
    m = meta.set_index("title").loc[a]
    st_rows.append({"article": a, "cur_revid": int(m.cur_revid), "cur_date": m.cur_timestamp[:10],
                    "revised": int(m.cur_revid) != int(m.ref_revid),
                    "edits_to_window_end": int(m.get("n_edits_ref_to_window_end", 0) or 0),
                    "estimates_ref": int(r0.estimates), "estimates_cur": int(r1.estimates),
                    "estimates_winend": int(rw.estimates.iloc[0]) if len(rw) else int(r0.estimates),
                    **{f"{c}_ref": bool(r0[c]) for c in ["V_individual", "E_context", "E_caveat", "V_general"]},
                    **{f"{c}_cur": bool(r1[c]) for c in ["V_individual", "E_context", "E_caveat", "V_general"]}})
ST = pd.DataFrame(st_rows)
ST.to_csv(OUT / "revision_stability.csv", index=False)
res["stability"] = {
    "revised_by_nov": int(ST.revised.sum()),
    "estimate_count_changed": int((ST.estimates_ref != ST.estimates_cur).sum()),
    "estimates_ref_total": int(ST.estimates_ref.sum()), "estimates_cur_total": int(ST.estimates_cur.sum()),
    "max_change": int((ST.estimates_cur - ST.estimates_ref).abs().max()),
    "construct_changes": {c: int((ST[f"{c}_ref"] != ST[f"{c}_cur"]).sum())
                          for c in ["V_individual", "E_context", "E_caveat", "V_general"]},
    "edited_in_window": int((ST.edits_to_window_end > 0).sum()),
    "winend_estimate_changes": int((ST.estimates_winend != ST.estimates_ref).sum()),
}
for c in ["V_individual", "E_context", "E_caveat", "V_general"]:
    res["stability"][f"{c}_changed_articles"] = list(ST.loc[ST[f"{c}_ref"] != ST[f"{c}_cur"], "article"])
res["stability"]["estimate_change_articles"] = {
    r.article: [int(r.estimates_ref), int(r.estimates_cur)] for r in ST.itertuples() if r.estimates_ref != r.estimates_cur}

(OUT / "results.json").write_text(json.dumps(res, indent=1, default=lambda o: o.item() if hasattr(o, "item") else str(o)))
print(json.dumps({k: res[k] for k in ["endpoints", "neuro_headline_trace", "stability"]}, indent=1, default=str)[:4000])
