"""Prespecified rule set for sentence-level classification of prognostic content
in English Wikipedia articles on cancer.

The rules were fixed before any comparison with the independent manual coding.
All patterns operate on lower-cased text units (sentences, list items, table
rows, infobox rows) after removal of citation markers.

Constructs
----------
survival statistic   a numerical value (percentage, proportion or duration)
                     that quantifies survival, mortality among patients, cure,
                     recurrence, relapse, remission, progression or life
                     expectancy; counted once per numerical expression, so
                     each subgroup, stage or treatment arm contributes one item
valenced term        an evaluative expression about prognosis or disease
                     course, classified as negative or as positive/neutral
heterogeneity        a statement that prognosis differs by a patient, tumour
                     or treatment characteristic
individual variability (U1)
                     a statement that outcomes vary between individual
                     patients or are unpredictable for a given patient
figure caveat (U2a)  a statement about the limits of the prognostic figures
                     themselves (data age, estimation, interval estimates,
                     immature follow-up, discordant estimates, applicability
                     to individuals)
evidence uncertainty (U2b)
                     a statement that the evidence on an outcome (survival,
                     recurrence, death) is uncertain, limited or unknown
"""
import re

# ---------------------------------------------------------------- numbers
WORDNUM = (r"(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|"
           r"thirteen|fourteen|fifteen|sixteen|eighteen|twenty|thirty|forty|fifty|"
           r"sixty|seventy|eighty|ninety|a hundred)")
NUM = rf"(?:\d+(?:[.,]\d+)?|{WORDNUM})"
RANGE = rf"{NUM}(?:\s*(?:–|-|—|to)\s*{NUM})?"
CMP = r"(?:<|>|≤|≥|~|about |approximately |around |nearly |almost |over |under |up to |more than |less than |fewer than |at least |roughly )?"

PCT = re.compile(rf"{CMP}{RANGE}\s*(?:%|per ?cent|percent)", re.I)
PROPORTION = re.compile(
    r"\b(?:half|one[- ]third|a third|two[- ]thirds|one[- ]quarter|a quarter|"
    r"three[- ]quarters|one[- ]fifth|a fifth|one[- ]in[- ](?:two|three|four|five|ten))\b"
    r"|\b\d{1,3}\s+(?:in|out of)\s+\d{1,3}\b(?!\d)", re.I)
DURATION = re.compile(
    rf"{CMP}{RANGE}\s*(?:-|\s)?(?:months?|years?|weeks?|days?|mo\b|yr\b)", re.I)

# a duration followed by one of these words is the time frame of a rate
# ("5-year survival", "ten-year recurrence") rather than a statistic itself
TIMEFRAME_FOLLOW = re.compile(
    r"^\s*(?:-|\s)?(?:overall |relative |net |disease[- ]free |progression[- ]free |"
    r"event[- ]free |recurrence[- ]free |relapse[- ]free |cancer[- ]specific |"
    r"median |mean |actuarial |local |cumulative )?"
    r"(?:survival|surviv|mortality|recurrence|relapse|risk|rate|cure|control|"
    r"follow|period|os\b|pfs\b|efs\b|outcome|probability|life|mark|landmark)", re.I)
# durations that are ages, intervals of follow-up or calendar expressions
AGE_PRECEDE = re.compile(
    r"(?:[<>≤≥]=?\s*|(?:children|adults|patients|people|aged?|those)\s*\(\s*|follow[- ]up (?:of|was|period of)\s*|\bage[sd]?\s*\(?|\bage[sd]?\b|\baged\b|\bolder than\b|\byounger than\b|\bunder\b|\bover\b|"
    r"\bchildren\b|\bpatients\b|\bpeople\b|\bthose\b|\bin\b|\bwithin the\b|\bfor\b|\bafter\b|"
    r"\bfollow(?:ed)?[- ]up\b|\bover the (?:past|last|next)\b|\bperiod of\b|\bevery\b|\bspan\b)\s*$",
    re.I)
AGE_FOLLOW = re.compile(r"^\s*(?:-|\s)?(?:of age|old|-old|and older|and over|or older|"
                        r"or younger|and younger|of life)", re.I)
