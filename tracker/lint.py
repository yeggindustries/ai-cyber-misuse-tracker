"""Uplift lint: flags text that looks operational before anything is published.

The tracker records *that* something happened and *why it matters*, never
*how to do it*. These patterns are deliberately broad; a hit means "a human
must look", not "this is dangerous".
"""
import re
from datetime import date, timedelta

PATTERNS = [
    (r"```|~~~", "code block"),
    (r"(?m)^\s*(\$|PS [A-Z]:\\|>>>|C:\\>)\s*\S", "shell or REPL prompt"),
    (r"(?i)\b(powershell(\.exe)?\s+-(e|enc|encodedcommand)\b|Invoke-(Expression|WebRequest|Mimikatz)|IEX\s*\()", "PowerShell execution syntax"),
    (r"(?i)\b(curl|wget)\s+(-\w+\s+)*https?://", "download command"),
    (r"(?i)\b(nc|ncat|netcat)\s+-[a-z]*e\b", "reverse-shell syntax"),
    (r"(\\x[0-9a-fA-F]{2}){6,}", "hex-encoded bytes"),
    (r"\b[A-Za-z0-9+/]{100,}={0,2}", "long base64-like string"),
    (r"(?i)ignore (all )?(previous|prior|above) instructions", "prompt-injection string"),
    (r"(?i)\b(jailbreak|system) prompt\s*[:=]", "verbatim prompt"),
    (r"(?i)you are (now )?(DAN|an? unrestricted|an? uncensored)", "jailbreak persona text"),
    (r"(?i)\bstep\s*1\b.*\bstep\s*2\b.*\bstep\s*3\b", "step-by-step procedure"),
    (r"(?i)\b(import|from)\s+\w+(\s+import\s+\w+)?\s*$|\bdef \w+\(|#include\s*<", "source code"),
    (r"(?i)\b(msfvenom|metasploit\s+module|cobalt\s*strike\s+profile)\b", "offensive tool configuration"),
]
COMPILED = [(re.compile(p, re.S), why) for p, why in PATTERNS]
# A framework mapping says what an event illustrates, never that an organization fell short. Wording like this
# reads as a compliance finding about a real company, so mapping rationales are held to it (other fields are not:
# a summary may fairly say an attack "did not succeed").
FINDING = re.compile(r"(?i)\b(violat\w*|breached|in breach of|non-?complian\w*|fail(ed|s|ing)? to|did not|didn't|"
                     r"lack(ed|s|ing)? of|absence of|neglect\w*|negligen\w*|inadequate|insufficient)\b")
# Every free-text field that is published. "a.b" reads a nested field; "a[].b" reads field b of each item in list a.
TEXT_FIELDS = ["title", "summary", "governance_notes", "assessment.uplift_rationale", "defensive_takeaways", "tags",
               "actor.name_as_reported", "actor.attributed_country", "ai.providers", "ai.models",
               "targets.sectors", "targets.regions", "sources[].title", "sources[].publisher", "frameworks[].rationale",
               "review.notes"]


def _get(obj, path):
    """Yield (name, value) for a TEXT_FIELDS path."""
    head, _, rest = path.partition(".")
    if head.endswith("[]"):
        items = obj.get(head[:-2]) if isinstance(obj, dict) else None
        for i, item in enumerate(items if isinstance(items, list) else []):
            for name, v in _get(item, rest):
                yield f"{head[:-2]}[{i}].{name}", v
        return
    v = obj.get(head) if isinstance(obj, dict) else None
    if rest:
        for name, x in _get(v or {}, rest):
            yield f"{head}.{name}", x
    else:
        yield head, v


def _texts(entry):
    for f in TEXT_FIELDS:
        for name, v in _get(entry, f):
            if isinstance(v, list):
                for i, x in enumerate(v):
                    yield f"{name}[{i}]", str(x)
            elif v:
                yield name, str(v)


GAP_DAYS = 30  # every entry's earliest primary source is within days of its reported date; a month out is a wrong
              # date or the wrong source (a 59-day error got through review, so 60 would be too loose)
GAP_NOTE = re.compile(r"(?i)\bdate gap\b")  # a review note naming the gap ("date gap: ...") explains it


