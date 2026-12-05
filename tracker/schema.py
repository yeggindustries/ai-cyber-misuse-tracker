"""Entry schema built from taxonomy.json, plus a small validator.

The same schema constrains the local model's output (Ollama structured
outputs) and is written to schema/entry.schema.json for documentation.
"""
import copy
import re

from . import catalogs
from .common import ROOT, save_json, taxonomy

ATTACK_ID = re.compile(r"^T\d{4}(\.\d{3})?$", re.ASCII)  # use with fullmatch: ASCII digits, no trailing newline
ATLAS_ID = re.compile(r"^AML\.T\d{4}(\.\d{3})?$", re.ASCII)
DATE = re.compile(r"^\d{4}(-\d{2}(-\d{2})?)?$", re.ASCII)


def _enum(tax, name):
    return {"type": "string", "enum": list(tax[name].keys())}


def _enums(tax, name):
    return {"type": "array", "items": _enum(tax, name), "uniqueItems": True}


STR = {"type": "string"}
STRS = {"type": "array", "items": {"type": "string"}}
NULLABLE_DATE = {"type": ["string", "null"], "description": "YYYY, YYYY-MM or YYYY-MM-DD; null if unknown"}


def draft_schema():
    """What the model must return for one source document."""
    t = taxonomy()
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["relevance_reason", "relevance", "title", "summary", "scope", "capability_domain", "dates", "actor", "ai",
                     "techniques", "targets", "impact", "safeguards", "provider_response", "assessment",
                     "governance_hooks", "governance_notes", "defensive_takeaways", "tags",
                     "contains_operational_detail"],
        "properties": {
            # reason comes first so the model applies the scope test before choosing a number
            "relevance_reason": STR,
            "relevance": {"type": "number", "minimum": 0, "maximum": 1,
                          "description": "How well the document fits the tracker scope (0-1)"},
            "title": {"type": "string", "description": "Neutral, factual entry title, max 110 characters"},
            "summary": {"type": "string", "description": "60-120 words, policy level, no technique detail"},
            "scope": _enum(t, "scope"),
            "capability_domain": {**_enums(t, "capability_domain"), "minItems": 1, "maxItems": 3},
            "dates": {"type": "object", "additionalProperties": False,
                      "required": ["reported", "activity_start", "activity_end"],
                      "properties": {"reported": NULLABLE_DATE, "activity_start": NULLABLE_DATE, "activity_end": NULLABLE_DATE}},
            "actor": {"type": "object", "additionalProperties": False,
                      "required": ["type", "name_as_reported", "attributed_country", "attribution_basis"],
                      "properties": {"type": _enum(t, "actor_type"),
                                     "name_as_reported": {"type": ["string", "null"]},
                                     "attributed_country": {"type": ["string", "null"]},
                                     "attribution_basis": {"type": "string", "enum": ["stated_by_source", "none"]}}},
            "ai": {"type": "object", "additionalProperties": False,
                   "required": ["providers", "models", "access_mode", "roles", "autonomy"],
                   "properties": {"providers": STRS, "models": STRS, "access_mode": _enum(t, "access_mode"),
                                  "roles": _enums(t, "ai_role"), "autonomy": _enum(t, "autonomy")}},
            "techniques": {"type": "object", "additionalProperties": False,
                           "required": ["tactics", "attack", "atlas"],
                           "properties": {"tactics": _enums(t, "tactics"),
                                          "attack": {"type": "array", "items": {"type": "string", "pattern": ATTACK_ID.pattern}},
                                          "atlas": {"type": "array", "items": {"type": "string", "pattern": ATLAS_ID.pattern}}}},
            "targets": {"type": "object", "additionalProperties": False,
                        "required": ["sectors", "regions", "scale"],
                        "properties": {"sectors": STRS, "regions": STRS, "scale": _enum(t, "target_scale")}},
            "impact": {"type": "object", "additionalProperties": False, "required": ["outcome", "severity"],
                       "properties": {"outcome": _enum(t, "outcome"), "severity": _enum(t, "severity")}},
            "safeguards": {"type": "object", "additionalProperties": False, "required": ["bypass_category", "outcome"],
                           "properties": {"bypass_category": _enum(t, "bypass_category"),
                                          "outcome": _enum(t, "safeguard_outcome")}},
            "provider_response": _enums(t, "provider_response"),
            "assessment": {"type": "object", "additionalProperties": False,
                           "required": ["uplift", "uplift_rationale", "novelty"],
                           "properties": {"uplift": _enum(t, "uplift"), "uplift_rationale": STR,
                                          "novelty": _enum(t, "novelty")}},
            "governance_hooks": _enums(t, "governance_hooks"),
            "governance_notes": STR,
            "defensive_takeaways": {"type": "array", "items": STR, "maxItems": 4},
            "tags": {"type": "array", "items": STR, "maxItems": 8},
            "contains_operational_detail": {"type": "boolean",
                                            "description": "True if your summary would need technique-level detail to be accurate"},
        },
    }


