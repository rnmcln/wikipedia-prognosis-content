"""Rule set for sentence-level classification of prognostic content in English
Wikipedia articles on cancer.

Two rule sets are distinguished.

Initial rule set (rules/initial_rules.py, SHA-256 recorded in
data/derived/rules_sha256_initial.txt): numerical prognostic estimates,
evaluative terms, heterogeneity and three uncertainty constructs (U1, U2a, U2b),
fixed before any comparison with the article-level manual coding.

Final rule set (this module): the estimate extraction of the initial rule set,
unchanged, with character spans added; endpoint classification of each
estimate; context cues; and a stricter set of uncertainty constructs refined
by inspection of candidate statements in the corpus.

Constructs of the final rule set
--------------------------------
estimate         a percentage, proportion or duration quantifying survival,
                 mortality among patients, cure, recurrence, relapse,
                 remission, progression or life expectancy; a range counts
                 as one estimate
H                prognosis differs by a named patient, tumour or treatment
                 characteristic
V-general        outcomes or prognosis described as variable, widely varying,
                 unpredictable or uncertain, without establishing that the
                 variation persists among clinically similar patients
V-individual     outcomes can differ between individuals within a group, or a
                 population estimate does not determine an individual outcome
E-context        contextual qualification of an estimate: labelled as
                 historical, immature (median not reached), interval
                 estimate, or discordant estimates from different reports
E-caveat         explicit interpretive caveat: a statement that reported
                 figures can mislead, do not account for relevant factors,
                 derive from selected populations, or do not apply to
                 individuals
E-evidence       the evidence on an outcome is stated to be uncertain,
                 limited or unknown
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
SIZE_BY = re.compile(r"(?:shrink\w*|reduc\w*|decreas\w*)\s+(?:the\s+)?(?:tumou?r\s+)?(?:size|volume)\s+by\s+(?:about\s+|approximately\s+)?$|(?:size|volume)\s+by\s+$", re.I)
MODEL_CONTEXT = re.compile(r"\bin (?:mice|rats|rodents|animal models?|vitro)\b|\bcell lines?\b|\bmouse models?\b", re.I)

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




# ================================================================ final rule set
# final rule set only: further exclusions for durations and inclusion of "x of y patients"
FINAL_DUR_TIMEFRAME_BEFORE = re.compile(r"(?:surviv\w*|alive|living)\s+(?:for\s+)?$", re.I)
FINAL_DUR_TIMEFRAME_AFTER = re.compile(r"^\s*(?:on\s+)?(?:from|after|following|post)\b", re.I)
FINAL_DUR_CUTOFF_BEFORE = re.compile(r"(?:life expectancy|lifespan) of\s*$|\bthe first\s*$|\bduring the first\s*$|"
                                     r"\bage (?:greater|older|younger|less|more) than\s*$|\bage\s*(?:>|<|≥|≤)\s*$", re.I)
FINAL_DUR_PROGRAMME_AFTER = re.compile(r"^\s*(?:-|\s)?(?:[a-z]+ )?(?:programme|program|course|regimen|plan)\b", re.I)
FINAL_X_OF_Y = re.compile(rf"\b(?:{WORDNUM}|\d{{1,3}}) (?:of|out of) (?:the )?\d{{1,4}} (?:patients|people|children|adults|cases)\b", re.I)


FINAL_PCT_EXCLUDE_AFTER = re.compile(
    r"^\)?\s*(?:of (?:all )?(?:new )?(?:diagnoses|cases)\b|of (?:men|women|people|adults) (?:over|aged|older)\b|"
    r"of (?:miners|workers|smokers)\b|(?:more|less) likely to (?:get|develop)\b|"
    r"(?:chance|risk) of (?:cancer occurring|developing|brain metastas\w*|metastas\w*|occurrence)\b)", re.I)


def _final_keep(text, s, e, kind):
    if kind in ("percentage", "proportion"):
        return not FINAL_PCT_EXCLUDE_AFTER.match(text[e:e + 40])
    if kind != "duration":
        return True
    before, after = text[max(0, s - 40):s], text[e:e + 30]
    if (FINAL_DUR_TIMEFRAME_BEFORE.search(before) and FINAL_DUR_TIMEFRAME_AFTER.match(after)
            and (PCT.search(text) or PROPORTION.search(text) or FINAL_X_OF_Y.search(text)
                 or re.search(r"\bper ?cent(?:age)?\b|\bproportion\b", text, re.I))):
        return False
    if FINAL_DUR_CUTOFF_BEFORE.search(before) or FINAL_DUR_PROGRAMME_AFTER.match(after):
        return False
    return True


def estimates(text: str):
    """Numerical prognostic estimates with character spans.

    Inclusion logic of the initial rule set with added exclusions (values attached to
    tumour size; animal or cell models; durations that are the time frame of a survival
    statement, eligibility or age cut-offs, surveillance or programme durations) and one
    added inclusion ("x of y patients"); returns a list of
    dicts with kind, value, start and end."""
    if not SURVIVAL_ANCHOR.search(text):
        return []
    out = []
    for s, e, kind, val in _strip_ages_and_timeframes(text):
        window = text[max(0, s - 90): e + 90]
        if not SURVIVAL_ANCHOR.search(text[max(0, s - 120): e + 120]):
            continue
        if kind in ("percentage", "proportion") and TUMOUR_FEATURE_FOLLOW.match(text[e:e + 60]):
            continue
        if SIZE_CONTEXT.search(window) and not re.search(r"surviv|cure|recur|relaps|remission", text[max(0, s - 40): e + 40], re.I):
            continue
        # final rule set only: values attached to tumour size or volume, and values from animal or
        # cell models, are excluded even when a survival term occurs nearby
        if SIZE_BY.search(text[max(0, s - 40):s]) or MODEL_CONTEXT.search(text):
            continue
        if kind in ("percentage", "proportion") and EPI_CONTEXT.search(window) and not re.search(
                r"surviv|cure|recur|relapse|remission|progression", window, re.I):
            continue
        if YEAR.fullmatch(val.strip()):
            continue
        if not _final_keep(text, s, e, kind):
            continue
        out.append({"kind": kind, "value": val.strip(), "start": s, "end": e})
    for m in FINAL_X_OF_Y.finditer(text):
        if any(not (m.end() <= d["start"] or m.start() >= d["end"]) for d in out):
            continue
        if SURVIVAL_ANCHOR.search(text[max(0, m.start() - 120): m.end() + 120]) and not MODEL_CONTEXT.search(text):
            out.append({"kind": "proportion", "value": m.group(0), "start": m.start(), "end": m.end()})
    return sorted(out, key=lambda d: d["start"])


def survival_statistics(text: str):
    """Backward-compatible list of (kind, value)."""
    return [(d["kind"], d["value"]) for d in estimates(text)]


# ---------------------------------------------------------------- endpoints
# ordered from most to least specific; the endpoint term nearest to the
# estimate (preceding terms preferred at equal distance) is assigned
ENDPOINTS = [
    ("progression- or event-free survival", r"(?:progression|event|disease|recurrence|relapse|metastasis|failure|cancer)[- ]free"
                                           r"(?: survival)?|\b(?:pfs|efs|dfs|rfs|ffp)\b|without (?:relapse|recurrence|progression)"),
    ("relative or net survival", r"(?:cumulative )?relative survival|net survival"),
    ("disease-specific survival", r"(?:cancer|disease|tumou?r)[- ]specific survival"),
    ("overall survival", r"overall survival|\bos\b"),
    ("recurrence or relapse", r"recurr\w*|\brecurs?\b|relaps\w*|\breturns?\b|\bcomes back\b"),
    ("cure or remission", r"\bcured?\b|cure rates?|curable|remission"),
    ("mortality or death", r"mortality|\bdie[sd]?\b|dying|death|fatal\w*|\bkill\w*"),
    ("life expectancy", r"life expectancy|lifespan|life span"),
    ("survival, unspecified", r"surviv\w*|\balive\b|\blive[sd]?\b|\bliving\b"),
]
_ENDPOINT_RE = [(name, re.compile(p, re.I)) for name, p in ENDPOINTS]


def endpoint(text: str, start: int, end: int) -> str:
    """Endpoint category of the estimate at text[start:end]."""
    best = None
    for rank, (name, rx) in enumerate(_ENDPOINT_RE):
        for m in rx.finditer(text):
            if m.end() <= start:
                d = start - m.end()
            elif m.start() >= end:
                d = m.start() - end + 0.5  # following terms rank after preceding at equal distance
            else:
                d = 0
            if d > 160:
                continue
            key = (d, rank)
            if best is None or key < best[0]:
                best = (key, name)
    if best is None:
        return "other or ambiguous"
    # a generic survival term next to a more specific one is resolved to the
    # specific term when both occur within the same clause
    return best[1]


ENDPOINT_SPECIFIED = {"progression- or event-free survival", "relative or net survival",
                      "disease-specific survival", "overall survival", "recurrence or relapse",
                      "cure or remission", "mortality or death", "life expectancy"}

# ---------------------------------------------------------------- context cues
GEOGRAPHY = re.compile(
    r"\b(?:united states|u\.s\.|\(us\b|\bus\b|united kingdom|\buk\b|england|scotland|wales|europe\w*|germany|"
    r"france|italy|india|japan|china|korea|australia|canada|nordic|scandinavia\w*|africa\w*|asia\w*|"
    r"worldwide|globally|global|world|high[- ]income|low[- ]income|lower[- ]income|wealthy countries|"
    r"countr(?:y|ies)|nation\w*|population[- ]based|registry|registries|seer|cbtrus|national cancer institute|\bnci\b)", re.I)
SUBGROUP = re.compile(
    r"\b(?:stage\s*(?:[0-4]|i{1,3}v?|iv)\w*|stages?|grade\s*(?:[1-4]|i{1,3}v?|iv)\b|grades?|low[- ]grade|high[- ]grade|"
    r"anaplastic|atypical|benign|malignant|localized|localised|regional|distant|metasta\w*|spread|advanced|early|"
    r"in situ|invasive|confined|subtypes?|type|histolog\w*|molecular|idh\w*|1p/19q|codelet\w*|deletion|mgmt|"
    r"methylat\w*|mutat\w*|wild[- ]?type|her2|hormone|triple[- ]negative|small[- ]cell|non[- ]small|"
    r"adenocarcinoma|neuroendocrine|wnt|shh|group [34]|risk|children|childhood|child|adults?|infants?|"
    r"adolescents?|aged?|older|younger|elderly|men|women|patients? (?:with|who|under|over|aged)|those (?:with|who)|"
    r"people (?:with|who|under|over|aged)|treated|treatment|untreated|without treatment|with (?:surgery|"
    r"radiation|radiotherapy|chemotherapy|temozolomide)|surgery|resect\w*|removal|class|kps|karnofsky|"
    r"recurrent|relapsed|newly diagnosed|refractory|elderly|apl|promyelocytic|limited[- ]stage|extensive[- ]stage)\b", re.I)
PERIOD = re.compile(r"\b(?:19|20)\d{2}\b|\bhistorical\w*\b|\bsince\b", re.I)
TIME_ORIGIN = re.compile(
    r"\b(?:from|after|since|following|at) (?:the )?(?:time of )?(?:initial )?(?:diagnos\w*|surgery|resection|"
    r"operation|treatment|relapse|recurrence|transplant\w*|randomi[sz]ation)|\bpost[- ]?(?:operative|diagnosis)", re.I)

# ---------------------------------------------------------------- uncertainty constructs
_SUBJ = r"(?:prognos\w*|outcomes?|survival|course|outlook|life expectancy)"
V_GENERAL = re.compile(
    _SUBJ + r"\b[^.;]{0,40}?\bvar(?:y|ies|ied)\b|"
    + _SUBJ + r"\b[^.;]{0,40}(?:is|are|remains?) (?:highly |very |often )?(?:variable|unpredictable|uncertain)|"
    r"(?:highly |very )?variable " + _SUBJ + r"|"
    r"(?:wide|broad|large) (?:range|variation|variability) (?:of|in) " + _SUBJ + r"|range of (?:possible )?outcomes|"
    r"uncertain(?:ty)? (?:of|about|in|regarding|surrounding) [^.]{0,30}prognos\w*|"
    r"unpredictabl\w*|difficult to predict|hard to predict|cannot be predicted", re.I)
V_INDIVIDUAL = re.compile(
    r"\bindividual (?:patients?|people|persons?|outcomes?|prognos\w*|cases?|survival)|"
    r"(?:each|every) (?:patient|person|individual|case) is different|case[- ]by[- ]case|"
    r"(?:even|also) (?:among|within|in) (?:patients|people|those) (?:with|who)|"
    r"some (?:patients|people|individuals) (?:live|survive)\w* (?:much |considerably |far |many )?(?:longer|for many years|for years|beyond)|"
    r"why some (?:patients|people) survive|(?:a few|a small number of|a minority of) (?:patients|people) (?:live|survive)|"
    r"long[- ]term survivors?|outliv\w*|"
    r"(?:cannot|can't|can not|do not|does not) (?:predict|determine|tell) (?:what|how|an individual|individual|the outcome)", re.I)
# strict subset of Vi: explicit variation between individuals within a group, or explicit
# statement that a population estimate does not determine an individual's outcome
# (excludes references to unexplained longer survival of some patients or long-term survivors)
V_INDIVIDUAL_STRICT = re.compile(
    r"\bindividual (?:patients?|people|persons?|outcomes?|prognos\w*|cases?|survival)|"
    r"(?:each|every) (?:patient|person|individual|case) is different|case[- ]by[- ]case|"
    r"(?:even|also) (?:among|within|in) (?:patients|people|those) (?:with|who)|"
    r"(?:cannot|can't|can not|do not|does not) (?:predict|determine|tell) (?:what|how|an individual|individual|the outcome)", re.I)
E_CONTEXT = re.compile(
    r"historical(?: \w+){0,2} (?:survival|data|figures|estimates|series|median)|"
    r"(?:older|earlier) (?:data|figures|estimates|series)|"
    r"not (?:yet )?reached|yet to be reached|"
    r"\b95 ?% (?:ci|confidence|credible)|\bci\b|confidence interval|credible interval|"
    r"as low as [^.]{0,40} as high as|(?:studies|reports|series|estimates) (?:vary|differ|report different|disagree)", re.I)
E_CAVEAT = re.compile(
    r"misleading|"
    r"(?:do|does|may|might|can)(?: not|n't)(?: always)? (?:reflect|apply|factor|account|capture|represent|take into account)|"
    r"(?:averages?|medians?) (?:only|do not|does not|cannot)|"
    r"(?:statistics|figures|estimates|rates|numbers|data) (?:are|is|were) (?:based on|derived from) (?:people|patients|data|cases) (?:diagnosed|treated)|"
    r"(?:trials|studies) (?:often |usually |typically |mostly )?(?:include|enrol|enroll|recruit)\w* only|"
    r"(?:should|must) be interpreted (?:with caution|carefully|cautiously)|outdated", re.I)
E_EVIDENCE = re.compile(
    r"(?:limited|insufficient|conflicting|inconsistent|low[- ]quality|weak|little) (?:evidence|data|studies)|"
    r"evidence (?:is|was|remains) (?:limited|insufficient|unclear|conflicting|weak|inconclusive|uncertain)|"
    r"(?:it )?(?:is|remains?) (?:unclear|uncertain|unknown|not (?:yet )?(?:known|clear|established)) (?:whether|if|how|why|what|which)|"
    r"whether [^.]{0,140}(?:is|are|remains?) (?:not (?:yet )?(?:known|clear|established)|unclear|uncertain|unknown)|"
    r"(?:effect|benefit|impact|role|value) [^.]{0,80}(?:is|are|remains?) (?:unclear|uncertain|unknown|not (?:yet )?(?:known|established|clear))|"
    r"remains? (?:unclear|uncertain|unknown)|uncertain to affect", re.I)
# a variability statement attributed in the same clause to named factors is
# heterogeneity, not residual variability
ATTRIBUTED = re.compile(r"depend\w*|based on|according to|by (?:stage|type|grade|subtype)|with (?:stage|grade|type)|"
                        r"across (?:the world|countries|regions)", re.I)


def constructs(text: str) -> dict:
    """Final-rule-set constructs for one unit (all require a prognosis anchor)."""
    prog = bool(SURVIVAL_ANCHOR.search(text))
    vg = prog and bool(V_GENERAL.search(text))
    vi = prog and bool(V_INDIVIDUAL.search(text))
    return {
        "H": heterogeneity(text),
        "V_general": vg,
        "V_general_attributed": vg and bool(ATTRIBUTED.search(text)),
        "V_individual": vi,
        "V_individual_strict": prog and bool(V_INDIVIDUAL_STRICT.search(text)),
        "E_context": prog and bool(E_CONTEXT.search(text)),
        "E_caveat": prog and bool(E_CAVEAT.search(text)),
        "E_evidence": prog and bool(E_EVIDENCE.search(text)),
    }


# molecular diagnosis or disease setting (subset of clinical population context)
DIAGNOSTIC_SETTING = re.compile(
    r"\bidh\w*|\bmgmt\b|1p/19q|codelet\w*|h3 k27|\bwnt\b|\bshh\b|\bmolecular\w*|newly diagnosed|"
    r"\brecurren(?:t|ce)\b(?! rate)|\bprogressive disease\b|first[- ]line|second[- ]line", re.I)


def context_cues(text: str) -> dict:
    return {"geography": bool(GEOGRAPHY.search(text)), "subgroup": bool(SUBGROUP.search(text)),
            "diagnostic_setting": bool(DIAGNOSTIC_SETTING.search(text)),
            "period": bool(PERIOD.search(text)), "time_origin": bool(TIME_ORIGIN.search(text))}
