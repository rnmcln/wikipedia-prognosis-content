"""Segment archived revisions into text units and extract numerical prognostic
estimates.

Units: sentences of paragraphs and list items, figure captions, rows of content
tables (each cell prefixed by its column header, the row prefixed by the table
caption) and infobox rows labelled as prognosis or survival. Excluded: reference
lists, navigation boxes, table of contents, hatnotes, maintenance templates and
the sections See also, References, Notes, Further reading, External links,
Sources, Bibliography and Society and culture (including notable cases).

Each unit records its block (paragraph, list item, table, infobox row or caption),
its position in the block and the citation identifiers attached to it, so that
context can be assessed at sentence, adjacent-sentence and block level.

Outputs (data/derived):
  units.csv      one row per unit with rule outputs of both rule sets
  estimates.csv  one row per numerical estimate with endpoint category
"""
import json, re, sys, pathlib
import pandas as pd
from bs4 import BeautifulSoup, Tag

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
import prognosis_rules as R  # noqa: E402
from rules import initial_rules as R0  # noqa: E402

EXCLUDED_SECTIONS = re.compile(
    r"^(see also|references|notes|further reading|external links|sources|"
    r"bibliography|citations|footnotes|notes and references|society and culture|"
    r"notable (?:cases|people|patients)|in popular culture|popular culture|culture)$", re.I)
ABBREV_PROTECT = re.compile(r"\b(e\.g|i\.e|et al|vs|approx|ca|cf|Fig|No|Dr|St)\.\s", re.I)
CITED_SPLIT = re.compile(r"(?<=[.!?])((?:⟦[^⟧]+⟧)*)\s+(?=[A-Z(\"“])")
PROG_SECTION = re.compile(r"prognos|outlook|survival|outcome", re.I)


def split_cited(text):
    """Split into sentences, keeping citation tokens with the preceding sentence."""
    protected = ABBREV_PROTECT.sub(lambda m: m.group(0).replace(". ", "<DOT> "), text)
    pieces = CITED_SPLIT.split(protected)
    out, buf = [], ""
    for i, piece in enumerate(pieces):
        buf += piece
        if i % 2 == 1:
            out.append(buf)
            buf = ""
    if buf:
        out.append(buf)
    return [o.replace("<DOT> ", ". ").strip() for o in out if o.strip()]


def unit_records(html):
    soup = BeautifulSoup(html, "lxml")
    root = soup.select_one(".mw-parser-output")
    for bad in root.select(".navbox, .navbox-styles, .reflist, ol.references, .mw-references-wrap, "
                           ".hatnote, .shortdescription, .noprint, .mw-editsection, style, #toc, .toc, "
                           ".sistersitebox, .side-box, .ambox, .metadata, .mw-empty-elt"):
        bad.decompose()

    records = []
    state = {"section": "Lead", "subsection": "", "lead": True, "block": 0, "prev_prose_block": None}

    def cite_ids(node):
        return [a["href"][1:] for a in node.select("sup.reference a[href^='#cite_note']")]

    def clean(node):
        node = BeautifulSoup(str(node), "lxml")
        for sup in node.select("sup"):
            sup.decompose()
        return re.sub(r"\s+", " ", node.get_text(" ", strip=True)).replace(" ,", ",").replace(" .", ".")

    def new_block():
        state["block"] += 1
        return state["block"]

    def add(text, utype, ids, block, idx, prev_block=None):
        text = text.strip()
        if len(text) < 3:
            return
        records.append({"section": state["section"], "subsection": state["subsection"], "lead": state["lead"],
                        "unit_type": utype, "block_id": block, "sent_idx": idx, "prev_block_id": prev_block,
                        "text": text, "cite_ids": json.dumps(ids)})

    for el in root.children:
        if not isinstance(el, Tag):
            continue
        if el.name == "div" and "mw-heading" in (el.get("class") or []):
            h = el.find(re.compile("^h[2-6]$"))
            title = h.get_text(" ", strip=True)
            if h.name == "h2":
                state["section"], state["subsection"] = title, ""
            else:
                state["subsection"] = title
            state["lead"] = False
            state["prev_prose_block"] = None
            continue
        if EXCLUDED_SECTIONS.match(state["section"]):
            continue
        if el.name == "table":
            cls = el.get("class") or []
            if "infobox" in cls:
                for tr in el.select("tr"):
                    th, td = tr.find("th"), tr.find("td")
                    if th and td and re.search(r"prognos|surviv", th.get_text(), re.I):
                        b = new_block()
                        add(f"{th.get_text(' ', strip=True)}: {clean(td)}", "infobox", cite_ids(td), b, 0)
                continue
            if "wikitable" in cls or "sortable" in cls:
                b = new_block()
                headers = []
                cap = el.find("caption")
                i = 0
                for tr in el.select("tr"):
                    cells = tr.find_all(["th", "td"], recursive=False)
                    if cells and all(c.name == "th" for c in cells) and not headers:
                        headers = [c.get_text(" ", strip=True) for c in cells]
                        continue
                    vals = [clean(c) for c in cells]
                    if headers and len(headers) == len(vals):
                        txt = "; ".join(f"{h}: {v}" for h, v in zip(headers, vals))
                    else:
                        txt = "; ".join(vals)
                    if cap:
                        txt = f"{cap.get_text(' ', strip=True)} | {txt}"
                    add(txt, "table_row", cite_ids(tr), b, i, state["prev_prose_block"])
                    i += 1
            continue
        if el.name == "figure":
            cap = el.find("figcaption")
            if cap:
                add(clean(cap), "caption", cite_ids(cap), new_block(), 0)
            continue
        blocks = []
        if el.name == "p":
            blocks = [("prose", el)]
        elif el.name in ("ul", "ol", "dl"):
            blocks = [("list_item", li) for li in el.find_all(["li", "dd"])]
        elif el.name == "div":
            for p in el.find_all(["p", "li"]):
                blocks.append(("prose" if p.name == "p" else "list_item", p))
            for c in el.find_all("figcaption"):
                blocks.append(("caption", c))
        for utype, node in blocks:
            b = new_block()
            node = BeautifulSoup(str(node), "lxml")
            for sup in node.select("sup"):
                a = sup.find("a", href=True)
                if "reference" in (sup.get("class") or []) and a and a["href"].startswith("#cite_note"):
                    sup.replace_with(f"⟦{a['href'][1:]}⟧")
                else:
                    sup.decompose()
            full = re.sub(r"\s+", " ", node.get_text(" ", strip=True))
            full = full.replace(" ,", ",").replace(" .", ".").replace(" ⟦", "⟦")
            prev = state["prev_prose_block"] if utype == "list_item" else None
            for i, sent in enumerate(split_cited(full)):
                ids = re.findall(r"⟦([^⟧]+)⟧", sent)
                add(re.sub(r"⟦[^⟧]+⟧", "", sent), utype, ids, b, i, prev)
            if utype == "prose":
                state["prev_prose_block"] = b
    return records