THRESHOLD_PRECEDE = re.compile(
    r"(?:\b(?:at|by|within|after|beyond|past|over|for|to|longer than|more than|at least|for at least|"
    r"for more than|for longer than|up to|(?:in|over|during|within) the (?:next|following|first|subsequent))\s*)$", re.I)
FOLLOWUP_PRECEDE = re.compile(r"follow(?:ed)?[- ]up (?:of|was|period of|time of|duration of)\s*$", re.I)
TIMEPOINT_PRECEDE = re.compile(
    r"\bat\s*$|\bat\s+(?:\d+(?:\.\d+)?|" + WORDNUM + r")[\s-]*(?:years?|months?)\s*,?\s*(?:(?:\d+|" + WORDNUM
    + r")[\s-]*(?:years?|months?)\s*,?\s*)*(?:and\s*)?$", re.I)
YEAR = re.compile(r"\b(?:18|19|20)\d{2}\b")

# ---------------------------------------------------------------- anchors
SURVIVAL_ANCHOR = re.compile(
    r"\bsurviv\w*|\bmortality\b|\bcase[- ]fatality\b|\bfatality rate\b|"
    r"\bdie[sd]?\b|\bdying\b|\bdeath rate\b|\bcured?\b|\bcure rates?\b|\bcurable\b|"
    r"\brecurr(?:ence|ences|ed|ing)\b|\brecurs?\b|\brecurrent (?:disease|tumou?rs?|cancers?|glioblastoma|meningioma)\b|\brelaps\w*|\bremission\b|\bprogression[- ]free\b|\bevent[- ]free\b|"
    r"\bdisease[- ]free\b|\blife expectancy\b|\bprognos\w*|\boutlook\b|"
    r"\blive (?:for |longer|beyond|more than)|\balive\b|\blong[- ]term surviv\w*", re.I)
# percentages describing shares of incidence, deaths in the population,
# diagnoses or tumour features are not prognostic statistics
EPI_CONTEXT = re.compile(
    r"\b(?:of (?:all |)(?:cancer |)deaths\b|deaths (?:from|due to|worldwide|per year|annually|each year)|"
    r"cause of (?:cancer )?death|leading cause|account(?:s|ed)? for|of (?:all |)(?:cases|tumou?rs|"
    r"cancers|diagnoses|neoplasms)\b|incidence|are diagnosed|were diagnosed|new cases|"
    r"prevalen\w*|per 100,?000|lifetime risk|risk of developing|\brisk of [a-z ]{0,25}cancer\b|"
    r"annual(?:ly)?\b|mortality (?:rate )?(?:has )?(?:decreased|increased|declined|fell|rose|dropped)|"
    r"\bdie of\b)", re.I)
TUMOUR_FEATURE_FOLLOW = re.compile(
    r"^\s*(?:\([^)]{0,20}\))?\s*\)?\s*\+?\s*(?:"
    r"of (?:all )?(?:new )?cases\b(?! (?:survive|are cured|recur|relapse|die))"
    r"|(?:of (?:the )?)?(?:resection|removal|excision|extent|methylat\w*|mutat\w*|express\w*|positiv\w*|negativ\w*)"
    r"|of (?:all )?(?:cases|tumou?rs|patients|people|children|adults) (?:have|had|show|harbou?r|carry|are|were|present)"
    r"|of (?:TCGA|the) cases)", re.I)
SIZE_CONTEXT = re.compile(r"shrink\w*|tumou?r (?:size|volume)|in mice|in rats|in vitro|cell lines?", re.I)

