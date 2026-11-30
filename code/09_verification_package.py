"""Investigator verification package (sampling frames fixed by seed).

Writes verification/statement_verification.xlsx and
verification/source_traceability.xlsx with the rule outputs to be checked and
blank reviewer columns restricted to the codebook values.
"""
import json, re, pathlib, urllib.parse
import numpy as np
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = pathlib.Path(__file__).resolve().parents[1]
VER = ROOT / "verification"
VER.mkdir(exist_ok=True)
SEED = 20260130
rng = np.random.default_rng(SEED)
U = pd.read_csv(ROOT / "data/derived/units.csv")
U = U[U.version == "ref"].copy()
S = pd.read_csv(ROOT / "output/statements.csv")
E = pd.read_csv(ROOT / "output/estimates_reference.csv")
TR = pd.read_csv(ROOT / "output/neuro_headline_traceability.csv")
meta = pd.DataFrame(json.loads((ROOT / "data/derived/revisions.json").read_text())["articles"]).set_index("title")
ANCHOR = re.compile(r"surviv|prognos|mortality|\bcure|recurr|relaps|life expectancy|outlook|\bdie[sd]?\b", re.I)
SCREEN = re.compile(r"statistic|estimat|average|\bmedian\b|individual|\bperson\b|\beach\b|var(?:y|ies|iable|iation)|range|"
                    r"misleading|uncertain|unpredictab|unclear|unknown|historical|outdated|representative|applicab|"
                    r"limitation|cannot|may not|predict|survivors?|some (?:patients|people)|depend|despite|although|"
                    r"even among", re.I)
CON = ["V_general", "V_individual", "E_context", "E_caveat", "E_evidence"]

# ---------------------------------------------------------------- sampling frames
S_keys = set(zip(S.article, S.unit_id))
U["has_est"] = [k in S_keys for k in zip(U.article, U.unit_id)]
U["construct_pos"] = U[CON].any(axis=1)
frames = {}
neuro_st = S[S.group == "neuro"]
frames["F1 neuro statement"] = set(zip(neuro_st.article, neuro_st.unit_id))
hl = S[S.headline]
frames["F2 lead or infobox statement"] = set(zip(hl.article, hl.unit_id))
body_other = S[(S.group == "other") & ~S.headline]
pick = body_other.iloc[np.sort(rng.choice(len(body_other), 30, replace=False))]
frames["F3 comparator sample"] = set(zip(pick.article, pick.unit_id))
pos = U[U.construct_pos]
frames["F4 construct positive"] = set(zip(pos.article, pos.unit_id))
cand = U[U.text.str.contains(SCREEN) & U.text.str.contains(ANCHOR) & ~U.construct_pos]
frames["F5 screen candidate"] = set(zip(cand.article, cand.unit_id))
neg = U[U.text.str.contains(ANCHOR) & ~U.has_est & ~U.construct_pos & ~U.text.str.contains(SCREEN)]
negp = neg.iloc[np.sort(rng.choice(len(neg), 30, replace=False))]
frames["F6 random negative"] = set(zip(negp.article, negp.unit_id))
allkeys = sorted(set().union(*frames.values()), key=lambda k: (meta.loc[k[0], "group"] != "neuro", k[0], k[1]))

by_block = {k: g.sort_values("sent_idx") for k, g in U.groupby(["article", "block_id"])}


def anchor(section):
    return urllib.parse.quote(section.replace(" ", "_"), safe="_")


rows = []
for i, (a, uid) in enumerate(allkeys, 1):
    r = U[(U.article == a) & (U.unit_id == uid)].iloc[0]
    blk = by_block[(a, r.block_id)]
    prev = blk[blk.sent_idx == r.sent_idx - 1].text
    nxt = blk[blk.sent_idx == r.sent_idx + 1].text
    para = " ".join(blk.text) if r.unit_type in ("prose", "list_item") else ""
    st = S[(S.article == a) & (S.unit_id == uid)]
    ee = E[(E.article == a) & (E.unit_id == uid)]
    loc = "infobox" if r.unit_type == "infobox" else ("lead" if r.lead else "body")
    link = f"https://en.wikipedia.org/w/index.php?oldid={int(meta.loc[a, 'ref_revid'])}" + (
        "" if r.lead else "#" + anchor(r.section))
    rows.append({
        "item_id": f"V{i:03d}", "priority": (
            "1 essential" if ((a, uid) in frames["F4 construct positive"] or
                              ((a, uid) in frames["F2 lead or infobox statement"] and meta.loc[a, "group"] == "neuro"))
            else "2 high" if ((a, uid) in frames["F5 screen candidate"] or (a, uid) in frames["F1 neuro statement"])
            else "3 standard"),
        "frames": "; ".join(k for k, v in frames.items() if (a, uid) in v),
        "article": a, "group": meta.loc[a, "group"], "section": r.section, "unit_type": r.unit_type,
        "location": loc, "permanent_link": link,
        "previous_sentence": prev.iloc[0] if len(prev) else "", "statement": r.text,
        "next_sentence": nxt.iloc[0] if len(nxt) else "", "paragraph": para if para != r.text else "",
        "rule_estimates": " || ".join(f"{x.value} [{x.endpoint}]" for x in ee.itertuples()),
        "rule_geography_sentence": ("yes" if st.geography_W1.iloc[0] else "no") if len(st) else "",
        "rule_period_sentence": ("yes" if st.period_W1.iloc[0] else "no") if len(st) else "",
        "rule_constructs": ", ".join(c for c in CON if r[c]),
        "chk_estimates": "", "false_estimates": "", "missed_estimates": "",
        "chk_endpoints": "", "chk_geography": "", "chk_period": "",
        "rev_Vg": "", "rev_Vi": "", "rev_Ec": "", "rev_Ex": "", "rev_Ee": "", "comment": "",
    })
