"""Stage 4: generate public tables, statistics and exports from entries/."""
import csv
import re
from collections import Counter
from urllib.parse import quote

from .common import DOCS, ENTRIES, is_web_url, load_json, save_json, taxonomy, today
from .schema import write_schema_file

# Entry text is drafted by a model from untrusted pages, so it is published as inert text: no links,
# images, HTML, maths, headings, lists or table breaks of its own. Backslash escapes render as the plain character.
_MD_SPECIAL = re.compile(r"([\\`*_{}\[\]()<>#!|~&$])")  # '$' too: GitHub renders $...$ as maths
_HIDDEN = re.compile(r"[­؜᠎​-‏‪-‮⁠-⁤⁦-⁯﻿]")  # bidi/zero-width
_URL_SAFE = ":/?#[]@!$&'*+,;=%~-._"  # everything else, including ( ) < > and spaces, is percent-encoded


def load_entries():
    out = [load_json(p) for p in sorted(ENTRIES.rglob("ACMT-*.json"))]
    return sorted(out, key=lambda e: ((e.get("dates") or {}).get("reported") or "", e["id"]), reverse=True)


def _md(s):
    """Escape text so Markdown shows it literally, on one line."""
    s = _HIDDEN.sub("", str(s or ""))  # invisible characters could reorder or hide published text
    s = re.sub(r"\s+", " ", s).strip()
    s = _MD_SPECIAL.sub(r"\\\1", s)
    s = re.sub(r"^([-+=])", r"\\\1", s)         # a leading '-', '+' or '=' would start a list or heading
    return re.sub(r"^(\d+)([.)])", r"\1\\\2", s)  # '2026. ...' would start a numbered list


def _link(text, url):
    """A Markdown link with an encoded destination, or plain text when the URL is not a plain http(s) link."""
    if not is_web_url(url):
        return _md(text)
    return f"[{_md(text)}]({quote(url, safe=_URL_SAFE)})"


