"""Stage 4: generate public tables, statistics and exports from entries/."""
import csv
import re
from collections import Counter
from datetime import date, timedelta
from urllib.parse import quote

from . import catalogs
from .common import DOCS, ENTRIES, is_web_url, load_json, save_json, taxonomy, today
from .frameworks import before_application, tactic_ids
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


def technique_lines(e):
    """'ATT&CK techniques: T1595 Active Scanning, ...' and the same for ATLAS, named from the committed catalogs."""
    out = []
    te = e.get("techniques") or {}
    for field, head in (("attack", "ATT&CK techniques"), ("atlas", "ATLAS techniques")):
        ids = te.get(field) or []
        if ids:
            names = ", ".join(f"{_md(t)} {_md(catalogs.name(field, t) or '(not in catalog)')}" for t in ids)
            out += [f"{head} ({_md(catalogs.label(field))}): {names}", ""]
    return out


EARLY = "†"  # marks a mapping whose event predates the date the referenced obligation started to apply

APPLICATION_NOTES = {
    "eu_ai_act": (
        "When the obligations apply (Art. 113, as amended by the Digital Omnibus on AI, Regulation (EU) 2026/1744): "
        "the general-purpose AI model rules in Arts. 53, 55 and 56 from 2 August 2025. The high-risk requirements "
        "in Chapter III, Sections 1 to 3, which include Art. 15, from 2 December 2027 for Annex III systems and "
        "2 August 2028 for systems covered by Annex I (Art. 6(1)); the crosswalk uses the earlier date. Art. 50 "
        "transparency and Art. 73 serious-incident reporting from 2 August 2026, although Art. 73 concerns "
        "high-risk systems whose main obligations start later. Generative systems already on the market before "
        "2 August 2026 have until 2 December 2026 to meet Art. 50(2) (Art. 111(4)). Providers of general-purpose "
        "models already on the market before 2 August 2025 have until 2 August 2027 (Art. 111(3)), and the "
        "Commission's fines for these providers apply from 2 August 2026 (Art. 101). " + EARLY + " marks an event "
        "that predates the date the obligation applied, so the mapping is illustrative only. Many entries name a "
        "product rather than a model version, so the 2027 transition is not tracked per entry."),
}


def _fw_label(e, m, t):
    """'ref (party)' for a mapping, noting when the event predates the obligation."""
    early = before_application(e, m, t)
    note = f"; illustrative, applies from {early}" if early else ""
    return f"{_md(m['ref'])} ({m['party'].replace('_', ' ')}{note})"