FRAMEWORK_MAX = 8          # mappings per entry
RATIONALE_MAX = 300        # characters per mapping rationale


def framework_item_schema(t=None):
    """One framework mapping: which practice or obligation an entry bears on, for whom, and why."""
    t = t or taxonomy()
    refs = [r for fw in t["frameworks"] for r in t[fw]]
    return {"type": "object", "additionalProperties": False,
            "required": ["framework", "ref", "party", "rationale"],
            "properties": {"framework": _enum(t, "frameworks"),
                           "ref": {"type": "string", "enum": refs,
                                   "description": "A reference from the vocabulary of that framework"},
                           "party": _enum(t, "framework_party"),
                           "rationale": {"type": "string", "maxLength": RATIONALE_MAX,
                                         "description": "One sentence: what the event shows about this practice or obligation"}}}


def mapping_schema():
    """What the model returns when it drafts framework mappings for an approved entry."""
    return {"type": "object", "additionalProperties": False, "required": ["frameworks"],
            "properties": {"frameworks": {"type": "array", "items": framework_item_schema(), "maxItems": FRAMEWORK_MAX}}}


def entry_schema():
    """Full public entry = draft fields + id, sources, evidence, review."""
    s = draft_schema()
    t = taxonomy()
    props = {k: v for k, v in s["properties"].items()
             if k not in ("relevance", "relevance_reason", "contains_operational_detail")}
    props["ai"] = copy.deepcopy(props["ai"])
    props["ai"]["properties"]["release_status"] = {**_enum(t, "release_status"), "description": (
        "Whether the model was on the market when the event happened, not today: do not update it when a model "
        "later ships. Set by the maintainer, not the drafting model; an EU AI Act Art. 55 mapping needs released, "
        "or limited_preview with a note in review.notes.")}
    props["frameworks"] = {"type": "array", "items": framework_item_schema(t), "maxItems": FRAMEWORK_MAX,
                           "description": "Maintainer's mapping to AI governance frameworks: what the event tests, "
                                          "not a finding that anyone breached them"}
    props["id"] = {"type": "string", "pattern": r"^ACMT-\d{4}-\d{4}$"}
    props["sources"] = {"type": "array", "minItems": 1, "items": {
        "type": "object", "required": ["url", "publisher", "kind"],
        "properties": {"url": STR, "title": STR, "publisher": STR, "published": NULLABLE_DATE,
                       "kind": {"type": "string", "enum": ["primary", "secondary"]}}}}
    props["related"] = {"type": "array", "description": (
        "Other entries whose reports cover overlapping events (the same campaign or incident), so readers and "
        "statistics do not count one event twice. Links go both ways."), "items": {
        "type": "object", "additionalProperties": False, "required": ["id", "note"],
        "properties": {"id": {"type": "string", "pattern": r"^ACMT-\d{4}-\d{4}$"}, "note": STR}}}
    props["evidence"] = {"type": "object", "required": ["verification", "admiralty"], "properties": {
        "verification": _enum(t, "verification"),
        "admiralty": {"type": "string", "pattern": "^[A-F][1-6]$"}}}
    props["review"] = {"type": "object", "required": ["approved_at"], "properties": {
        "drafted_by": STR, "drafted_at": STR, "approved_at": STR, "notes": STR,
        "frameworks_drafted_by": STR, "frameworks_reviewed_at": STR}}
    return {"$schema": "https://json-schema.org/draft/2020-12/schema",
            "title": "AI Cyber Misuse Tracker entry", "type": "object",
            "required": ["id", "title", "summary", "scope", "sources", "evidence"] + [
                k for k in s["required"] if k in props and k not in ("title", "summary", "scope")],
            "properties": props}


def write_schema_file():
    save_json(ROOT / "schema" / "entry.schema.json", entry_schema())


DEFENDER_FRAMEWORKS = {"nist_csf_2"}  # frameworks for organizations defending against AI-enabled attacks


def party_fits(framework, party):
    """Defenders map only to defender frameworks; AI governance frameworks never apply to a defender as such."""
    if framework in DEFENDER_FRAMEWORKS:
        return party in ("defender", "public_authority")
    return party != "defender"