V = pd.DataFrame(rows).sort_values("priority", kind="stable").reset_index(drop=True)
V["item_id"] = [f"V{i:03d}" for i in range(1, len(V) + 1)]
V.to_csv(VER / "statement_verification_frame.csv", index=False)

DROPS = {
    "chk_estimates": '"correct,incorrect,ambiguous"',
    "chk_endpoints": '"correct,incorrect,ambiguous,not applicable"',
    "chk_geography": '"correct,incorrect,ambiguous,not applicable"',
    "chk_period": '"correct,incorrect,ambiguous,not applicable"',
    **{c: '"yes,no,ambiguous"' for c in ["rev_Vg", "rev_Vi", "rev_Ec", "rev_Ex", "rev_Ee"]},
}
REVIEW_FILL = PatternFill("solid", fgColor="EEF2F7")


def write_book(df, path, drops, sheetname, widths, readme_lines):
    wb = Workbook()
    ws0 = wb.active
    ws0.title = "README"
    for i, line in enumerate(readme_lines, 1):
        ws0.cell(row=i, column=1, value=line).alignment = Alignment(wrap_text=True, vertical="top")
    ws0.column_dimensions["A"].width = 120
    ws = wb.create_sheet(sheetname)
    ws.append(list(df.columns))
    for c in ws[1]:
        c.font = Font(bold=True)
    for row in df.itertuples(index=False):
        ws.append(list(row))
    for j, col in enumerate(df.columns, 1):
        letter = ws.cell(row=1, column=j).column_letter
        ws.column_dimensions[letter].width = widths.get(col, 14)
        for i in range(2, len(df) + 2):
            ws.cell(row=i, column=j).alignment = Alignment(wrap_text=True, vertical="top")
            if col in drops or col in ("false_estimates", "missed_estimates", "comment") or col.startswith("src_"):
                ws.cell(row=i, column=j).fill = REVIEW_FILL
        if col in drops:
            dv = DataValidation(type="list", formula1=drops[col], allow_blank=True)
            ws.add_data_validation(dv)
            dv.add(f"{letter}2:{letter}{len(df) + 1}")
    ws.freeze_panes = "B2"
    wb.save(path)


readme = [
    "Statement verification: see verification/README.md and verification/CODEBOOK.md before starting.",
    "Complete only the shaded columns. Use the drop-down values. Leave a cell empty if the question does not apply to the row's frame (see CODEBOOK, section 2).",
    "Open the permanent link to read the statement in the archived revision when the context shown here is insufficient.",
    "Do not edit unshaded columns or reorder rows. Save the file under the same name.",
]
write_book(V, VER / "statement_verification.xlsx", DROPS, "statements",
           {"statement": 60, "paragraph": 50, "previous_sentence": 35, "next_sentence": 35, "rule_estimates": 30,
            "permanent_link": 22, "frames": 22, "comment": 30, "false_estimates": 20, "missed_estimates": 20}, readme)

# ---------------------------------------------------------------- source traceability
T = TR.copy()
T.insert(0, "item_id", [f"T{i:02d}" for i in range(1, len(T) + 1)])
T["permanent_link"] = [f"https://en.wikipedia.org/w/index.php?oldid={int(meta.loc[a, 'ref_revid'])}" for a in T.article]
T = T.drop(columns=["geography_W1", "period_W1", "geography_W3", "period_W3"])
for c in ["src_accessed", "src_figure_found", "src_population", "src_diagnostic_framework", "src_period",
          "src_treatment_setting", "src_endpoint", "src_applicability", "src_reason", "src_comment"]:
    T[c] = ""
T.to_csv(VER / "source_traceability_frame.csv", index=False)
TDROPS = {
    "src_accessed": '"full text,abstract only,not accessible"',
    "src_figure_found": '"exact,rounded or derived,not found,not checkable"',
    "src_diagnostic_framework": '"histological (pre-2016),WHO 2016 integrated,WHO 2021,mixed or unclear,not applicable"',
    "src_treatment_setting": '"newly diagnosed,recurrent,mixed,untreated,unclear"',
    "src_applicability": '"clear,potentially limited,indeterminate"',
    "src_reason": '"none,diagnostic classification,treatment era,patient selection,endpoint or time origin,population or registry,several,other"',
}
write_book(T, VER / "source_traceability.xlsx", TDROPS, "headline_estimates",
           {"statement": 55, "source_titles": 45, "src_population": 30, "src_period": 18, "src_endpoint": 22,
            "src_comment": 35, "permanent_link": 22}, [
               "Source traceability of the numerical estimates in the lead section or infobox of the neuro-oncology articles.",
               "See verification/README.md and CODEBOOK.md, section 3. Complete only the shaded src_ columns.",
           ])
summary = {k: len(v) for k, v in frames.items()}
summary["rows_total"] = len(V)
summary["traceability_rows"] = len(T)
(VER / "frames_summary.json").write_text(json.dumps(summary, indent=1))
print(summary)
