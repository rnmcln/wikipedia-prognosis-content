# Prognostic information in English Wikipedia articles on brain tumours and common cancers

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24686320.svg)](https://doi.org/10.5281/zenodo.24686320)

Analysis code and data for a content analysis of how 17 English Wikipedia articles present survival figures, prognostic heterogeneity and uncertainty.

## Summary

Nine neuro-oncology articles (Glioblastoma, Astrocytoma, Anaplastic astrocytoma, Oligodendroglioma, Meningioma, Ependymoma, Medulloblastoma, Brain metastasis, Brain tumor) and eight comparator articles (Breast cancer, Prostate cancer, Lung cancer, Colorectal cancer, Pancreatic cancer, Melanoma, Acute myeloid leukemia, Hodgkin lymphoma) were analysed at the revision live on 22 January 2026.

Each article was coded manually with a structured form and by a prespecified sentence-level rule set. The rule set identifies:

- survival figures (percentages, proportions and durations quantifying survival, mortality among patients, cure, recurrence, relapse, remission, progression or life expectancy);
- evaluative prognostic terms (negative; positive or neutral);
- heterogeneity (prognosis differing by a patient, tumour or treatment characteristic);
- individual variability (U1), caveats about the survival figures themselves (U2a) and uncertainty about the evidence on an outcome (U2b).

Further measures: population and period cues in statements containing survival figures, publication year of cited sources, readability of the lead and prognosis sections, 2025 page views, and stability across revisions (end of the coding window, 28 January 2026; 30 November 2026).

Principal results at the reference revisions:

| Measure | Value |
|---|---|
| Survival figures, rule-based / manual | 219 / 124 (median 11 / 8 per article) |
| Concordance of counts (Lin's CCC, 95% CI) | 0.39 (−0.02 to 0.73) |
| Articles with a survival figure in the lead or infobox | 14 of 17 (97.4% of 2025 page views) |
| Statements with figures naming a population / a period | 22.1% / 21.4% of 145 |
| Cited sources for these statements published 2016 or earlier | 49.7% of 145 |
| Articles with heterogeneity / U1 / U2a / U2b | 17 / 7 / 5 / 4 |
| Manual item "uncertainty or variability addressed" | 17 of 17 |
| Concordance of evaluative-term counts (CCC) | 0.01 |

## Repository structure

```
code/
  01_fetch_revisions.py      pin revisions (22 Jan 2026 and current) and archive rendered HTML
  02_window_revisions.py     edits up to 28 Jan 2026 and end-of-window revisions
  03_extract_units.py        segmentation into text units and rule application
  04_pageviews.py            2025 monthly user page views (Wikimedia REST API)
  05_analysis.py             article summaries, agreement, group comparison, stability
  06_figures.py              figures (greyscale; vector and 600-dpi raster)
  07_supplementary_data.py   classified units with extracted items
  08_tables.py               formatted tables
  prognosis_rules.py         rule set (revision 2, primary)
data/
  raw/                       rendered HTML and section metadata for every analysed revision
  derived/                   revision metadata, page views, text units, frozen revision-1 rules and checksum
  human_coding/              article-level manual coding and coding rules
output/                      results.json, article summaries, tables, classified units
```

## Reproduction

Python 3.13 and the packages in `requirements.txt`. The figure script uses the Inter typeface if installed.

```
pip install -r requirements.txt
./run_all.sh            # offline, from archived revisions
./run_all.sh --fetch    # re-query the Wikipedia and Wikimedia APIs first
```

Bootstrap resampling uses a fixed seed (20260130). Two consecutive offline runs produce byte-identical outputs.

The revision-1 rule file (`data/derived/prognosis_rules_v1_frozen.py`) was fixed before comparison with the manual coding; its SHA-256 checksum is in `data/derived/rules_sha256_at_freeze.txt`. Revision 2 adds three U1 patterns and two U2a patterns after a keyword screen; outputs under both revisions are reported in `data/derived/units.csv` (`u1_v1`, `u2a_v1`).

## Licences

Code: MIT licence (see `LICENSE`). Wikipedia text in `data/raw/` and quoted in derived files: Creative Commons Attribution-ShareAlike 4.0, with authorship recorded in the revision histories of the respective articles (revision identifiers in `data/derived/revisions.json`). Other data: CC BY 4.0.

## Citation

See `CITATION.cff`. Archived at Zenodo: https://doi.org/10.5281/zenodo.24686320 (all versions); v1.0.0: https://doi.org/10.5281/zenodo.24686321.
