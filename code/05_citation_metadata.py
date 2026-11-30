"""Citation metadata for sources cited in statements containing numerical
prognostic estimates (reference revisions).

Publication year hierarchy:
  1. structured metadata embedded in the rendered citation (COinS rft.date)
  2. Crossref record for the DOI (issued date)
  3. PubMed record for the PMID (publication date)
  4. year in parentheses following the author list in the formatted citation
  5. first four-digit year in the formatted citation
  otherwise missing.
Source type is derived from PubMed publication types, the COinS genre and
title keywords. Network responses are cached in data/derived/citation_api_cache.json,
so the script reruns offline once the cache exists.
"""
import json, re, time, pathlib, urllib.parse, urllib.request, os
import pandas as pd
from bs4 import BeautifulSoup

ROOT = pathlib.Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/derived/citation_api_cache.json"
UA = "WikiPrognosisStudy/1.0 (https://mcleanlab.org; research use)"
cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}


def fetch_json(url, suffix=""):
    """GET url (+ suffix, e.g. an API key, which is not stored in the cache key)."""
    if url in cache:
        return cache[url]
    for attempt in range(5):
        try:
            req = urllib.request.Request(url + suffix, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r:
                data = json.load(r)
            break
        except urllib.error.HTTPError as e:
            if e.code == 404:
                data = None
                break
            time.sleep(3 * (attempt + 1))
        except Exception:
            time.sleep(3 * (attempt + 1))
    else:
        data = None
    cache[url] = data
    time.sleep(0.15)
    return data


def coins_of(node):
    z = node.select_one("span.Z3988")
    if not z:
        return {}
    q = urllib.parse.parse_qs(z.get("title", ""))
    return {k: v[0] for k, v in q.items()}


def parse_references(html):
    soup = BeautifulSoup(html, "lxml")
    out = {}
    for li in soup.select("ol.references > li[id]"):
        coins = coins_of(li)
        if not coins:
            # shortened footnote: follow the link to the full bibliography entry
            a = li.select_one("a[href^='#CITEREF']")
            if a:
                tgt = soup.find(id=a["href"][1:])
                if tgt is not None:
                    holder = tgt if tgt.name != "cite" else tgt.parent
                    coins = coins_of(holder) or coins_of(tgt.parent)
        txt = li.get_text(" ", strip=True)
        doi = None
        for a in li.select("a[href*='doi.org/']"):
            doi = urllib.parse.unquote(a["href"].split("doi.org/", 1)[1]).lower()
            break
        if not doi and coins.get("rft_id", "").startswith("info:doi/"):
            doi = coins["rft_id"][9:].lower()
        pmid = None
        for a in li.select("a[href*='pubmed']"):
            m = re.search(r"(\d{5,9})", a["href"])
            if m:
                pmid = m.group(1)
                break
        paren = re.search(r"\((?:\d{1,2} )?(?:[A-Z][a-z]+ )?((?:19|20)\d{2})(?:-\d{2}-\d{2})?\)", txt)
        first = re.search(r"\b(19[5-9]\d|20[0-2]\d)\b", txt)
        out[li["id"]] = {
            "coins_date": coins.get("rft.date"), "coins_genre": coins.get("rft.genre"),
            "title": coins.get("rft.atitle") or coins.get("rft.btitle") or coins.get("rft.title") or "",
            "container": coins.get("rft.jtitle") or coins.get("rft.btitle") or "",
            "doi": doi, "pmid": pmid,
            "text_year_paren": int(paren.group(1)) if paren else None,
            "text_year_first": int(first.group(1)) if first else None,
            "text": txt[:400],
        }
    return out


def year_of(s):
    if not isinstance(s, str):
        return None
    m = re.search(r"(19|20)\d{2}", s)
    return int(m.group(0)) if m else None


def main():
    meta = json.loads((ROOT / "data/derived/revisions.json").read_text())
    units = pd.read_csv(ROOT / "data/derived/units.csv")
    ref = units[(units.version == "ref") & (units.n_estimates > 0)]
    key = os.environ.get("NCBI_API_KEY", "")
    rows = []
    for a in meta["articles"]:
        refs = parse_references((ROOT / "data/raw" / f"ref_{a['ref_revid']}.html").read_text(encoding="utf-8"))
        sub = ref[ref.article == a["title"]]
        for u in sub.itertuples():
            for cid in json.loads(u.cite_ids):
                r = dict(refs.get(cid, {}))
                r.update({"article": a["title"], "group": a["group"], "unit_id": u.unit_id, "cite_id": cid,
                          "found": cid in refs})
                rows.append(r)
    df = pd.DataFrame(rows)
    # external metadata
    cr_year, pm_year, pm_types = [], [], []
    for r in df.itertuples():
        y = None
        if isinstance(r.doi, str) and r.doi:
            d = fetch_json("https://api.crossref.org/works/" + urllib.parse.quote(r.doi))
            if d and d.get("message"):
                msg = d["message"]
                parts = (msg.get("issued") or {}).get("date-parts") or [[None]]
                y = parts[0][0]
        cr_year.append(y)
        y2, types = None, []
        if isinstance(r.pmid, str) and r.pmid:
            url = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi?" + urllib.parse.urlencode(
                {"db": "pubmed", "id": r.pmid, "retmode": "json"})
            d = fetch_json(url, ("&api_key=" + key) if key else "")
            if d and "result" in d and r.pmid in d["result"]:
                res = d["result"][r.pmid]
                y2 = year_of(res.get("pubdate"))
                types = res.get("pubtype", [])
        pm_year.append(y2)
        pm_types.append("; ".join(types))
    CACHE.write_text(json.dumps(cache, indent=0, sort_keys=True))
    df["crossref_year"], df["pubmed_year"], df["pubmed_types"] = cr_year, pm_year, pm_types
    df["coins_year"] = df.coins_date.apply(year_of)

    ACCESS = re.compile(r"Retrieved|Archived|Accessed", re.I)

    def resolve(r):
        for col, lab in (("coins_year", "structured citation metadata"), ("crossref_year", "Crossref"),
                         ("pubmed_year", "PubMed"), ("text_year_paren", "citation text (date field)")):
            v = r[col]
            if pd.notna(v):
                return int(v), lab
        if pd.notna(r["text_year_first"]) and not ACCESS.search(str(r["text"])):
            return int(r["text_year_first"]), "citation text (first year)"
        if ACCESS.search(str(r["text"])):
            return None, "indeterminate (access or archive date only)"
        return None, "missing"
    res = df.apply(resolve, axis=1, result_type="expand")
    df["pub_year"], df["pub_year_source"] = res[0], res[1]
    acc = df.text.str.extract(r"(?:Retrieved|Accessed)[^0-9]{0,20}(?:\d{1,2} )?(?:[A-Z][a-z]+ )?(?:\d{1,2}, )?((?:19|20)\d{2})")[0]
    df["access_year"] = pd.to_numeric(acc, errors="coerce")
    ext = df[["crossref_year", "pubmed_year"]].bfill(axis=1).iloc[:, 0]
    df["year_disagreement"] = df.coins_year.notna() & ext.notna() & (df.coins_year != ext)

    def stype(r):
        t = (str(r.title) + " " + str(r.container) + " " + str(r.text)).lower()
        types = (r.pubmed_types or "").lower()
        if re.search(r"statistic|seer|cbtrus|registry|facts (?:&|and) figures|cancer stat|survival rates? for|"
                     r"cancer research uk|cancer\.net|cancer\.org|national cancer institute|gco\.iarc|globocan", t):
            return "registry or statistics resource"
        if "guideline" in types or re.search(r"guideline|consensus|recommendation", t):
            return "guideline or consensus"
        if "randomized controlled trial" in types or "clinical trial" in types:
            return "clinical trial"
        if "meta-analysis" in types or "systematic review" in types or "review" in types:
            return "review or meta-analysis"
        if r.coins_genre in ("book", "bookitem"):
            return "book or chapter"
        if isinstance(r.doi, str) or isinstance(r.pmid, str) or r.coins_genre == "article":
            return "other journal article"
        return "web page or other"
    df["source_type"] = df.apply(stype, axis=1)

    def skey(r):
        if isinstance(r.doi, str) and r.doi:
            return "doi:" + r.doi
        if isinstance(r.pmid, str) and r.pmid:
            return "pmid:" + r.pmid
        t = re.sub(r"\W+", " ", str(r.title or r.text)).strip().lower()[:120]
        return "title:" + t
    df["source_key"] = df.apply(skey, axis=1)
    df.to_csv(ROOT / "data/derived/citations.csv", index=False)
    CACHE.write_text(json.dumps(cache, indent=0, sort_keys=True))
    print(len(df), "citation occurrences;", df.source_key.nunique(), "unique sources;",
          df.pub_year_source.value_counts().to_dict(), "disagreements", int(df.year_disagreement.sum()))


if __name__ == "__main__":
    main()
