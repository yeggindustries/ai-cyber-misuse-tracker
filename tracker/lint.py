"""Uplift lint: flags text that looks operational before anything is published.

The tracker records *that* something happened and *why it matters*, never
*how to do it*. These patterns are deliberately broad; a hit means "a human
must look", not "this is dangerous".
"""
import re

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


def lint(entry):
    hits = []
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
    if words > 160:
        hits.append(f"summary is {words} words; keep it under 120 so it stays at policy level")
    return hits
