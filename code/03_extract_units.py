"""Segment each archived revision into text units and apply the prespecified rules.

Units: prose sentences (paragraphs and list items), figure captions, rows of
content tables (each cell prefixed by its column header), and infobox rows
labelled as prognosis or survival. Reference lists, navigation boxes,
hatnotes and the sections 'See also', 'References', 'Notes', 'Further reading',
'External links', 'Sources' and 'Bibliography' are excluded.

Output: one CSV row per unit with section, unit type, lead-section flag,
citation years and all rule outputs.
"""
import json, re, sys, pathlib
import pandas as pd
from bs4 import BeautifulSoup, NavigableString, Tag

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
import prognosis_rules as R  # noqa: E402

EXCLUDED_SECTIONS = re.compile(
    r"^(see also|references|notes|further reading|external links|sources|"
    r"bibliography|citations|footnotes|notes and references|society and culture|"
    r"notable (?:cases|people|patients)|in popular culture|popular culture|culture)$", re.I)
SENT_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z(\"“])")
ABBREV_PROTECT = re.compile(r"\b(e\.g|i\.e|et al|vs|approx|ca|cf|Fig|No|Dr|St)\.\s", re.I)


def split_sentences(text):
    protected = ABBREV_PROTECT.sub(lambda m: m.group(0).replace(". ", "<DOT> "), text)
    parts = SENT_SPLIT.split(protected)
    return [p.replace("<DOT> ", ". ").strip() for p in parts if p.strip()]


CITED_SPLIT = re.compile(r"(?<=[.!?])((?:\u27e6[^\u27e7]+\u27e7)*)\s+(?=[A-Z(\"\u201c])")


def split_cited(text):
    """Split into sentences, keeping citation tokens with the preceding sentence."""
    protected = ABBREV_PROTECT.sub(lambda m: m.group(0).replace(". ", "<DOT> "), text)
    pieces = CITED_SPLIT.split(protected)
    out, buf = [], ""
    for i, piece in enumerate(pieces):
        if i % 2 == 0:
            buf += piece
        else:
            buf += piece
            out.append(buf)
            buf = ""
    if buf:
        out.append(buf)
    return [o.replace("<DOT> ", ". ").strip() for o in out if o.strip()]


def reference_years(soup):
    """Map cite-note id -> earliest plausible publication year in the reference."""
    years = {}
    for li in soup.select("ol.references > li[id]"):
        txt = li.get_text(" ", strip=True)
        ys = [int(y) for y in re.findall(r"\b(19[5-9]\d|20[0-2]\d)\b", txt)]
        # access dates are typically the latest year; publication year is the
        # first year that appears in the formatted citation
        years[li["id"]] = ys[0] if ys else None
    return years


