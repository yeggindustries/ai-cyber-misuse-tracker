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
TEXT_FIELDS = ["title", "summary", "governance_notes", ("assessment", "uplift_rationale"), "defensive_takeaways"]


def _texts(entry):
    for f in TEXT_FIELDS:
        if isinstance(f, tuple):
            v = (entry.get(f[0]) or {}).get(f[1])
            name = ".".join(f)
        else:
            v, name = entry.get(f), f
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
    if entry.get("contains_operational_detail"):
        hits.append("model flagged: an accurate summary may need technique-level detail; rewrite at policy level")
    words = len((entry.get("summary") or "").split())
    if words > 160:
        hits.append(f"summary is {words} words; keep it under 120 so it stays at policy level")
    return hits
