"""Framework mappings: the local model drafts them for approved entries, a human reviews, then they are applied.

A mapping says which practice or obligation in an AI governance framework an event bears on, and for whom.
It is the maintainer's reading, not a finding that anyone breached the framework.

    python -m tracker map [ID ...] [--all] [--redo]   draft mappings into data/mappings/ (git-ignored)
    python -m tracker map --sheet                     rebuild data/mappings/REVIEW.md from the drafts
    python -m tracker map --apply ID [...]            write reviewed drafts into entries/
"""
import copy
import json
import re

from .common import DATA, ENTRIES, MODEL, load_json, now, save_json, taxonomy
from .lint import lint
from .schema import (FRAMEWORK_MAX, RATIONALE_MAX, art55_problems, framework_item_schema, party_fits, validate,
                     validate_frameworks)

MAPPINGS = DATA / "mappings"
TA_ID = re.compile(r"\bTA\d{4}\b", re.ASCII)


def ref_index(t=None):
    """ref -> framework. References are unique across frameworks, so the model only has to pick a ref."""
    t = t or taxonomy()
    idx = {}
    for fw in t["frameworks"]:
        for ref in t[fw]:
            assert ref not in idx, f"reference {ref} appears in two frameworks"
            idx[ref] = fw
    return idx


def tactic_ids(entry, t=None):
    """ATT&CK tactic ids for an entry's tactics, read from the taxonomy definitions (non-ATT&CK tactics are skipped)."""
    t = t or taxonomy()
    out = []
    for tac in (entry.get("techniques") or {}).get("tactics", []):
        m = TA_ID.search(t["tactics"].get(tac, ""))
        if m and m.group(0) not in out:
            out.append(m.group(0))
    return out


def event_date(entry):
    """The latest known date of the event (activity end, else reported, else activity start) as YYYY-MM-DD.
    A partial date is read as the end of its month or year, so an event is never called early by mistake."""
    d = entry.get("dates") or {}
    raw = d.get("activity_end") or d.get("reported") or d.get("activity_start")
    if not isinstance(raw, str) or not re.fullmatch(r"\d{4}(-\d{2}(-\d{2})?)?", raw):
        return None
    return raw + {4: "-12-31", 7: "-31", 10: ""}[len(raw)]


def before_application(entry, m, t=None):
    """The date the referenced obligation started to apply, if the event predates it; otherwise None.
    Such a mapping is illustrative only: the obligation did not yet apply when the event happened."""
    t = t or taxonomy()
    start = (t.get("framework_applies_from") or {}).get(m.get("framework"), {}).get(m.get("ref"))
    when = event_date(entry)
    return start if start and when and when < start else None


def _entry_files():
    return {p.stem: p for p in sorted(ENTRIES.rglob("ACMT-*.json"))}


# ---------------------------------------------------------------- drafting

