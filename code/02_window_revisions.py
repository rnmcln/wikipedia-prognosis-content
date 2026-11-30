"""List edits between the reference timestamp and the end of the coding window and
retrieve the revision live at the end of the window (sensitivity analysis)."""
import json, time, pathlib, importlib.util
ROOT = pathlib.Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("f", ROOT / "code" / "01_fetch_revisions.py")
f = importlib.util.module_from_spec(spec); spec.loader.exec_module(f)
meta = json.loads((ROOT / "data/derived/revisions.json").read_text())
for a in meta["articles"]:
    if "winend_revid" in a:
        continue
    revs = f.revs_between(a["resolved_title"], f.REF_TS, f.WIN_END)
    a["n_edits_ref_to_window_end"] = len(revs)
    _, end = f.rev_at(a["resolved_title"], f.WIN_END)
    a["winend_revid"] = end["revid"]; a["winend_timestamp"] = end["timestamp"]
    out = ROOT / "data/raw" / f"winend_{end['revid']}.html"
    if end["revid"] != a["ref_revid"] and not out.exists():
        html, sec = f.parse_html(end["revid"])
        out.write_text(html); (ROOT / "data/raw" / f"winend_{end['revid']}_sections.json").write_text(json.dumps(sec))
    print(a["title"], len(revs), end["revid"] == a["ref_revid"], flush=True)
    (ROOT / "data/derived/revisions.json").write_text(json.dumps(meta, indent=1))
    time.sleep(1)
(ROOT / "data/derived/revisions.json").write_text(json.dumps(meta, indent=1))
