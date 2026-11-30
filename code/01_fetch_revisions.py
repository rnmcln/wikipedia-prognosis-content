"""Retrieve pinned revisions of the 17 Wikipedia articles.

For each article: the revision live at the reference timestamp (primary),
all revisions within the coding window, and the revision live at the
current-retrieval timestamp (temporal stability analysis).
"""
import json, time, sys, pathlib, urllib.parse, urllib.request

UA = "WikiPrognosisStudy/1.0 (https://mcleanlab.org; research use)"
API = "https://en.wikipedia.org/w/api.php"
ROOT = pathlib.Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"

ARTICLES = [
    # (title, group)
    ("Glioblastoma", "neuro"), ("Astrocytoma", "neuro"),
    ("Anaplastic astrocytoma", "neuro"), ("Oligodendroglioma", "neuro"),
    ("Meningioma", "neuro"), ("Ependymoma", "neuro"),
    ("Medulloblastoma", "neuro"), ("Brain metastasis", "neuro"),
    ("Brain tumor", "neuro"),
    ("Breast cancer", "other"), ("Prostate cancer", "other"),
    ("Lung cancer", "other"), ("Colorectal cancer", "other"),
    ("Pancreatic cancer", "other"), ("Melanoma", "other"),
    ("Acute myeloid leukemia", "other"), ("Hodgkin lymphoma", "other"),
]
REF_TS = "2026-01-22T00:00:00Z"      # first coding batch returned 22 Jan 2026
WIN_START = "2026-01-12T00:00:00Z"   # coding window (approximate)
WIN_END = "2026-01-28T00:00:00Z"     # second batch returned 27 Jan 2026
CUR_TS = sys.argv[1] if len(sys.argv) > 1 else "2026-11-30T00:00:00Z"


def get(params):
    params = dict(params, format="json", formatversion="2")
    url = API + "?" + urllib.parse.urlencode(params)
    for attempt in range(12):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.load(r)
        except Exception as e:  # rate limiting or transient errors
            time.sleep(15 * (attempt + 1))
    raise RuntimeError(url)


def rev_at(title, ts):
    d = get({"action": "query", "prop": "revisions", "titles": title,
             "rvlimit": 1, "rvstart": ts, "rvdir": "older", "redirects": 1,
             "rvprop": "ids|timestamp|size"})
    page = d["query"]["pages"][0]
    return page["title"], page["revisions"][0]


def revs_between(title, start, end):
    d = get({"action": "query", "prop": "revisions", "titles": title,
             "rvlimit": 500, "rvstart": start, "rvend": end, "rvdir": "newer",
             "redirects": 1, "rvprop": "ids|timestamp|size"})
    return d["query"]["pages"][0].get("revisions", [])


def parse_html(revid):
    d = get({"action": "parse", "oldid": revid, "prop": "text|sections",
             "disablelimitreport": 1, "disableeditsection": 1})
    return d["parse"]["text"], d["parse"]["sections"]


def main():
    meta = []
    for title, group in ARTICLES:
        resolved, ref = rev_at(title, REF_TS)
        _, cur = rev_at(title, CUR_TS)
        window = revs_between(title, WIN_START, WIN_END)
        for label, rev in (("ref", ref), ("cur", cur)):
            out = RAW / f"{label}_{rev['revid']}.html"
            if not out.exists():
                html, sections = parse_html(rev["revid"])
                out.write_text(html, encoding="utf-8")
                (RAW / f"{label}_{rev['revid']}_sections.json").write_text(
                    json.dumps(sections, indent=1), encoding="utf-8")
                time.sleep(1.5)
        meta.append({"title": title, "resolved_title": resolved, "group": group,
                     "ref_revid": ref["revid"], "ref_timestamp": ref["timestamp"],
                     "ref_bytes": ref["size"], "cur_revid": cur["revid"],
                     "cur_timestamp": cur["timestamp"], "cur_bytes": cur["size"],
                     "n_edits_in_coding_window": len(window)})
        print(title, ref["revid"], ref["timestamp"], len(window), flush=True)
        time.sleep(1.0)
    (ROOT / "data" / "derived" / "revisions.json").write_text(
        json.dumps({"reference_timestamp": REF_TS, "current_timestamp": CUR_TS,
                    "window": [WIN_START, WIN_END], "articles": meta}, indent=1))


if __name__ == "__main__":
    main()
