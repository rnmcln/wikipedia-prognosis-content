# Prognostic information in English Wikipedia articles on brain tumours and common cancers

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.24686320.svg)](https://doi.org/10.5281/zenodo.24686320)

Analysis code and data for a two-level (article-level and statement-level) content analysis of numerical prognostic estimates, their context, and statements on heterogeneity and uncertainty in 17 English Wikipedia articles.

## Summary

Nine neuro-oncology articles (Glioblastoma, Astrocytoma, Anaplastic astrocytoma, Oligodendroglioma, Meningioma, Ependymoma, Medulloblastoma, Brain metastasis, Brain tumor) and eight comparator articles (Breast cancer, Prostate cancer, Lung cancer, Colorectal cancer, Pancreatic cancer, Melanoma, Acute myeloid leukemia, Hodgkin lymphoma) were analysed at the revisions live at 00:00 UTC on 22 January 2026. The corpus was selected purposively; results describe these articles only.

The deterministic rule set identifies:

- numerical prognostic estimates (percentages, proportions and durations for survival, mortality among patients, cure, remission, recurrence, relapse, progression or life expectancy; a range counts as one estimate) and their endpoint category;
- cues to a geographical or registry source, clinical subgroup or treatment, molecular diagnosis or disease setting, period and time origin, and attached citations, in three nested windows (statement; with adjacent sentences; whole paragraph);
- heterogeneity (H), general variability or uncertainty (Vg, with or without attribution to named factors), individual variability (Vi, strict and broader definitions), contextual qualification of estimates (Ec), explicit interpretive caveats (Ex) and evidence uncertainty (Ee).

Further measures: publication years and types of cited sources (structured citation metadata, Crossref, PubMed), legacy and current CNS tumour designations, readability, 2025 page views, and stability across revisions (28 January 2026; 30 November 2026). A structured article-level assessment (one investigator) characterises prognostic content at article level.

Principal results at the reference revisions:

| Measure | Value |
|---|---|
| Estimates; statements containing estimates | 200; 133 |
| Endpoint stated beyond generic survival terms | 62 (31.0%) of estimates |
| Articles with estimates in lead or infobox | 14 of 17 (6 of 9 neuro-oncology; 91.2% of neuro-oncology page views) |
| Neuro-oncology lead or infobox statements stating a period / a molecular diagnosis or disease setting / a geographical source | 0 / 0 / 2 of 11 |
| Statements naming a geographical or registry source, sentence / paragraph | 31 (23.3%) / 57 (42.9%) |
| Statements stating a period, sentence / paragraph | 28 (21.1%) / 56 (42.1%) |
| Dated citations published 2016 or earlier | 65 (59.6%) |
| Articles: uncertainty or variability addressed (article-level assessment) | 17 |
| Articles with H / Vg / Vi broader / Vi strict / Ec / Ex / Ee | 17 / 6 / 1 / 0 / 4 / 2 / 4 |

## Repository structure

```
code/
  01_fetch_revisions.py         pin revisions and archive rendered HTML
  02_window_revisions.py        edits to 28 Jan 2026 and end-of-window revisions
  03_pageviews.py               2025 monthly user page views
  04_extract.py                 segmentation, estimates, endpoints, cues, constructs
  05_citation_metadata.py       publication years and types of cited sources (cached)
  06_analysis.py                context windows, article summaries, method comparison, stability
  07_figures.py                 figures
  08_tables_and_values.py       tables, supplementary data and the value dictionary
  09_verification_package.py    workbooks for investigator verification (fixed seed)
  10_ingest_verification.py     summary of completed verification workbooks
  11_audit_package.py           targeted investigator audit workbook of the final outputs
  prognosis_rules.py            corpus-refined rule set (primary)
  rules/initial_rules.py        initial rule set (checksum in data/derived/rules_sha256_initial.txt)
data/
  raw/                          rendered HTML and section metadata; SHA256SUMS
  derived/                      revisions, page views, text units, estimates, citations, metadata cache
  human_coding/                 article-level manual assessment and its rules
output/                         results.json, values.json, tables, supplementary data
verification/                   codebook, investigator audit and verification workbooks
tests/                          unit tests of the rules on synthetic sentences
```

## Reproduction

Python 3.13 and the packages in `requirements.txt`. The figure script uses the Inter typeface if installed.

```
pip install -r requirements.txt
./run_all.sh            # offline, from archived revisions and cached metadata
./run_all.sh --fetch    # re-query the Wikipedia and Wikimedia APIs first
```

`run_all.sh` verifies the checksums of the archived HTML and of the initial rule set, runs the unit tests and regenerates all outputs. Bootstrap resampling and sampling for verification use a fixed seed (20260130); repeated runs produce identical outputs.

## Licences

Code: MIT licence (see `LICENSE`). Wikipedia text in `data/raw/` and quoted in derived files: Creative Commons Attribution-ShareAlike 4.0, with authorship recorded in the revision histories of the respective articles (revision identifiers in `data/derived/revisions.json`). Other data: CC BY 4.0.

## Citation

See `CITATION.cff`. Archived at Zenodo: https://doi.org/10.5281/zenodo.24686320 (all versions).