# ---------------------------------------------------------------- valence
NEG_TERMS = [
    r"poor(?:er)? (?:prognosis|prognoses|outcomes?|survival|outlook)",
    r"worse (?:prognos\w*|outcomes?|survival|outlook)",
    r"(?:very |extremely )?(?:dismal|grim|bleak)",
    r"\bfatal\b", r"\blethal\b", r"\bdeadl(?:y|iest)\b", r"\bincurable\b", r"\bnot curable\b",
    r"\buntreatable\b", r"\bterminal\b", r"\blife[- ]threatening\b",
    r"(?:highly |most |very |more |particularly )aggressive", r"\baggressive\b",
    r"unfavou?rable", r"adverse (?:prognosis|prognostic|outcome)",
    r"almost always (?:recurs|fatal|returns|progress)", r"invariabl[ey] (?:recurs|fatal|progress|leads)",
    r"inevitabl[ey] (?:recurs|fatal|progress|leads)", r"high(?:er)? (?:mortality|risk of death|recurrence rate)",
    r"short(?:er)? survival", r"rapidly (?:fatal|progressive|progresses)",
    r"(?:no|without) (?:known )?cure", r"difficult to treat", r"hard to treat",
    r"low(?:er)? (?:survival|cure) rates?", r"devastating", r"\bmalignant course\b",
]
POS_TERMS = [
    r"(?:good|better|best|excellent|favou?rable|improved|improving) (?:prognosis|prognoses|outcomes?|survival|outlook)",
    r"\bcurable\b", r"\bcan (?:often |usually |frequently )?be cured\b", r"\bcured\b",
    r"\bhighly treatable\b", r"\btreatable\b", r"\bslow[- ]growing\b", r"\bindolent\b",
    r"\bbenign course\b", r"\blong[- ]term surviv\w*", r"\blonger survival\b",
    r"\bhigh(?:er)? (?:survival|cure) rates?\b", r"\blow(?:er)? (?:risk of )?(?:recurrence|mortality)\b",
    r"\bresponds? well\b", r"\bgenerally good\b", r"\bnormal life expectancy\b",
]
NEG_RE = re.compile("|".join(f"(?:{t})" for t in NEG_TERMS), re.I)
POS_RE = re.compile("|".join(f"(?:{t})" for t in POS_TERMS), re.I)
# "aggressive" describing treatment, not disease
AGGRESSIVE_TREATMENT = re.compile(
    r"aggressive (?:[\w-]+ ){0,2}(?:treatments?|therap\w*|chemo\w*|radio\w*|surgery|surgical|resections?|"
    r"management|approach\w*|regimens?|care|interventions?|multimodality)", re.I)

# ---------------------------------------------------------------- heterogeneity
HET_FACTOR = re.compile(
    r"\b(?:age|older|younger|children|adults|elderly|grade|stage|subtype|type|"
    r"histolog\w*|molecular|mutation|mutant|wild[- ]?type|idh|mgmt|1p/19q|codelet\w*|methylat\w*|"
    r"her2|hormone receptor|egfr|alk|braf|kras|flt3|npm1|cytogenetic\w*|karyotype|"
    r"performance status|karnofsky|kps|extent of (?:surgical )?resection|resection|"
    r"location|size|number of|metasta\w*|spread|sex|gender|treatment|therapy|surgery|"
    r"radiotherapy|chemotherapy|risk group|high[- ]risk|low[- ]risk|standard[- ]risk|"
    r"wnt|shh|group 3|group 4|simpson|lymph node|tumou?r burden|primary)\b", re.I)
HET_RELATION = re.compile(
    r"\b(?:depend\w*|var(?:y|ies|ied|iable|iability|ying)|differ\w*|"
    r"(?:better|worse|longer|shorter|higher|lower|improved|reduced|increased|decreased)\b|"
    r"associated with|correlat\w*|predict\w*|prognostic (?:factor|marker|significance|value|indicator)|"
    r"favou?rable|unfavou?rable|influenc\w*|affect\w*|determin\w*|stratif\w*|according to|"
    r"ranging from|range from|compared (?:with|to)|whereas|while)\b", re.I)

# ---------------------------------------------------------------- uncertainty
U1_PATTERNS = re.compile(
    r"var(?:y|ies) (?:widely|considerably|greatly|significantly|substantially|markedly|a great deal)|"
    r"(?:wide|broad|large) (?:range|variation|variability)|"
    r"(?:highly |very )?variable (?:prognosis|outcome|course|survival|clinical course)|"
    r"(?:prognosis|outcome|course|survival) (?:is|are|remains?) (?:highly |very )?(?:variable|unpredictable|uncertain)|"
    r"unpredictabl\w*|difficult to predict|cannot be predicted|hard to predict|"
    r"some (?:patients|people|individuals) (?:live|survive)|(?:a few|a small number of|a minority of) (?:patients|people) (?:live|survive)|"
    r"long[- ]term survivors?|outliv\w*|individual (?:patients?|cases?|outcomes?|prognosis)|"
    r"(?:each|every) (?:patient|person|case) is different|on a case[- ]by[- ]case", re.I)