def validate_frameworks(items, t=None):
    """Problems with an entry's framework mappings (an absent list is fine)."""
    if items is None:
        return []
    t = t or taxonomy()
    if not isinstance(items, list):
        return ["frameworks must be a list"]
    probs, seen = [], set()
    if len(items) > FRAMEWORK_MAX:
        probs.append(f"frameworks: {len(items)} mappings; keep at most {FRAMEWORK_MAX}")
    for i, m in enumerate(items):
        where = f"frameworks[{i}]"
        if not isinstance(m, dict):
            probs.append(f"{where} must be an object")
            continue
        extra = set(m) - {"framework", "ref", "party", "rationale"}
        if extra:
            probs.append(f"{where}: unexpected field(s) {', '.join(sorted(extra))}")
        fw, ref, party, why = m.get("framework"), m.get("ref"), m.get("party"), m.get("rationale")
        if not isinstance(fw, str) or fw not in t["frameworks"]:
            probs.append(f"{where}.framework: '{fw}' is not in frameworks")
        elif not isinstance(ref, str) or ref not in t[fw]:
            probs.append(f"{where}.ref: '{ref}' is not in {fw}")
        if not isinstance(party, str) or party not in t["framework_party"]:
            probs.append(f"{where}.party: '{party}' is not in framework_party")
        elif not party_fits(fw, party):
            probs.append(f"{where}: party '{party}' does not fit {fw} (defenders map to NIST CSF; AI frameworks "
                         "to AI providers, deployers or public authorities)")
        if not isinstance(why, str) or len(why.strip()) < 15:
            probs.append(f"{where}.rationale: give one sentence on what the event shows")
        elif len(why) > RATIONALE_MAX:
            probs.append(f"{where}.rationale: {len(why)} characters; keep it under {RATIONALE_MAX}")
        key = (fw, ref, party)
        if key in seen:
            probs.append(f"{where}: duplicate of an earlier mapping")
        seen.add(key)
    return probs


ENTRY_ID = re.compile(r"^ACMT-\d{4}-\d{4}$", re.ASCII)


def validate_related(entry):
    """Problems with one entry's related links: format, self-links and duplicates (an absent list is fine)."""
    items = entry.get("related")
    if items is None:
        return []
    if not isinstance(items, list):
        return ["related must be a list"]
    probs, seen = [], set()
    for n, r in enumerate(items):
        where = f"related[{n}]"
        if not isinstance(r, dict) or set(r) != {"id", "note"}:
            probs.append(f"{where}: needs exactly an id and a note")
            continue
        if not (isinstance(r["id"], str) and ENTRY_ID.fullmatch(r["id"])):
            probs.append(f"{where}.id: '{r['id']}' is not an entry id like ACMT-2026-0001")
        elif r["id"] == entry.get("id"):
            probs.append(f"{where}.id: an entry cannot be related to itself")
        elif r["id"] in seen:
            probs.append(f"{where}.id: {r['id']} is listed twice")
        seen.add(r["id"])
        if not (isinstance(r["note"], str) and r["note"].strip()):
            probs.append(f"{where}.note: say in one line how the events overlap")
    return probs


def related_problems(entries):
    """Cross-entry checks: every related id exists, and every link is listed on both entries."""
    links = {e.get("id"): {r.get("id") for r in e.get("related") or [] if isinstance(r, dict)} for e in entries}
    probs = []
    for i, targets in sorted(links.items()):
        for j in sorted(targets):
            if j not in links:
                probs.append(f"{i}: related entry {j} does not exist")
            elif i not in links[j]:
                probs.append(f"{i} lists {j} as related, but {j} does not list {i}")
    return probs


ART55_OK = {"released", "limited_preview"}


def art55_problems(entry):
    """EU AI Act Art. 55 binds providers of general-purpose models with systemic risk that are on the market, so an
    Art. 55 mapping needs ai.release_status 'released', or 'limited_preview' with a note on it in review.notes.
    Policy responses are exempt: there the mapping compares the policy with the Act, not a model with it."""
    if entry.get("scope") == "policy_response":
        return []
    status = (entry.get("ai") or {}).get("release_status")
    notes = (entry.get("review") or {}).get("notes") or ""
    probs = []
    for i, m in enumerate(entry.get("frameworks") or []):
        if not (isinstance(m, dict) and m.get("framework") == "eu_ai_act"
                and str(m.get("ref", "")).startswith("Art. 55")):
            continue
        where = f"frameworks[{i}] ({m.get('ref')})"
        if status not in ART55_OK:
            shown = "not set" if status is None else f"'{status}'"
            probs.append(f"{where}: Art. 55 applies only to models on the market; ai.release_status is "
                         f"{shown} (set it to released or limited_preview if a source shows that, "
                         f"otherwise drop the mapping)")
        elif status == "limited_preview" and "Art. 55" not in notes:
            probs.append(f"{where}: ai.release_status is limited_preview; explain in review.notes why Art. 55 "
                         f"still applies (mention 'Art. 55')")
    return probs