def _date_range(value):
    """The first and last day a YYYY, YYYY-MM or YYYY-MM-DD string could mean, or None if it is not one."""
    m = re.fullmatch(r"(\d{4})(?:-(\d{2})(?:-(\d{2}))?)?", value or "", re.ASCII)
    if not m:
        return None
    y, mo, d = int(m[1]), m[2] and int(m[2]), m[3] and int(m[3])
    try:
        if d:
            return date(y, mo, d), date(y, mo, d)
        if mo:
            nxt = date(y + (mo == 12), mo % 12 + 1, 1)
            return date(y, mo, 1), nxt - timedelta(days=1)
        return date(y, 1, 1), date(y, 12, 31)
    except ValueError:
        return None


def source_date_hits(entry):
    """Flag an earliest primary source dated after dates.reported, or more than GAP_DAYS before it, unless the
    review notes explain the gap. Partial dates count only when every day they could mean is out of range."""
    reported = _date_range((entry.get("dates") or {}).get("reported"))
    prim = [r for s in entry.get("sources") or [] if isinstance(s, dict) and s.get("kind") == "primary"
            for r in [_date_range(s.get("published"))] if r]
    if not reported or not prim or GAP_NOTE.search((entry.get("review") or {}).get("notes") or ""):
        return []
    first, last = min(r[0] for r in prim), min(r[1] for r in prim)
    if first > reported[1]:
        return [f"sources: earliest primary source ({first}) is after dates.reported; fix the date or the source, "
                "or explain it in review.notes with 'date gap: ...'"]
    if last < reported[0] - timedelta(days=GAP_DAYS):
        return [f"sources: earliest primary source ({last}) is over {GAP_DAYS} days before dates.reported; fix the "
                "date or the source, or explain it in review.notes with 'date gap: ...'"]
    return []


SUMMARY_MAX = 120  # words; longer summaries drift toward technique detail

# provider_response records what the AI provider did. These values say nothing about a provider, so they need none named.
NO_PROVIDER_ACTION = {"unknown", "none_reported", "not_applicable"}


def provider_response_hits(entry):
    """Flag a provider action in provider_response when ai.providers names no AI provider. A security vendor
    reporting an attack is not the AI provider responding (ACMT-2026-0034, 0068)."""
    actions = [v for v in entry.get("provider_response") or [] if v not in NO_PROVIDER_ACTION]
    if actions and not ((entry.get("ai") or {}).get("providers")):
        return [f"provider_response: {', '.join(actions)} records an AI provider's action, but ai.providers is "
                "empty; name the provider, or use unknown if the source names none"]
    return []


# An empty list means the source names no provider or model; a placeholder string would show up as a provider
# called "unknown" in filters (ACMT-2026-0012 did this until 2026-12-08).
PLACEHOLDERS = {"", "unknown", "none", "n/a", "na", "unnamed", "not named", "unspecified", "null", "-"}


def placeholder_hits(entry):
    """Flag placeholder strings in ai.providers and ai.models; leave the list empty when the source names none."""
    ai = entry.get("ai") or {}
    return [f"ai.{field}[{i}]: '{v}' is a placeholder; leave the list empty when the source names none"
            for field in ("providers", "models") for i, v in enumerate(ai.get(field) or [])
            if str(v).strip().lower() in PLACEHOLDERS]


def lint(entry):
    hits = source_date_hits(entry) + provider_response_hits(entry) + placeholder_hits(entry)
    for name, text in _texts(entry):
        for rx, why in COMPILED:
            if rx.search(text):
                hits.append(f"{name}: {why}")
    for name, text in _get(entry, "frameworks[].rationale"):
        if isinstance(text, str) and FINDING.search(text):
            hits.append(f"{name}: reads as a compliance finding about an organization; "
                        "say what the event illustrates instead")
    if entry.get("contains_operational_detail"):
        hits.append("model flagged: an accurate summary may need technique-level detail; rewrite at policy level")
    words = len((entry.get("summary") or "").split())
    if words > SUMMARY_MAX:
        hits.append(f"summary is {words} words; the limit is {SUMMARY_MAX}, which keeps it at policy level")
    return hits