def unit_records(html):
    soup = BeautifulSoup(html, "lxml")
    root = soup.select_one(".mw-parser-output")
    ref_years = reference_years(soup)
    for bad in root.select(".navbox, .navbox-styles, .reflist, ol.references, .mw-references-wrap, "
                           ".hatnote, .shortdescription, .noprint, .mw-editsection, style, #toc, .toc, "
                           ".sistersitebox, .side-box, .ambox, .metadata, .mw-empty-elt"):
        bad.decompose()

    records = []
    section, subsection, lead = "Lead", "", True

    def cites_of(node):
        ids = []
        for sup in node.select("sup.reference a[href^='#cite_note']"):
            ids.append(sup["href"][1:])
        return [ref_years.get(i) for i in ids]

    def clean(node):
        for sup in node.select("sup"):
            sup.decompose()
        return re.sub(r"\s+", " ", node.get_text(" ", strip=True)).replace(" ,", ",").replace(" .", ".")

    def add(text, utype, years):
        text = text.strip()
        if len(text) < 3:
            return
        records.append({"section": section, "subsection": subsection, "lead": lead,
                        "unit_type": utype, "text": text,
                        "cite_years": [y for y in years if y]})

    for el in root.children:
        if not isinstance(el, Tag):
            continue
        if el.name == "div" and "mw-heading" in (el.get("class") or []):
            h = el.find(re.compile("^h[2-6]$"))
            title = h.get_text(" ", strip=True)
            if h.name == "h2":
                section, subsection = title, ""
            else:
                subsection = title
            lead = False
            continue
        if EXCLUDED_SECTIONS.match(section):
            continue
        if el.name == "table":
            cls = el.get("class") or []
            if "infobox" in cls:
                for tr in el.select("tr"):
                    th, td = tr.find("th"), tr.find("td")
                    if th and td and re.search(r"prognos|surviv", th.get_text(), re.I):
                        yrs = cites_of(td)
                        add(f"{th.get_text(' ', strip=True)}: {clean(td)}", "infobox", yrs)
                continue
            if "wikitable" in cls or "sortable" in cls:
                headers = []
                for tr in el.select("tr"):
                    cells = tr.find_all(["th", "td"], recursive=False)
                    if cells and all(c.name == "th" for c in cells) and not headers:
                        headers = [c.get_text(" ", strip=True) for c in cells]
                        continue
                    yrs = cites_of(tr)
                    vals = [clean(c) for c in cells]
                    if headers and len(headers) == len(vals):
                        txt = "; ".join(f"{h}: {v}" for h, v in zip(headers, vals))
                    else:
                        txt = "; ".join(vals)
                    cap = el.find("caption")
                    if cap:
                        txt = f"{cap.get_text(' ', strip=True)} | {txt}"
                    add(txt, "table_row", yrs)
            continue
        if el.name == "figure":
            cap = el.find("figcaption")
            if cap:
                add(clean(cap), "caption", cites_of(cap))
            continue
        blocks = []
        if el.name == "p":
            blocks = [("prose", el)]
        elif el.name in ("ul", "ol", "dl"):
            blocks = [("list_item", li) for li in el.find_all(["li", "dd"])]
        elif el.name == "div":
            for p in el.find_all(["p", "li"]):
                blocks.append(("prose" if p.name == "p" else "list_item", p))
            for cap in el.find_all("figcaption"):
                blocks.append(("caption", cap))
        for utype, node in blocks:
            node = BeautifulSoup(str(node), "lxml")
            for sup in node.select("sup"):
                a = sup.find("a", href=True)
                if "reference" in (sup.get("class") or []) and a and a["href"].startswith("#cite_note"):
                    sup.replace_with(f"\u27e6{a['href'][1:]}\u27e7")
                else:
                    sup.decompose()
            full = re.sub(r"\s+", " ", node.get_text(" ", strip=True))
            full = full.replace(" ,", ",").replace(" .", ".").replace(" \u27e6", "\u27e6")
            for sent in split_cited(full):
                ids = re.findall(r"\u27e6([^\u27e7]+)\u27e7", sent)
                text = re.sub(r"\u27e6[^\u27e7]+\u27e7", "", sent)
                add(text, utype, [ref_years.get(i) for i in ids])
    return records


def classify(df):
    rows = []
    for r in df.itertuples():
        stats = R.survival_statistics(r.text)
        neg, pos = R.valenced_terms(r.text)
        u1, u2a, u2b = R.uncertainty(r.text)
        v1 = R.uncertainty_v1(r.text)
        rows.append({
            "n_surv_stats": len(stats),
            "surv_stats": " || ".join(f"{k}:{v}" for k, v in stats),
            "n_neg": len(neg), "neg_terms": " || ".join(neg),
            "n_pos": len(pos), "pos_terms": " || ".join(pos),
            "heterogeneity": R.heterogeneity(r.text),
            "u1_individual_variability": u1, "u2a_figure_caveat": u2a,
            "u2b_evidence_uncertainty": u2b,
            "u1_v1": v1[0], "u2a_v1": v1[1], "u2b_v1": v1[2],
            "prognostic_unit": R.is_prognostic_unit(r.text, f"{r.section} {r.subsection}"),
            "n_words": len(re.findall(r"[A-Za-z]+(?:[-'][A-Za-z]+)*", r.text)),
        })
    return pd.concat([df.reset_index(drop=True), pd.DataFrame(rows)], axis=1)


def main():
    meta = json.loads((ROOT / "data/derived/revisions.json").read_text())
    frames = []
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
            frames.append(classify(recs))
    units = pd.concat(frames, ignore_index=True)
    units["unit_id"] = units.groupby(["article", "version"]).cumcount() + 1
    units.to_csv(ROOT / "data/derived/units.csv", index=False)
    print(units.groupby(["version", "article"])[["n_surv_stats", "n_neg", "n_pos"]].sum())


if __name__ == "__main__":
    main()