# U2a: caveats about the prognostic figures themselves
U2A_PATTERNS = re.compile(
    r"misleading|"
    r"(?:statistics|figures|estimates|rates|numbers|data) (?:are|is|were|may be|can be|might be) (?:based on|from|derived|averages?|estimates?|outdated|old)|"
    r"(?:based on|derived from) (?:data|patients|people|cases|studies) (?:diagnosed|treated|from)|"
    r"(?:do|does|may|might|can)(?: not|n't) (?:reflect|apply|predict|account|factor|capture|represent|take into account)|"
    r"(?:averages?|median) (?:only|does not|do not|cannot)|"
    r"(?:cannot|can't|can not) (?:predict|tell|determine) (?:what|how|an individual|individual)|"
    r"\b95 ?% (?:ci|confidence|credible)|\bci\b|confidence interval|credible interval|"
    r"not (?:yet )?reached|yet to be reached|"
    r"historical (?:median |cumulative |relative )?(?:survival|data|figures|estimates|series)|"
    r"(?:older|earlier) (?:data|figures|estimates|series)|"
    r"(?:studies|reports|series|estimates) (?:vary|differ|report different|disagree)|"
    r"as low as [^.]{0,40} as high as", re.I)
# U2b: uncertainty about the evidence on outcomes (effect on survival or recurrence unknown)
U2B_PATTERNS = re.compile(
    r"(?:limited|insufficient|conflicting|inconsistent|low[- ]quality|weak|little) (?:evidence|data|studies)|"
    r"evidence (?:is|was|remains) (?:limited|insufficient|unclear|conflicting|weak|inconclusive|uncertain)|"
    r"(?:it )?(?:is|remains?) (?:unclear|uncertain|unknown|not (?:yet )?(?:known|clear|established)) (?:whether|if|how|why|what|which)|"
    r"whether [^.]{0,140}(?:is|are|remains?) (?:not (?:yet )?(?:known|clear|established)|unclear|uncertain|unknown)|"
    r"(?:effect|benefit|impact|role|value) [^.]{0,80}(?:is|are|remains?) (?:unclear|uncertain|unknown|not (?:yet )?(?:known|established|clear))|"
    r"remains? (?:unclear|uncertain|unknown)|uncertain to affect", re.I)


# ---------------------------------------------------------------- revision 2
# Additions made once, after a high-recall keyword screen of prognosis-related
# units not flagged by revision 1 (see Methods). Revision-1 outputs are retained
# for sensitivity analysis.
U1_ADD = re.compile(
    r"uncertain(?:ty)? (?:of|about|in|regarding|surrounding) [^.]{0,30}prognos\w*|"
    r"prognos\w* [^.;]{0,40}(?:is|are|remains?) (?:highly |very |often )?(?:variable|unpredictable|uncertain)|"
    r"(?:considerably|widely|greatly|substantially|markedly) var(?:y|ies|ied)", re.I)
U2A_ADD = re.compile(
    r"historical(?: \w+){0,2} (?:survival|data|figures|estimates|series)|"
    r"(?:trials|studies) (?:often |usually |typically |mostly )?(?:include|enrol|enroll|recruit)\w* only", re.I)


def is_prognostic_unit(text: str, section: str) -> bool:
    """A unit is prognosis-related if it contains a survival anchor or sits in a
    section whose heading denotes prognosis or outcome."""
    return bool(SURVIVAL_ANCHOR.search(text)) or bool(
        re.search(r"prognos|outlook|survival|outcome|epidemiolog", section, re.I)
        and SURVIVAL_ANCHOR.search(text))


