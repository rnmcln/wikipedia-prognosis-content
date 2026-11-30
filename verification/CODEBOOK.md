# Codebook for investigator verification

Applies to `statement_verification.xlsx` (sheet `statements`) and `source_traceability.xlsx` (sheet `headline_estimates`). Judge each row against the archived revision shown in `permanent_link`, not the current article.

## 1. Definitions

**Numerical prognostic estimate.** A percentage, proportion (for example "half", "one in five") or duration that quantifies survival, mortality among patients, cure, recurrence, relapse, remission, progression or life expectancy.
- A range ("5–10%", "10 to 13 months") is one estimate.
- Each subgroup, stage, treatment arm or time point with its own value is a separate estimate ("70%, 30% and 10%" is three estimates).
- Not estimates: the time frame of a rate or of a survival statement ("five-year" in "five-year survival"; "five years" in "20% survive five years from diagnosis"), ages and age cut-offs, eligibility cut-offs ("life expectancy of less than 10 years"), surveillance or programme durations, follow-up durations, risks of occurrence ("50% chance of developing metastases"), performance-status or resection cut-offs, incidence, shares of cases, population mortality counts or trends, tumour shrinkage, and results from animal or cell models.
- Treatment effects expressed on an outcome ("improved median survival by five weeks", "reduces recurrence by a third") are estimates.

**Endpoint.** The outcome the estimate measures: survival, unspecified ("survival", "survive", "alive", "live"); overall survival; relative or net survival; disease-specific survival; progression- or event-free survival (including disease-, recurrence- and relapse-free survival); recurrence or relapse; cure or remission; mortality or death; life expectancy; other or ambiguous. "Survival, unspecified" is correct when the text gives no more specific endpoint.

**Source population or geography (sentence).** The statement itself names a country, region, registry or population-based source (for example "in the United States", "SEER", "worldwide"). A clinical subgroup alone (stage, grade, age group) does not count here.

**Period (sentence).** The statement itself names a calendar year or period, or labels the figure as historical.

**Constructs** (judge only the statement; use the neighbouring text only to understand it):
- **Vg, general variability or uncertainty:** prognosis, outcomes or survival are described as variable, widely varying, unpredictable or uncertain. Code yes also when the variation is attributed to named factors in the same sentence.
- **Vi, individual variability (strict):** outcomes differ between individuals within a clinically similar group, or a population figure does not determine an individual's outcome (for example "statistics cannot predict an individual's outcome"). Record unexplained longer survival of some patients or references to long-term survivors in `comment` as "Vi broader"; they do not meet the strict definition.
- **Ec, contextual qualification of an estimate:** the estimate is labelled historical, is described as immature (median not reached), is given with an interval estimate, or discordant estimates from different reports are presented.
- **Ex, explicit interpretive caveat:** the text states a limitation of the figures' reliability, contemporary relevance or applicability (for example "figures can be misleading", "trials include only younger patients", "these statistics are based on people diagnosed years ago").
- **Ee, evidence uncertainty:** the evidence on an outcome or on an effect on survival, recurrence or death is stated to be uncertain, limited or unknown.

Heterogeneity alone (prognosis differs by stage, grade, age or molecular status) is not Vg, Vi, Ec, Ex or Ee.

## 2. Statement sheet: which columns to complete

Each row lists its sampling frames in `frames`.

| Frame | Rows | Complete |
|---|---|---|
| F1 neuro statement | all statements with estimates in the nine neuro-oncology articles | `chk_estimates`, `false_estimates`, `missed_estimates`, `chk_endpoints`, `chk_geography`, `chk_period` |
| F2 lead or infobox statement | all statements with estimates in a lead section or infobox | as F1 |
| F3 comparator sample | 30 randomly selected comparator statements outside the lead (seed 20260130) | as F1 |
| F4 construct positive | every unit flagged with Vg, Vi, Ec, Ex or Ee | `rev_Vg` to `rev_Ee` |
| F5 screen candidate | units with a prognosis term and an uncertainty-related keyword but no construct flag | `rev_Vg` to `rev_Ee`, `missed_estimates` |
| F6 random negative | 30 randomly selected units with a prognosis term, no estimate and no flag | `rev_Vg` to `rev_Ee`, `missed_estimates` |

A row in several frames receives the union of the columns.

- `chk_estimates`: **correct** if every item in `rule_estimates` is an estimate under section 1 and no estimate in the statement is missing; otherwise **incorrect**; **ambiguous** if the definition does not decide.
- `false_estimates`: list the extracted items that are not estimates, separated by semicolons.
- `missed_estimates`: list estimates in the statement that were not extracted, separated by semicolons.
- `chk_endpoints`: **correct** if each endpoint in square brackets in `rule_estimates` matches section 1.
- `chk_geography`, `chk_period`: is `rule_geography_sentence` or `rule_period_sentence` correct for the statement alone?
- `rev_Vg` … `rev_Ee`: your own judgement, **yes** or **no**, independent of `rule_constructs`.
- `comment`: only where a judgement needs explanation.

## 3. Source traceability sheet

One row per numerical estimate in the lead or infobox of a neuro-oncology article (15 estimates). Open the cited source (titles, DOIs and PMIDs are given).

| Column | Values |
|---|---|
| `src_accessed` | full text; abstract only; not accessible |
| `src_figure_found` | exact; rounded or derived; not found; not checkable |
| `src_population` | free text: diagnosis and cohort as defined in the source (for example "SEER, glioblastoma, all ages") |
| `src_diagnostic_framework` | histological (pre-2016); WHO 2016 integrated; WHO 2021; mixed or unclear; not applicable |
| `src_period` | free text: diagnosis or recruitment period, if stated |
| `src_treatment_setting` | newly diagnosed; recurrent; mixed; untreated; unclear |
| `src_endpoint` | free text: endpoint and time origin as defined in the source |
| `src_applicability` | **clear**: the population, diagnostic definition and treatment era match a patient diagnosed today with the named tumour; **potentially limited**: at least one of these differs materially; **indeterminate**: the source does not allow a judgement |
| `src_reason` | none; diagnostic classification; treatment era; patient selection; endpoint or time origin; population or registry; several; other |
| `src_comment` | free text |

## 4. Recording rules

- Record judgements once; do not revise rows after seeing the summary.
- Note the date of completion and the reviewer's initials in `README` of each workbook (first empty row).
- Return both workbooks under their original names to `verification/` and run `python3 code/10_ingest_verification.py`.