def tracker_md(entries):
    lines = [
        "# AI Cyber Misuse Tracker",
        "",
        f"{len(entries)} reviewed entries · updated {today()} · [statistics](STATS.md) · "
        "[CSV](entries.csv) · [JSON](entries.json) · [schema](../schema/entry.schema.json)",
        "",
        "Every entry was drafted from a public source and checked by a human reviewer. Summaries are written "
        "at policy level and deliberately leave out technique details.",
        "",
        "| ID | Reported | Entry | Scope | Domain | Actor | AI role | Autonomy | Severity | Evidence |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for e in entries:
        lines.append("| {id} | {rep} | {entry} | {scope} | {dom} | {actor} | {roles} | {auto} | {sev} | {ev} |".format(
            id=_md(e["id"]), rep=_md((e.get("dates") or {}).get("reported")), entry=_link(e["title"], e["sources"][0]["url"]),
            scope=e.get("scope", "").replace("_", " "),
            dom=", ".join(x.replace("_", " ") for x in e.get("capability_domain", [])),
            actor=_md((e.get("actor") or {}).get("type", "").replace("_", " ")),
            roles=", ".join(r.replace("_", " ") for r in (e.get("ai") or {}).get("roles", [])),
            auto=(e.get("ai") or {}).get("autonomy", "").replace("_", " "),
            sev=(e.get("impact") or {}).get("severity", ""),
            ev=f"{(e.get('evidence') or {}).get('admiralty', '')} {(e.get('evidence') or {}).get('verification', '').replace('_', ' ')}"))
    lines += ["", "## Entry details", ""]
    for e in entries:
        lines += [f"### {e['id']}: {_md(e['title'])}", "", _md(e.get("summary")), ""]
        if e.get("defensive_takeaways"):
            lines += ["Defensive takeaways: " + "; ".join(_md(x) for x in e["defensive_takeaways"]), ""]
        if e.get("governance_notes"):
            lines += ["Governance: " + _md(e["governance_notes"]), ""]
        lines += ["Sources: " + ", ".join(_link(s.get("publisher") or s["url"], s["url"]) for s in e["sources"]), ""]
    return "\n".join(lines) + "\n"


def stats_md(entries):
    t = taxonomy()
    sections = [
        ("Scope", lambda e: [e.get("scope")], "scope"),
        ("Capability domain", lambda e: e.get("capability_domain", []), "capability_domain"),
        ("Actor type", lambda e: [(e.get("actor") or {}).get("type")], "actor_type"),
        ("AI role", lambda e: (e.get("ai") or {}).get("roles", []), "ai_role"),
        ("Autonomy", lambda e: [(e.get("ai") or {}).get("autonomy")], "autonomy"),
        ("Model access", lambda e: [(e.get("ai") or {}).get("access_mode")], "access_mode"),
        ("Tactics", lambda e: (e.get("techniques") or {}).get("tactics", []), "tactics"),
        ("Safeguard outcome", lambda e: [(e.get("safeguards") or {}).get("outcome")], "safeguard_outcome"),
        ("Provider response", lambda e: e.get("provider_response", []), "provider_response"),
        ("Uplift", lambda e: [(e.get("assessment") or {}).get("uplift")], "uplift"),
        ("Governance hooks", lambda e: e.get("governance_hooks", []), "governance_hooks"),
    ]
    lines = ["# Tracker statistics", "", f"{len(entries)} entries · updated {today()}", ""]
    years = Counter(((e.get("dates") or {}).get("reported") or "unknown")[:4] for e in entries)
    lines += ["## Entries by year reported", "", "| Year | Entries |", "|---|---|"]
    lines += [f"| {y} | {n} |" for y, n in sorted(years.items())] + [""]
    for title, get, vocab in sections:
        c = Counter(v for e in entries for v in get(e) if v)
        lines += [f"## {title}", "", "| Value | Entries | Meaning |", "|---|---|---|"]
        for k, n in c.most_common():
            lines.append(f"| {k.replace('_', ' ')} | {n} | {t[vocab].get(k, '')} |")
        lines.append("")
    return "\n".join(lines)


def run():
    entries = load_entries()
    write_schema_file()
    (DOCS / "TRACKER.md").write_text(tracker_md(entries), encoding="utf-8")
    (DOCS / "STATS.md").write_text(stats_md(entries), encoding="utf-8")
    save_json(DOCS / "entries.json", entries)
    cols = ["id", "reported", "title", "scope", "capability_domain", "actor_type", "actor_name", "country", "ai_roles", "autonomy",
            "access_mode", "providers", "tactics", "attack", "atlas", "outcome", "severity", "uplift", "novelty",
            "verification", "admiralty", "governance_hooks", "source_url"]
    with open(DOCS / "entries.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for e in entries:
            a, ai, te = e.get("actor") or {}, e.get("ai") or {}, e.get("techniques") or {}
            w.writerow([e["id"], (e.get("dates") or {}).get("reported"), e["title"], e.get("scope"),
                        ";".join(e.get("capability_domain", [])), a.get("type"),
                        a.get("name_as_reported"), a.get("attributed_country"), ";".join(ai.get("roles", [])),
                        ai.get("autonomy"), ai.get("access_mode"), ";".join(ai.get("providers", [])),
                        ";".join(te.get("tactics", [])), ";".join(te.get("attack", [])), ";".join(te.get("atlas", [])),
                        (e.get("impact") or {}).get("outcome"), (e.get("impact") or {}).get("severity"),
                        (e.get("assessment") or {}).get("uplift"), (e.get("assessment") or {}).get("novelty"),
                        (e.get("evidence") or {}).get("verification"), (e.get("evidence") or {}).get("admiralty"),
                        ";".join(e.get("governance_hooks", [])), e["sources"][0]["url"]])
    print(f"Render: {len(entries)} entries -> docs/TRACKER.md, docs/STATS.md, docs/entries.csv, docs/entries.json")
    return len(entries)
