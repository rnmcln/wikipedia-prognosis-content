"""Targeted investigator audit of the final statement-level outputs.

Writes verification/investigator_audit.xlsx with five sheets:
  A_headline     all neuro-oncology lead and infobox statements with estimates
  B_constructs   all units classified Vi (broader), Ec or Ex
  C_rule_changes all values whose inclusion differs between initial and final rules
  D_negatives    keyword-enriched units not classified Vi or Ex
  E_sample       random sample of 20 other estimates (seed 20260130)
A pre-screen note (verification/audit_prescreen.csv, written during rule development) is shown
for each row where available; the investigator decision columns are blank.
"""
import json, re, pathlib
import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = pathlib.Path(__file__).resolve().parents[1]
VER = ROOT / "verification"
rng = np.random.default_rng(20260130)
U = pd.read_csv(ROOT / "data/derived/units.csv")
ref = U[U.version == "ref"].copy()
S = pd.read_csv(ROOT / "output/statements.csv")
E = pd.read_csv(ROOT / "output/estimates_reference.csv")
D = pd.read_csv(ROOT / "data/derived/estimates_initial_vs_final.csv")
meta = pd.DataFrame(json.loads((ROOT / "data/derived/revisions.json").read_text())["articles"]).set_index("title")
pre = pd.read_csv(VER / "audit_prescreen.csv") if (VER / "audit_prescreen.csv").exists() else pd.DataFrame(
    columns=["sheet", "article", "unit_id", "item", "prescreen"])

import sys
sys.path.insert(0, str(ROOT / "code"))
import prognosis_rules as R  # noqa: E402
from rules import initial_rules as R0  # noqa: E402


def link(a):
    return f"https://en.wikipedia.org/w/index.php?oldid={int(meta.loc[a, 'ref_revid'])}"


def para(a, uid):
    r = ref[(ref.article == a) & (ref.unit_id == uid)].iloc[0]
    blk = ref[(ref.article == a) & (ref.block_id == r.block_id)].sort_values("sent_idx")
    return r, " ".join(blk.text)


def note(sheet, a, uid, item=""):
    m = pre[(pre.sheet == sheet) & (pre.article == a) & (pre.unit_id == uid) & (pre.item.fillna("") == item)]
    return m.prescreen.iloc[0] if len(m) else ""


sheets = {}
# A
rows = []
for s in S[(S.group == "neuro") & S.headline].itertuples():
    r, p = para(s.article, s.unit_id)
    ee = E[(E.article == s.article) & (E.unit_id == s.unit_id)]
    rows.append({"article": s.article, "unit_id": s.unit_id, "location": "infobox" if r.unit_type == "infobox" else "lead",
                 "statement": r.text, "paragraph": p, "estimates_and_endpoints": " || ".join(f"{x.value} [{x.endpoint}]" for x in ee.itertuples()),
                 "geographical_source_W3": s.geography_W3, "clinical_subgroup_W1": s.subgroup_W1,
                 "molecular_or_setting_W3": s.diagnostic_setting_W3, "period_W3": s.period_W3,
                 "link": link(s.article), "prescreen": note("A", s.article, s.unit_id)})
sheets["A_headline"] = pd.DataFrame(rows)
# B
rows = []
for r in ref[ref[["V_individual", "E_context", "E_caveat"]].any(axis=1)].itertuples():
    _, p = para(r.article, r.unit_id)
    cons = [c for c, f in (("Vi (broader)", r.V_individual), ("Vi (strict)", r.V_individual_strict),
                            ("Ec", r.E_context), ("Ex", r.E_caveat)) if f]
    rows.append({"article": r.article, "unit_id": r.unit_id, "section": r.section, "classified_as": ", ".join(cons),
                 "statement": r.text, "paragraph": p, "link": link(r.article), "prescreen": note("B", r.article, r.unit_id)})
sheets["B_constructs"] = pd.DataFrame(rows)
# C
rows = []
for d in D[D.version == "ref"].itertuples():
    ini = [v for _, v in R0.survival_statistics(d.text)]
    fin = [x["value"] for x in R.estimates(d.text)]
    removed = [v for v in ini if v not in fin]
    added = [v for v in fin if v not in ini]
    for v in removed:
        rows.append({"article": d.article, "unit_id": d.unit_id, "change": "excluded", "value": v, "statement": d.text,
                     "link": link(d.article), "prescreen": note("C", d.article, d.unit_id, v)})
    for v in added:
        rows.append({"article": d.article, "unit_id": d.unit_id, "change": "added", "value": v, "statement": d.text,
                     "link": link(d.article), "prescreen": note("C", d.article, d.unit_id, v)})