SYSTEM = """You map entries in the AI Cyber Misuse Tracker to AI governance frameworks, for a governance,
risk and compliance (GRC) audience. Each entry describes a reviewed public report: AI used in offensive cyber
or influence activity, an attack on an AI system, an evaluation of offensive AI capability, or a policy response.

A mapping names one framework reference, the party it applies to, and one sentence on what the event shows
about that practice or obligation. A mapping is NOT a finding that anyone breached a framework; write the
rationale as "shows", "tests", "illustrates" or "is an example of", never "violated" or "failed to comply".

PARTIES (choose carefully; most mistakes come from the wrong party)
  ai_provider       the developer or provider of the AI model, service or AI attack tool that was used, tested
                    or attacked (for example an AI lab whose model was misused, or the developer of an AI
                    penetration-testing framework)
  ai_deployer       an organization that runs an AI system or agent in its OWN environment and was affected
                    through it (for example a company whose AI agent was hijacked)
  defender          an organization attacked BY someone using AI; it did not deploy the AI. Defenders map ONLY
                    to nist_csf_2. Never give a defender an AI framework reference.
  public_authority  a government, regulator or standards body, for what a policy or advisory itself sets out

WHICH FRAMEWORKS FIT WHICH ENTRY
- AI-enabled offense (attackers used AI against victims):
    ai_provider: NIST AI 600-1 "2.9 Information Security" (or "2.8 Information Integrity" for influence
      operations). If the provider detected the misuse, banned accounts or published a report: MANAGE 4.1 or
      MANAGE 4.3. If its safeguards were evaded: MEASURE 2.7. Only when a named frontier general-purpose model
      provider is involved: EU AI Act Art. 55(1)(b) (systemic risk mitigation) or Art. 55(1)(c) (serious incidents).
    defender: one to three NIST CSF categories the event tests, such as PR.PS (patching), PR.AA (access),
      DE.CM (monitoring), RS.MA or RS.CO (incident response and reporting), ID.RA (risk assessment).
- Attack on an AI system: ai_deployer: GOVERN 6, MANAGE 3, MEASURE 2.7, ISO A.6 or A.10. ai_provider: MEASURE 2.7,
  EU AI Act Art. 15 only if the system is high-risk.
- Capability evaluation: ai_provider: MEASURE 2.6, MEASURE 2.7, MAP 3; EU AI Act Art. 55(1)(a) for frontier
  general-purpose models; NIST AI 600-1 2.9.
- Policy response: public_authority for what the policy sets out (it may use NIST CSF categories when it directs
  defenders, or AI framework references when it directs AI providers or deployers).
- ISO/IEC 42001 applies only to organizations running an AI management system (providers or deployers).
- EU AI Act Art. 15 and Art. 73 apply only to high-risk AI systems; use them rarely.
- EU AI Act Art. 55 applies only to models on the market: use it only when ai.release_status is "released" or
  "limited_preview" (or for a policy response that it can be compared with). Never use it when release_status
  is "internal", "unknown" or missing.

RULES
- Give 2 to 6 mappings; fewer is better than weak ones. Use only facts in the entry.
- Keep each rationale under 240 characters, at policy level, with no technique details.

REFERENCES (use these exactly)
{refs}
"""


def _refs_block(t):
    lines = []
    for fw, about in t["frameworks"].items():
        lines.append(f"{fw}: {about}")
        lines += [f"  - {ref}: {desc}" for ref, desc in t[fw].items()]
    return "\n".join(lines)


def _model_schema(t):
    item = copy.deepcopy(framework_item_schema(t))
    item["properties"].pop("framework")
    item["required"] = ["ref", "party", "rationale"]
    for p in item["properties"].values():
        p.pop("description", None)
        p.pop("maxLength", None)
    return {"type": "object", "additionalProperties": False, "required": ["frameworks"],
            "properties": {"frameworks": {"type": "array", "items": item}}}


def _entry_brief(e):
    keep = {k: e.get(k) for k in ("id", "title", "summary", "scope", "capability_domain", "governance_hooks",
                                   "governance_notes", "provider_response")}
    keep["ai"] = {k: (e.get("ai") or {}).get(k)
                  for k in ("providers", "models", "access_mode", "roles", "autonomy", "release_status")}
    keep["safeguards"] = e.get("safeguards")
    keep["actor_type"] = (e.get("actor") or {}).get("type")
    keep["impact"] = e.get("impact")
    keep["targets_sectors"] = (e.get("targets") or {}).get("sectors")
    return json.dumps(keep, ensure_ascii=False, indent=1)


def clean(items, t=None):
    """Model output -> valid mappings: add the framework, drop unknown refs and duplicates, trim rationales."""
    t = t or taxonomy()
    idx, out, seen = ref_index(t), [], set()
    for m in items or []:
        if not isinstance(m, dict):
            continue
        ref, party = m.get("ref"), m.get("party")
        why = re.sub(r"\s+", " ", str(m.get("rationale") or "")).strip()
        if ref not in idx or party not in t["framework_party"] or len(why) < 15 or (ref, party) in seen:
            continue
        if not party_fits(idx[ref], party):
            continue
        if len(why) > RATIONALE_MAX:
            why = why[:RATIONALE_MAX - 1].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"
        seen.add((ref, party))
        out.append({"framework": idx[ref], "ref": ref, "party": party, "rationale": why})
    order = list(t["frameworks"])
    out.sort(key=lambda m: (order.index(m["framework"]), list(t[m["framework"]]).index(m["ref"])))
    return out[:FRAMEWORK_MAX]