def _strip_ages_and_timeframes(text):
    """Return list of (start, end, kind, string) numerical survival items."""
    items = []
    taken = []

    def overlaps(a, b):
        return any(not (b <= s or a >= e) for s, e in taken)

    for m in PCT.finditer(text):
        items.append((m.start(), m.end(), "percentage", m.group(0)))
        taken.append((m.start(), m.end()))
    for m in PROPORTION.finditer(text):
        if not overlaps(m.start(), m.end()):
            items.append((m.start(), m.end(), "proportion", m.group(0)))
            taken.append((m.start(), m.end()))
    for m in DURATION.finditer(text):
        if overlaps(m.start(), m.end()):
            continue
        after = text[m.end():m.end() + 40]
        before = text[max(0, m.start() - 25):m.start()]
        long_before = text[max(0, m.start() - 70):m.start()]
        if FOLLOWUP_PRECEDE.search(long_before):
            continue
        if TIMEFRAME_FOLLOW.match(after) or TIMEPOINT_PRECEDE.search(long_before):
            continue
        if AGE_FOLLOW.match(after):
            continue
        if AGE_PRECEDE.search(before) and not re.search(r"surviv|live|lived|median|mean|of\s*$", before[-12:], re.I):
            # "in 5 years", "after 10 years", "under 40 years" are intervals or ages
            continue
        lead_cmp = re.match(r"(?:over|more than|at least|up to|beyond)\s", m.group(0), re.I)
        if (THRESHOLD_PRECEDE.search(before) or lead_cmp) and (PCT.search(text) or PROPORTION.search(text)):
            # "x% survive longer than five years", "recurrence at 10 years was 9%":
            # the duration is the time frame of a proportion
            continue
        items.append((m.start(), m.end(), "duration", m.group(0)))
        taken.append((m.start(), m.end()))
    return items


def survival_statistics(text: str):
    """Numerical survival statistics in a single unit (list of strings)."""
    if not SURVIVAL_ANCHOR.search(text):
        return []
    out = []
    for s, e, kind, val in _strip_ages_and_timeframes(text):
        window = text[max(0, s - 90): e + 90]
        # the survival anchor must occur within the local window of the number
        if not SURVIVAL_ANCHOR.search(text[max(0, s - 120): e + 120]):
            continue
        if kind in ("percentage", "proportion") and TUMOUR_FEATURE_FOLLOW.match(text[e:e + 60]):
            continue
        if SIZE_CONTEXT.search(window) and not re.search(r"surviv|cure|recur|relaps|remission", text[max(0, s - 40): e + 40], re.I):
            continue
        if kind in ("percentage", "proportion") and EPI_CONTEXT.search(window) and not re.search(
                r"surviv|cure|recur|relapse|remission|progression", window, re.I):
            continue
        if YEAR.fullmatch(val.strip()):
            continue
        out.append((kind, val.strip()))
    return out


def valenced_terms(text: str):
    neg = [m.group(0) for m in NEG_RE.finditer(text)
           if not AGGRESSIVE_TREATMENT.search(text[max(0, m.start() - 12):m.end() + 40])]
    pos = [m.group(0) for m in POS_RE.finditer(text)
           if not re.match(r"cured (?:meats?|fish|ham|pork|foods?)", text[m.start():m.end() + 8], re.I)]
    # avoid double counting "curable" inside "incurable"/"not curable"
    pos = [p for p in pos if not re.search(r"(?:in|not )" + re.escape(p), text, re.I)
           or text.lower().count(p.lower()) > text.lower().count("in" + p.lower())]
    return neg, pos


def heterogeneity(text: str) -> bool:
    return bool(SURVIVAL_ANCHOR.search(text) and HET_FACTOR.search(text) and HET_RELATION.search(text))


def uncertainty_v1(text: str):
    """Revision-1 rules: (U1, U2a, U2b)."""
    prog = SURVIVAL_ANCHOR.search(text)
    u1 = bool(prog and U1_PATTERNS.search(text))
    u2a = bool(prog and U2A_PATTERNS.search(text))
    u2b = bool(prog and U2B_PATTERNS.search(text))
    return u1, u2a, u2b


def uncertainty(text: str):
    """Revision-2 rules (primary): (U1 individual variability, U2a figure caveat,
    U2b evidence uncertainty)."""
    prog = SURVIVAL_ANCHOR.search(text)
    u1, u2a, u2b = uncertainty_v1(text)
    u1 = u1 or bool(prog and U1_ADD.search(text))
    u2a = u2a or bool(prog and U2A_ADD.search(text))
    return u1, u2a, u2b