def validate(entry, full=False):
    """Return a list of problems (empty = valid). Checks enums, ids and dates."""
    t = taxonomy()
    probs = []

    def chk(val, vocab, where):
        if val not in t[vocab]:
            probs.append(f"{where}: '{val}' is not in {vocab}")

    def chk_list(vals, vocab, where):
        for v in vals or []:
            chk(v, vocab, where)

    g = entry.get
    for k in ("title", "summary", "scope"):
        if not g(k):
            probs.append(f"missing {k}")
    if g("scope"):
        chk(g("scope"), "scope", "scope")
    if not g("capability_domain"):
        probs.append("missing capability_domain (e.g. cryptanalysis, exploitation_and_intrusion)")
    chk_list(g("capability_domain"), "capability_domain", "capability_domain")
    a = g("actor") or {}
    if a:
        chk(a.get("type"), "actor_type", "actor.type")
    ai = g("ai") or {}
    if ai:
        chk(ai.get("access_mode"), "access_mode", "ai.access_mode")
        chk(ai.get("autonomy"), "autonomy", "ai.autonomy")
        chk_list(ai.get("roles"), "ai_role", "ai.roles")
        if "release_status" in ai:
            chk(ai.get("release_status"), "release_status", "ai.release_status")
    te = g("techniques") or {}
    chk_list(te.get("tactics"), "tactics", "techniques.tactics")
    for field, rx, what in (("attack", ATTACK_ID, "ATT&CK"), ("atlas", ATLAS_ID, "ATLAS")):
        for x in te.get(field, []):
            if not (isinstance(x, str) and rx.fullmatch(x)):
                probs.append(f"techniques.{field}: '{x}' is not a valid {what} id")
            elif (why := catalogs.check(field, x)):
                probs.append(f"techniques.{field}: '{x}' is {why}")
    if g("targets"):
        chk(g("targets").get("scale"), "target_scale", "targets.scale")
    if g("impact"):
        chk(g("impact").get("outcome"), "outcome", "impact.outcome")
        chk(g("impact").get("severity"), "severity", "impact.severity")
    if g("safeguards"):
        chk(g("safeguards").get("bypass_category"), "bypass_category", "safeguards.bypass_category")
        chk(g("safeguards").get("outcome"), "safeguard_outcome", "safeguards.outcome")
    chk_list(g("provider_response"), "provider_response", "provider_response")
    if g("assessment"):
        chk(g("assessment").get("uplift"), "uplift", "assessment.uplift")
        chk(g("assessment").get("novelty"), "novelty", "assessment.novelty")
    chk_list(g("governance_hooks"), "governance_hooks", "governance_hooks")
    probs += validate_frameworks(g("frameworks"), t)
    probs += art55_problems(entry)
    for k, v in (g("dates") or {}).items():
        if v and not (isinstance(v, str) and DATE.fullmatch(v)):
            probs.append(f"dates.{k}: '{v}' should be YYYY, YYYY-MM or YYYY-MM-DD")
    probs += validate_related(entry)
    for n, src in enumerate(g("sources") or []):
        v = src.get("published") if isinstance(src, dict) else None
        if v and not (isinstance(v, str) and DATE.fullmatch(v)):
            probs.append(f"sources[{n}].published: '{v}' should be YYYY, YYYY-MM or YYYY-MM-DD")
    if full:
        ev = g("evidence") or {}
        if ev.get("verification") in (None, "unknown"):
            probs.append("evidence.verification must be set before approval")
        else:
            chk(ev.get("verification"), "verification", "evidence.verification")
        if not re.fullmatch(r"[A-F][1-6]", str(ev.get("admiralty") or "")):
            probs.append("evidence.admiralty must be a rating like B2 before approval")
        if not g("sources"):
            probs.append("at least one source is required")
        for n, src in enumerate(g("sources") or []):  # the lint compares primary dates with dates.reported
            if isinstance(src, dict) and src.get("kind") == "primary" and not src.get("published"):
                probs.append(f"sources[{n}].published: a primary source needs a date before approval")
    return probs
