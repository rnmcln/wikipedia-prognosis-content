"""Monthly user pageviews (all access methods) for calendar year 2025 from the
Wikimedia REST API, as an exposure measure for each article."""
import json, time, pathlib, urllib.parse, urllib.request
import pandas as pd
ROOT = pathlib.Path(__file__).resolve().parents[1]
UA = "WikiPrognosisStudy/1.0 (https://mcleanlab.org; research use)"
BASE = ("https://wikimedia.org/api/rest_v1/metrics/pageviews/per-article/"
        "en.wikipedia/all-access/user/{t}/monthly/2025010100/2025123100")
meta = json.loads((ROOT / "data/derived/revisions.json").read_text())
rows = []
for a in meta["articles"]:
    t = urllib.parse.quote(a["resolved_title"].replace(" ", "_"), safe="")
    req = urllib.request.Request(BASE.format(t=t), headers={"User-Agent": UA})
    for attempt in range(8):
        try:
            d = json.load(urllib.request.urlopen(req, timeout=60))
            break
        except Exception:
            time.sleep(10 * (attempt + 1))
    for it in d["items"]:
        rows.append({"article": a["title"], "month": it["timestamp"][:6], "views": it["views"]})
    time.sleep(2)
pv = pd.DataFrame(rows)
pv.to_csv(ROOT / "data/derived/pageviews_2025_monthly.csv", index=False)
print(pv.groupby("article")["views"].agg(["sum", "count"]).sort_values("sum"))