def tracker_md(entries):
    t = taxonomy()
    lines = [
        "# AI Cyber Misuse Tracker",
        "",
        f"{len(entries)} reviewed entries · updated {today()} · [statistics](STATS.md) · "
        "[framework crosswalk](FRAMEWORKS.md) · [CSV](entries.csv) · [JSON](entries.json) · "
        "[schema](../schema/entry.schema.json)",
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
        if e.get("frameworks"):
            lines +=["Frameworks: " + "; ".join(_fw_label(e, m, t) for m in e["frameworks"])
                      + " · [crosswalk](FRAMEWORKS.md)", ""]
        tids = tactic_ids(e)
        if tids:
            lines += ["ATT&CK tactics: " + ", ".join(tids), ""]
        lines += technique_lines(e)
        if e.get("related"):
            lines += ["Related (overlapping events): " + "; ".join(f"{_md(r['id'])} ({_md(r['note'])})"
                                                                  for r in e["related"]), ""]
        lines += ["Sources: " + ", ".join(_link(s.get("publisher") or s["url"], s["url"]) for s in e["sources"]), ""]
    return "\n".join(lines) + "\n"


CLUSTER_DAYS, CLUSTER_MIN = 7, 4
NO_CLUSTER = {"unknown", "not_applicable", "none_or_unclear", "other"}  # placeholders, not findings


def _fmt_day(d):
    return f"{d.day} {d.strftime('%b')} {d.year}"


def clusters(entries, get):
    """Values for which most entries were reported within one CLUSTER_DAYS window.

    Returns (value, in_window, total, first_day, last_day) for each value whose busiest window holds at least
    CLUSTER_MIN entries and at least half of the value's entries, so a reader can tell one run of related reports
    from a trend."""
    days = {}
    for e in entries:
        try:
            d = date.fromisoformat(((e.get("dates") or {}).get("reported") or "")[:10])
        except ValueError:
            continue
        for v in get(e):
            if v and v not in NO_CLUSTER:
                days.setdefault(v, []).append(d)
    found = []
    for v, ds in days.items():
        ds.sort()
        best = (0, None, None)
        for i, start in enumerate(ds):
            window = [d for d in ds[i:] if d - start < timedelta(days=CLUSTER_DAYS)]
            if len(window) > best[0]:
                best = (len(window), window[0], window[-1])
        n, first, last = best
        if n >= CLUSTER_MIN and 2 * n >= len(ds):
            found.append((v, n, len(ds), first, last))
    return sorted(found, key=lambda x: (-x[1], x[0]))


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
    linked = sum(1 for e in entries if e.get("related"))
    lines = ["# Tracker statistics", "", f"{len(entries)} entries · updated {today()}", "",
             f"Counts are per entry, and each entry covers one report. {linked} entries are linked to others whose "
             "reports cover overlapping events (see each entry's Related line in [TRACKER.md](TRACKER.md)), so the "
             "number of distinct campaigns is lower than the number of entries.", "",
             "Counts reflect what was reported and reviewed, not how often AI misuse happens. Reports and policy "
             "responses cluster around major disclosures, so a large count can come from a single busy week; where "
             "most of a value's entries were reported within one week, a note under the table says so.", ""]
    years = Counter(((e.get("dates") or {}).get("reported") or "unknown")[:4] for e in entries)
    lines += ["## Entries by year reported", "", "| Year | Entries |", "|---|---|"]
    lines += [f"| {y} | {n} |" for y, n in sorted(years.items())] + [""]
    for title, get, vocab in sections:
        c = Counter(v for e in entries for v in get(e) if v)
        lines += [f"## {title}", "", "| Value | Entries | Meaning |", "|---|---|---|"]
        for k, n in c.most_common():
            lines.append(f"| {k.replace('_', ' ')} | {n} | {t[vocab].get(k, '')} |")
        lines.append("")
        for v, n, total, first, last in clusters(entries, get):
            lines += [f"Cluster: {n} of the {total} {v.replace('_', ' ')} entries were reported between "
                      f"{_fmt_day(first)} and {_fmt_day(last)}.", ""]
    return "\n".join(lines)


def frameworks_md(entries):
    """Crosswalk: which framework practices and obligations the tracked events bear on, and ATT&CK tactic coverage."""
    t = taxonomy()
    mapped = [e for e in entries if e.get("frameworks")]
    lines = [
        "# Framework crosswalk",
        "",
        f"{len(mapped)} of {len(entries)} entries mapped · updated {today()} · [tracker](TRACKER.md) · [statistics](STATS.md)",
        "",
        "Each mapping is the maintainer's reading of which AI governance practice or obligation an event bears on, "
        "and for whom. It shows what the event tests or illustrates. It is not a finding that any organization "
        "breached a framework or law. Framework titles are paraphrased; ISO/IEC 42001 is mapped at control-objective "
        "level only, because its text is copyrighted. EU AI Act references are to Regulation (EU) 2024/1689 as amended by Regulation (EU) 2026/1744 "
        "(Digital Omnibus on AI).",
        "",
        "Parties: " + "; ".join(f"**{k.replace('_', ' ')}**: {v}" for k, v in t["framework_party"].items()) + ".",
        "",
    ]
    for fw, about in t["frameworks"].items():
        rows = []
        for ref, desc in t[fw].items():
            hits = [(e, m) for e in mapped for m in e["frameworks"] if m["framework"] == fw and m["ref"] == ref]
            if hits:
                ids = ", ".join(sorted({e["id"] + (f" {EARLY}" if before_application(e, m, t) else "")
                                        for e, m in hits}))
                parties = ", ".join(sorted({m["party"].replace("_", " ") for _, m in hits}))
                rows.append(f"| {_md(ref)} | {_md(desc)} | {len({e['id'] for e, _ in hits})} | {parties} | {ids} |")
        lines += [f"## {_md(about)}", ""]
        if fw in APPLICATION_NOTES:
            lines += [APPLICATION_NOTES[fw], ""]
        if rows:
            lines += ["| Ref | Practice or obligation | Entries | Parties | Entry IDs |", "|---|---|---|---|---|"] + rows
        else:
            lines.append("No entries mapped yet.")
        lines.append("")
    tac = Counter(x for e in entries for x in tactic_ids(e))
    names = {v.split()[-1]: k for k, v in t["tactics"].items() if v.startswith("ATT&CK ")}
    lines += ["## MITRE ATT&CK tactics", "",
              "Derived from each entry's tactics. Technique ids are recorded only where the source names them.", "",
              "| Tactic id | Tactic | Entries |", "|---|---|---|"]
    lines += [f"| {tid} | {names.get(tid, '').replace('-', ' ')} | {n} |" for tid, n in tac.most_common()]
    lines += ["", "## Mappings by entry", "",
              f"{EARLY} The event predates the date the obligation started to apply; the mapping is illustrative.", "",
              "| ID | Entry | Ref | Party | Rationale |", "|---|---|---|---|---|"]
    for e in mapped:
        for m in e["frameworks"]:
            ref = _md(m["ref"]) + (f" {EARLY}" if before_application(e, m, t) else "")
            lines.append(f"| {_md(e['id'])} | {_md(e['title'])} | {ref} | {m['party'].replace('_', ' ')} | "
                         f"{_md(m['rationale'])} |")
    return "\n".join(lines) + "\n"


def run():
    entries = load_entries()
    t = taxonomy()
    write_schema_file()
    (DOCS / "TRACKER.md").write_text(tracker_md(entries), encoding="utf-8")
    (DOCS / "STATS.md").write_text(stats_md(entries), encoding="utf-8")
    (DOCS / "FRAMEWORKS.md").write_text(frameworks_md(entries), encoding="utf-8")
    save_json(DOCS / "entries.json", entries)
    cols = ["id", "reported", "title", "scope", "capability_domain", "actor_type", "actor_name", "country", "ai_roles", "autonomy",
            "access_mode", "providers", "tactics", "attack_tactic_ids", "attack", "atlas", "outcome", "severity", "uplift",
            "novelty", "verification", "admiralty", "governance_hooks", "frameworks", "source_url", "related"]
    with open(DOCS / "entries.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for e in entries:
            a, ai, te = e.get("actor") or {}, e.get("ai") or {}, e.get("techniques") or {}
            w.writerow([e["id"], (e.get("dates") or {}).get("reported"), e["title"], e.get("scope"),
                        ";".join(e.get("capability_domain", [])), a.get("type"),
                        a.get("name_as_reported"), a.get("attributed_country"), ";".join(ai.get("roles", [])),
                        ai.get("autonomy"), ai.get("access_mode"), ";".join(ai.get("providers", [])),
                        ";".join(te.get("tactics", [])), ";".join(tactic_ids(e)),
                        ";".join(te.get("attack", [])), ";".join(te.get("atlas", [])),
                        (e.get("impact") or {}).get("outcome"), (e.get("impact") or {}).get("severity"),
                        (e.get("assessment") or {}).get("uplift"), (e.get("assessment") or {}).get("novelty"),
                        (e.get("evidence") or {}).get("verification"), (e.get("evidence") or {}).get("admiralty"),
                        ";".join(e.get("governance_hooks", [])),
                        ";".join(f"{m['ref']} ({m['party']}" + (f"; applies from {d}" if (d := before_application(e, m, t))
                                                                  else "") + ")" for m in e.get("frameworks", [])),
                        e["sources"][0]["url"], ";".join(r["id"] for r in e.get("related") or [])])
    print(f"Render: {len(entries)} entries -> docs/TRACKER.md, docs/STATS.md, docs/FRAMEWORKS.md, docs/entries.csv, "
          "docs/entries.json")
    return len(entries)