def classify(df):
    rows, est_rows = [], []
    for r in df.itertuples():
        est = R.estimates(r.text)
        neg, pos = R.valenced_terms(r.text)
        c = R.constructs(r.text)
        u1, u2a, u2b = R0.uncertainty(r.text)  # initial rule set (frozen)
        rows.append({
            "n_estimates": len(est),
            "n_estimates_initial": len(R0.survival_statistics(r.text)),
            "estimates": " || ".join(f"{d['kind']}:{d['value']}" for d in est),
            "n_neg": len(neg), "neg_terms": " || ".join(neg),
            "n_pos": len(pos), "pos_terms": " || ".join(pos),
            **c, "U1_initial": u1, "U2a_initial": u2a, "U2b_initial": u2b,
            **{f"cue_{k}": v for k, v in R.context_cues(r.text).items()},
            "n_words": len(re.findall(r"[A-Za-z]+(?:[-'][A-Za-z]+)*", r.text)),
        })
        for j, d in enumerate(est):
            est_rows.append({"row": r.Index, "estimate_idx": j, "kind": d["kind"], "value": d["value"],
                             "endpoint": R.endpoint(r.text, d["start"], d["end"])})
    units = pd.concat([df.reset_index(drop=True), pd.DataFrame(rows)], axis=1)
    return units, pd.DataFrame(est_rows)


def main():
    meta = json.loads((ROOT / "data/derived/revisions.json").read_text())
    ufr, efr = [], []
    for a in meta["articles"]:
        versions = [("ref", a["ref_revid"]), ("cur", a["cur_revid"])]
        if a.get("winend_revid") and a["winend_revid"] != a["ref_revid"]:
            versions.append(("winend", a["winend_revid"]))
        for label, revid in versions:
            html = (ROOT / "data/raw" / f"{label}_{revid}.html").read_text(encoding="utf-8")
            recs = pd.DataFrame(unit_records(html))
            recs.insert(0, "version", label)
            recs.insert(0, "revid", revid)
            recs.insert(0, "group", a["group"])
            recs.insert(0, "article", a["title"])
            recs.insert(4, "unit_id", range(1, len(recs) + 1))
            u, e = classify(recs)
            if len(e):
                e = e.merge(u[["article", "group", "version", "revid", "unit_id"]].reset_index(),
                            left_on="row", right_on="index").drop(columns=["row", "index"])
            ufr.append(u)
            efr.append(e)
    units = pd.concat(ufr, ignore_index=True)
    est = pd.concat(efr, ignore_index=True)[["article", "group", "version", "revid", "unit_id",
                                             "estimate_idx", "kind", "value", "endpoint"]]
    # the final rule set extracts exactly the estimates of the initial rule set
    diff = units[units.n_estimates != units.n_estimates_initial]
    assert (diff.n_estimates < diff.n_estimates_initial).all(), "final rules may only remove estimates"
    pd.DataFrame(diff[["article", "version", "unit_id", "n_estimates_initial", "n_estimates", "text"]]).to_csv(
        ROOT / "data/derived/estimates_initial_vs_final.csv", index=False)
    print("units where final and initial estimate extraction differ:", len(diff))
    units["prognosis_section"] = units.section.str.contains(PROG_SECTION)
    units.to_csv(ROOT / "data/derived/units.csv", index=False)
    est.to_csv(ROOT / "data/derived/estimates.csv", index=False)
    ref = units[units.version == "ref"]
    print("reference units", len(ref), "estimates", int(ref.n_estimates.sum()),
          "statements", int((ref.n_estimates > 0).sum()))


if __name__ == "__main__":
    main()
