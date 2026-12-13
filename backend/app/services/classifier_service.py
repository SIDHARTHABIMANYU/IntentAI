"""Rule-based classification: issue type -> team, and priority safety rules.

The LLM suggests an issue type and priority; this service validates them and
guarantees safe results (e.g. anything involving fire/smoke is always critical).
"""
import re

from app.core.constants import ISSUE_TYPES, PRIORITIES, TEAM_BY_ISSUE

CRITICAL = re.compile(
    r"\b(fire|smoke|smoking|sparks?|sparking|gas leak|flood(ed|ing)?|electric(al)? shock|"
    r"electrocut\w*|injur\w*|trapped|collaps\w*|burning|explosion)\b"
)
HIGH = re.compile(
    r"\b(no power|power (cut|outage|failure)|blackout|burst|overflow\w*|no water|"
    r"leak\w*|stuck|sewage)\b"
)
LOW = re.compile(
    r"\b(flicker\w*|dim|minor|cosmetic|paint|stain\w*|scratch\w*|dust\w*|squeak\w*|slightly)\b"
)

ISSUE_KEYWORDS = {
    "electrical": r"\b(lights?|bulbs?|tubelight|power|electric\w*|sockets?|switch\w*|wiring|fuse|short circuit)\b",
    "plumbing": r"\b(taps?|water|pipes?|drain\w*|toilets?|flush|sinks?|washroom|restroom|plumb\w*)\b",
    "hvac": r"\b(acs?|a/c|air[- ]?condition\w*|cooling|heating|ventilation|hvac|temperature)\b",
    "cleaning": r"\b(clean\w*|dirty|garbage|trash|dustbin|mop\w*|spill\w*|smell)\b",
    "it_network": r"\b(wifi|wi-fi|internet|network|printer|computer|laptop|projector|server)\b",
    "security": r"\b(security|cctv|camera|lock\w*|theft|stolen|unauthori[sz]ed|door access)\b",
    "structural": r"\b(wall|ceiling|crack\w*|floor|roof|window|door|stairs?|lift|elevator)\b",
    "furniture": r"\b(chairs?|desks?|tables?|cupboards?|cabinets?|furniture)\b",
    "pest_control": r"\b(pests?|rats?|mice|cockroach\w*|ants?|termites?|mosquito\w*)\b",
}

_RANK = {p: i for i, p in enumerate(PRIORITIES)}


def _normalize_type(value: str | None) -> str:
    return (value or "").strip().lower().replace(" ", "_").replace("-", "_")


def infer_issue_type(text: str) -> str | None:
    for issue_type, pattern in ISSUE_KEYWORDS.items():
        if re.search(pattern, text):
            return issue_type
    return None


def classify(issue_type: str | None, description: str, suggested_priority: str | None = None):
    """Return (issue_type, priority, assigned_team)."""
    text = (description or "").lower()

    it = _normalize_type(issue_type)
    if it not in ISSUE_TYPES or it == "other":
        it = infer_issue_type(text) or "other"

    suggested = (suggested_priority or "").strip().lower()
    if CRITICAL.search(text):
        priority = "critical"
    else:
        if HIGH.search(text):
            keyword_priority = "high"
        elif LOW.search(text):
            keyword_priority = "low"
        else:
            keyword_priority = "medium"

        if suggested in PRIORITIES:
            priority = suggested
            if keyword_priority == "high" and _RANK[suggested] < _RANK["high"]:
                priority = "high"
        else:
            priority = keyword_priority

    return it, priority, TEAM_BY_ISSUE[it]