sheets["C_rule_changes"] = pd.DataFrame(rows)
# D
ENRICH = [r"\b(?:individual|person|patient|each)\b.*\b(?:var(?:y|ies|iable)|unpredictab\w*|uncertain\w*)",
          r"\b(?:estimate|statistic|median|average)s?\b.*\b(?:cannot|may not|limitation\w*|misleading)",
          r"\b(?:historical|outdated|representative|applicab\w*)\b",
          r"\b(?:despite|although|even among)\b"]
cand = ref[R.SURVIVAL_ANCHOR.pattern and ref.text.str.contains(R.SURVIVAL_ANCHOR) & ~ref.V_individual & ~ref.E_caveat]
cand = cand[cand.text.apply(lambda t: any(re.search(p, t, re.I) for p in ENRICH))]
rows = []
for r in cand.itertuples():
    rows.append({"article": r.article, "unit_id": r.unit_id, "section": r.section, "statement": r.text,
                 "other_constructs": ", ".join(c for c in ("H", "V_general", "E_context", "E_evidence") if getattr(r, c)),
                 "link": link(r.article), "prescreen": note("D", r.article, r.unit_id)})
sheets["D_negatives"] = pd.DataFrame(rows)
# E
excl = set(zip(S[(S.group == "neuro") & S.headline].article, S[(S.group == "neuro") & S.headline].unit_id))
pool = E[[k not in excl for k in zip(E.article, E.unit_id)]].reset_index(drop=True)
pick = pool.iloc[np.sort(rng.choice(len(pool), 20, replace=False))]
rows = []
for x in pick.itertuples():
    r, _ = para(x.article, x.unit_id)
    rows.append({"article": x.article, "unit_id": x.unit_id, "value": x.value, "endpoint": x.endpoint,
                 "statement": r.text, "link": link(x.article), "prescreen": note("E", x.article, x.unit_id, x.value)})
sheets["E_sample"] = pd.DataFrame(rows)

DEC = '"confirmed,incorrect,ambiguous"'
wb = Workbook()
ws0 = wb.active
ws0.title = "README"
for i, line in enumerate([
    "Targeted investigator audit of the final statement-level outputs (see verification/README.md, section 'Investigator audit').",
    "For each row, compare the output with the archived text (link) and the operational definitions in CODEBOOK.md.",
    "decision: confirmed (output correct), incorrect (describe the correction in 'correction'), ambiguous (definition does not decide).",
    "The 'prescreen' column records notes made during rule development; it is not a decision. Record your own decision.",
    "Record reviewer initials and date below when finished.",
], 1):
    ws0.cell(row=i, column=1, value=line).alignment = Alignment(wrap_text=True)
ws0.column_dimensions["A"].width = 120
fill = PatternFill("solid", fgColor="EEF2F7")
counts = {}
for name, df in sheets.items():
    df = df.copy()
    df["decision"] = ""
    df["correction"] = ""
    ws = wb.create_sheet(name)
    ws.append(list(df.columns))
    for c in ws[1]:
        c.font = Font(bold=True)
    for row in df.itertuples(index=False):
        ws.append([("yes" if v is True else "no" if v is False else v) for v in row])
    for j, col in enumerate(df.columns, 1):
        letter = ws.cell(row=1, column=j).column_letter
        ws.column_dimensions[letter].width = {"statement": 60, "paragraph": 60, "prescreen": 40, "correction": 30}.get(col, 14)
        for i in range(2, len(df) + 2):
            ws.cell(row=i, column=j).alignment = Alignment(wrap_text=True, vertical="top")
            if col in ("decision", "correction"):
                ws.cell(row=i, column=j).fill = fill
    letter = ws.cell(row=1, column=list(df.columns).index("decision") + 1).column_letter
    dv = DataValidation(type="list", formula1=DEC, allow_blank=True)
    ws.add_data_validation(dv)
    dv.add(f"{letter}2:{letter}{len(df) + 1}")
    ws.freeze_panes = "B2"
    counts[name] = len(df)
    df.to_csv(VER / f"audit_{name}.csv", index=False)
wb.save(VER / "investigator_audit.xlsx")
(VER / "audit_summary.json").write_text(json.dumps(counts, indent=1))
print(counts)
