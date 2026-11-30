"""Sentence-level supplementary data: every unit with at least one rule output,
for the reference revisions, with the extracted items."""
import pathlib, pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]
u = pd.read_csv(ROOT / "data/derived/units.csv")
u = u[u.version == "ref"]
flag = (u.n_surv_stats > 0) | (u.n_neg > 0) | (u.n_pos > 0) | u.heterogeneity | \
    u.u1_individual_variability | u.u2a_figure_caveat | u.u2b_evidence_uncertainty
cols = ["article", "group", "revid", "unit_id", "section", "subsection", "lead", "unit_type", "text",
        "n_surv_stats", "surv_stats", "n_neg", "neg_terms", "n_pos", "pos_terms", "heterogeneity",
        "u1_individual_variability", "u2a_figure_caveat", "u2b_evidence_uncertainty", "u1_v1", "u2a_v1", "cite_years"]
out = u.loc[flag, cols].sort_values(["group", "article", "unit_id"])
out.to_csv(ROOT / "output/supplementary_data_S1_classified_units.csv", index=False)
print(len(out), "units")
