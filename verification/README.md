# Investigator verification (to be completed by ALM)

## Why this is needed

The rule-based extraction is deterministic and every output is listed, which makes the
analysis reproducible but does not by itself show that the rules classify the text
correctly. The article-level manual assessment cannot serve as a check, because it used a
different unit, counting scope and construct definitions. The manuscript currently reports
rule-based results only and states, as a limitation, that outputs were not compared with
item-level human judgement.

A targeted verification by one clinician against fixed criteria removes that limitation
for the clinically important material without a new round of full coding. It allows the
manuscript to report (a) the share of extracted estimates, endpoints and context cues that
were correct, (b) whether the small number of uncertainty statements is correctly
classified and whether relevant statements were missed, and (c) for the most prominent
neuro-oncology estimates, whether the cited source describes a population that matches a
patient diagnosed today. Uncorrected rule-based results stay primary; verified results are
reported alongside them.

## Files

| File | Content | Rows | Estimated time |
|---|---|---|---|
| `statement_verification.xlsx` | Statements and units to check (frames F1 to F6, see CODEBOOK section 2), sorted by `priority` | 221 | priority 1: about 1 hour; all rows: 4 to 5 hours |
| `source_traceability.xlsx` | Neuro-oncology lead and infobox estimates, with cited sources to open | 15 | 2 to 3 hours |
| `CODEBOOK.md` | Definitions and completion rules | | read first (15 min) |
| `*_frame.csv` | The same sampling frames as plain CSV (for reference; do not edit) | | |
| `frames_summary.json` | Number of rows per frame | | |

Random samples (F3, F6) are drawn with seed 20260130 by `code/09_verification_package.py`;
re-running the script reproduces the same rows.

## Priorities

- **Priority 1 (essential, 37 rows):** all units classified under an uncertainty construct (including the single individual-variability statement and the two explicit caveats) and all neuro-oncology lead and infobox statements. Together with `source_traceability.xlsx`, this is the minimum needed to report investigator verification of the principal findings.
- **Priority 2 (high):** remaining neuro-oncology statements and keyword-enriched candidates for missed uncertainty statements (terms such as individual, each, median, average, cannot, may not, misleading, historical, representative, applicable, despite, although, even among). The enriched sample supports a targeted check, not an unbiased estimate of sensitivity.
- **Priority 3 (standard):** random comparator statements and random units without estimates or flags.

## Procedure

1. Read `CODEBOOK.md`.
2. Complete the shaded columns of both workbooks using the drop-down values. Judge against
   the archived revision (`permanent_link`), not the current article.
3. Record initials and date in the README sheet of each workbook.
4. Save both workbooks under their original names in this folder.
5. Run `python3 code/10_ingest_verification.py`. It writes `output/verification_results.json`
   and `output/verification_summary.md` and does not change any rule-based result.
6. Return the two workbooks; the summary is then added to the manuscript (Methods, Results,
   Limitations) and the supplement. Suggested wording is in `text_after_verification.md`.

## Optional: second check of the source traceability

The source traceability sheet involves clinical judgement (diagnostic framework,
applicability). If JK or SS can independently complete `src_applicability` and `src_reason`
for the same 15 rows in a copy of the workbook, agreement can be reported; this is not
required.
