"""Unit tests for the rule set on synthetic sentences (run: python3 -m pytest tests)."""
import sys, pathlib, shutil, subprocess
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "code"))
import prognosis_rules as R  # noqa: E402
from rules import initial_rules as R0  # noqa: E402


def vals(t):
    return [d["value"] for d in R.estimates(t)]


def test_range_is_one_estimate():
    assert vals("Five-year survival is estimated at 5–10%.") == ["5–10%"]
    assert vals("Median survival is 10 to 13 months.") == ["10 to 13 months"]


def test_listed_estimates_counted_separately_and_time_frames_excluded():
    t = "One-, three- and five-year survival rates are 70%, 30% and 10%."
    assert vals(t) == ["70%", "30%", "10%"]
    t = "The cumulative relative survival rate was 60%, 52%, and 47% at 5 years, 10 years, and 20 years, respectively."
    assert vals(t) == ["60%", "52%", "47%"]


def test_ages_cutoffs_followup_and_epidemiology_excluded():
    assert vals("Increasing age (> 60 years) carries a worse prognostic risk.") == []
    assert vals("Children under 5 years of age have a 10-year survival of 70%.") == ["70%"]
    assert vals("Median progression-free survival was 95 weeks (follow-up of 73 weeks).") == ["95 weeks"]
    assert vals("Lung cancer accounts for 25% of cancer deaths and 1.8 million deaths each year.") == []
    assert vals("Age under 50 is linked to longer survival, as is 98%+ resection.") == []
    assert vals("Fewer than 5–10% of people survive longer than five years.") == ["Fewer than 5–10%"]


def test_word_numbers_and_proportions():
    assert vals("Without treatment, survival is typically three months.") == ["three months"]
    assert vals("About half of people survive more than 5 years after diagnosis.") == ["half"]


def test_final_extraction_matches_initial():
    for t in ["Median survival was 14.6 months versus 12.1 months.", "Prognosis: 95% ten year survival with complete removal",
              "Five-year survival rates range from 30 to 99%, depending on stage."]:
        assert [(d["kind"], d["value"]) for d in R.estimates(t)] == R0.survival_statistics(t)


def ep(t):
    return [R.endpoint(t, d["start"], d["end"]) for d in R.estimates(t)]


def test_endpoints():
    assert ep("The five-year progression-free survival is 21%.") == ["progression- or event-free survival"]
    assert ep("The 5-year relative survival rate was 69% overall.") == ["relative or net survival"]
    assert ep("Following complete removal fewer than 20% recur.") == ["recurrence or relapse"]
    assert ep("Mortality from the operation is often less than 4%.") == ["mortality or death"]
    assert ep("Life expectancy ~12 months with treatment") == ["life expectancy"]
    assert ep("Median survival is 15 months.") == ["survival, unspecified"]


def test_constructs():
    c = R.constructs("Reported survival figures can be misleading since they do not always factor in the type of treatment.")
    assert c["E_caveat"] and not c["E_context"]
    c = R.constructs("Breast cancer prognosis varies widely depending on how far the tumor has spread.")
    assert c["V_general"] and c["V_general_attributed"] and not c["V_individual"]
    c = R.constructs("While the impact of the cancer on those who survive varies greatly, adaptation is needed.")
    assert not c["V_general"]
    c = R.constructs("Historical median survival time: 17.1 months.")
    assert c["E_context"] and not c["E_caveat"]
    c = R.constructs("Much remains unknown about why some patients survive longer.")
    assert c["V_individual"] and c["E_evidence"]
    c = R.constructs("Survival depends on age and grade.")
    assert c["H"] and not any(c[k] for k in ["V_general", "V_individual", "E_context", "E_caveat", "E_evidence"])


def test_context_cues():
    c = R.context_cues("In the United States between 2012 and 2016, five-year survival was 6.8%.")
    assert c["geography"] and c["period"]
    c = R.context_cues("Without treatment, survival is typically three months.")
    assert not c["geography"] and not c["period"] and c["subgroup"]
    assert R.context_cues("Survival from diagnosis was 15 months.")["time_origin"]


def test_tumour_size_and_model_values_excluded_in_final_rules():
    t = ("Treatment in mice was effective in shrinking tumor size by 20% and increasing duration of survival.")
    assert vals(t) == []
    assert R0.survival_statistics(t) == [("percentage", "20%")]


def test_final_rule_refinements():
    assert vals("Only four of 66 patients were still alive 5 years after a relapse.") == ["four of 66 patients"]
    assert vals("Around 20% of people survive five years from their diagnosis.") == ["Around 20%"]
    assert vals("For those with a life expectancy of less than 10 years, screening is not recommended; survival is high.") == []
    assert vals("Prognosis across age groups differs especially during the first three years post-diagnosis.") == []
    assert vals("The poorer prognosis is associated with an age greater than 65 years.") == []


def test_final_rule_occurrence_and_case_shares_excluded():
    assert vals("Those whose cancer has spread nearby (around 15% of diagnoses) have five-year survival rates of 60–80%.") == ["60–80%"]
    assert vals("Patients in remission have a 50% chance of brain metastases developing; survival is poor.") == []


def test_time_frame_in_caption_without_numeric_percentage():
    assert vals("Percent of people who survive five years from a lung cancer diagnosis over time") == []
