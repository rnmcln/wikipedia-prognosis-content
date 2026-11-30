"""Summarise the completed investigator verification.

Reads verification/statement_verification.xlsx and verification/source_traceability.xlsx
(after completion) and writes output/verification_results.json and
output/verification_summary.md. Rule-based results are left unchanged; verified
results are reported alongside them.
Usage: python3 code/10_ingest_verification.py [verification_dir]
"""
import json, sys, pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
VER = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "verification"
OUT = ROOT / "output"
CON = {"rev_Vg": "V_general", "rev_Vi": "V_individual", "rev_Ec": "E_context", "rev_Ex": "E_caveat", "rev_Ee": "E_evidence"}


def load(name, sheet):
    p = VER / name
    if not p.exists():
        sys.exit(f"{p} not found")
    return pd.read_excel(p, sheet_name=sheet, dtype=str).fillna("")


def share(series, ok="correct"):
    s = series[series.isin(["correct", "incorrect", "ambiguous"])]
    return {"reviewed": int(len(s)), "correct": int((s == ok).sum()), "incorrect": int((s == "incorrect").sum()),
            "ambiguous": int((s == "ambiguous").sum())}


def items(cell):
    return [x.strip() for x in str(cell).replace("||", ";").split(";") if x.strip()]


def main():
    V = load("statement_verification.xlsx", "statements")
    T = load("source_traceability.xlsx", "headline_estimates")
    done = V[["chk_estimates", "chk_geography", "chk_period"] + list(CON)].astype(bool).any(axis=1)
    out = {"rows": int(len(V)), "rows_with_any_entry": int(done.sum())}
    if done.sum() == 0:
        print("No reviewer entries found; nothing to summarise.")
        return
    st = V[V.frames.str.contains("F1|F2|F3")]
    out["estimates"] = share(st.chk_estimates)
    out["false_items"] = int(st.false_estimates.apply(lambda c: len(items(c))).sum())
    out["extracted_items_reviewed"] = int(st[st.chk_estimates != ""].rule_estimates.apply(lambda c: len(items(c))).sum())
    neg = V[V.frames.str.contains("F6")]
    out["missed_items_in_statements"] = int(st.missed_estimates.apply(lambda c: len(items(c))).sum())
    out["missed_items_in_random_negatives"] = int(neg.missed_estimates.apply(lambda c: len(items(c))).sum())
    out["random_negatives_reviewed"] = int((neg[["chk_estimates", "missed_estimates", "comment"] + list(CON)] != "").any(axis=1).sum())
    out["endpoints"] = share(st.chk_endpoints)
    out["geography_sentence"] = share(st.chk_geography)
    out["period_sentence"] = share(st.chk_period)
    # constructs
    cons = {}
    cv = V[V.frames.str.contains("F4|F5|F6")].copy()
    for col, name in CON.items():
        rule = cv.rule_constructs.str.contains(name)
        rev = cv[col]
        judged = rev.isin(["yes", "no"])
        cons[name] = {
            "rule_positive_reviewed": int((rule & judged).sum()),
            "rule_positive_confirmed": int((rule & (rev == "yes")).sum()),
            "rule_negative_reviewed": int((~rule & judged).sum()),
            "rule_negative_reviewer_positive": int((~rule & (rev == "yes")).sum()),
            "ambiguous": int((rev == "ambiguous").sum()),
            "articles_rule": sorted(set(cv.loc[rule, "article"])),
            "articles_verified": sorted(set(cv.loc[rev == "yes", "article"])),
        }
    out["constructs"] = cons
    # traceability
    tr = {}
    for c in ["src_accessed", "src_figure_found", "src_diagnostic_framework", "src_treatment_setting",
              "src_applicability", "src_reason"]:
        tr[c] = T[c][T[c] != ""].value_counts().to_dict()
    out["traceability"] = tr
    (OUT / "verification_results.json").write_text(json.dumps(out, indent=1))
    lines = ["# Verification summary", "", f"Rows with entries: {out['rows_with_any_entry']} of {out['rows']}", ""]
    for k in ("estimates", "endpoints", "geography_sentence", "period_sentence"):
        x = out[k]
        lines.append(f"- {k}: {x['correct']}/{x['reviewed']} correct, {x['incorrect']} incorrect, {x['ambiguous']} ambiguous")
    lines.append(f"- false estimate items: {out['false_items']} of {out['extracted_items_reviewed']} reviewed")
    lines.append(f"- missed items: {out['missed_items_in_statements']} in reviewed statements, "
                 f"{out['missed_items_in_random_negatives']} in {out['random_negatives_reviewed']} random negatives")
    for name, x in cons.items():
        lines.append(f"- {name}: {x['rule_positive_confirmed']}/{x['rule_positive_reviewed']} rule positives confirmed; "
                     f"{x['rule_negative_reviewer_positive']}/{x['rule_negative_reviewed']} rule negatives judged positive; "
                     f"articles (rule) {len(x['articles_rule'])}, articles (verified) {len(x['articles_verified'])}")
    for c, v in tr.items():
        lines.append(f"- {c}: {v}")
    (OUT / "verification_summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