def draft(ids=None, redo=False, verbose=True):
    from .classify import ollama_chat, unload_model
    t = taxonomy()
    files = _entry_files()
    todo = [i for i in (ids or files) if i in files]
    unknown = [i for i in (ids or []) if i not in files]
    if unknown:
        print("  unknown entry id(s): " + ", ".join(unknown))
    system = SYSTEM.format(refs=_refs_block(t))
    schema = _model_schema(t)
    done = 0
    try:
        for i in todo:
            e = load_json(files[i])
            out_path = MAPPINGS / f"{i}.json"
            if not redo and (out_path.exists() or e.get("frameworks")):
                continue
            raw, _ = ollama_chat([{"role": "system", "content": system},
                                  {"role": "user", "content": "Map this entry:\n" + _entry_brief(e)}], schema)
            try:
                items = json.loads(raw).get("frameworks", [])
            except (json.JSONDecodeError, AttributeError):
                items = []
            maps = clean(items, t)
            probs = validate_frameworks(maps, t) + lint({"frameworks": maps}) + art55_problems({**e, "frameworks": maps})
            save_json(out_path, {"id": i, "title": e["title"], "drafted_by": f"ollama:{MODEL}", "drafted_at": now(),
                                 "frameworks": maps, "_checks": probs, "_dropped": max(0, len(items) - len(maps))})
            done += 1
            if verbose:
                print(f"  {i}: {len(maps)} mapping(s)" + (f", {len(probs)} problem(s)" if probs else ""))
    finally:
        unload_model()
    write_sheet()
    return done


# ---------------------------------------------------------------- review and apply

def write_sheet():
    """A Markdown review sheet of every pending draft (data/mappings/REVIEW.md, never published)."""
    t = taxonomy()
    drafts = sorted(MAPPINGS.glob("ACMT-*.json"))
    lines = ["# Framework mappings to review", "",
             f"{len(drafts)} draft(s). Edit the JSON files beside this sheet (data/mappings/ID.json), then apply with",
             "`python -m tracker map --apply ID ...`. A mapping is the maintainer's reading of what an event tests,",
             "not a finding that anyone breached a framework.", ""]
    for p in drafts:
        d = load_json(p)
        lines += [f"## {d['id']}: {d.get('title', '')}", ""]
        if d.get("_checks"):
            lines += ["Problems: " + "; ".join(d["_checks"]), ""]
        if d.get("_edits"):
            lines += ["Changed before review: " + "; ".join(d["_edits"]) + ".", ""]
        if not d.get("frameworks"):
            lines += ["(no mappings drafted)", ""]
            continue
        lines += ["| Framework | Ref | Party | Rationale |", "|---|---|---|---|"]
        for m in d["frameworks"]:
            title = t[m["framework"]].get(m["ref"], "")
            lines.append(f"| {m['framework']} | **{m['ref']}** ({title[:70]}) | {m['party']} | {m['rationale']} |")
        lines.append("")
    MAPPINGS.mkdir(parents=True, exist_ok=True)
    (MAPPINGS / "REVIEW.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return MAPPINGS / "REVIEW.md"


def _with_frameworks(entry, maps):
    """Return the entry with frameworks placed after governance_notes (key order kept for clean diffs)."""
    out = {}
    for k, v in entry.items():
        if k == "frameworks":
            continue
        out[k] = v
        if k == "governance_notes":
            out["frameworks"] = maps
    if "frameworks" not in out:
        out["frameworks"] = maps
    return out


def apply(ids, verbose=True):
    """Write reviewed drafts into their entries. Refuses any draft with schema or lint problems."""
    files, applied = _entry_files(), []
    for i in ids:
        dp = MAPPINGS / f"{i}.json"
        if i not in files or not dp.exists():
            print(f"  {i}: no entry or no draft; skipped")
            continue
        d = load_json(dp)
        maps = clean(d.get("frameworks"))
        if len(maps) != len(d.get("frameworks") or []):
            print(f"  {i}: some mappings have unknown refs, parties or empty rationales; fix the draft first")
            continue
        e = _with_frameworks(load_json(files[i]), maps)
        probs = validate(e, full=True) + lint(e)
        if probs:
            print(f"  {i}: not applied: " + "; ".join(probs))
            continue
        rv = dict(e.get("review") or {})
        rv["frameworks_drafted_by"] = d.get("drafted_by", "unknown")
        rv["frameworks_reviewed_at"] = now()
        e["review"] = rv
        save_json(files[i], e)
        dp.unlink()
        applied.append(i)
        if verbose:
            print(f"  {i}: {len(maps)} mapping(s) applied")
    write_sheet()
    return applied
