"""Entry schema built from taxonomy.json, plus a small validator.

The same schema constrains the local model's output (Ollama structured
outputs) and is written to schema/entry.schema.json for documentation.
"""
import re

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


def entry_schema():
    """Full public entry = draft fields + id, sources, evidence, review."""
    s = draft_schema()
    t = taxonomy()
    props = {k: v for k, v in s["properties"].items()
             if k not in ("relevance", "relevance_reason", "contains_operational_detail")}
    props["id"] = {"type": "string", "pattern": r"^ACMT-\d{4}-\d{4}$"}
    props["sources"] = {"type": "array", "minItems": 1, "items": {
        "type": "object", "required": ["url", "publisher", "kind"],
        "properties": {"url": STR, "title": STR, "publisher": STR, "published": NULLABLE_DATE,
                       "kind": {"type": "string", "enum": ["primary", "secondary"]}}}}
    props["evidence"] = {"type": "object", "required": ["verification", "admiralty"], "properties": {
        "verification": _enum(t, "verification"),
        "admiralty": {"type": "string", "pattern": "^[A-F][1-6]$"}}}
    props["review"] = {"type": "object", "required": ["approved_at"], "properties": {
        "drafted_by": STR, "drafted_at": STR, "approved_at": STR, "notes": STR}}
    return {"$schema": "https://json-schema.org/draft/2020-12/schema",
            "title": "AI Cyber Misuse Tracker entry", "type": "object",
            "required": ["id", "title", "summary", "scope", "sources", "evidence"] + [
                k for k in s["required"] if k in props and k not in ("title", "summary", "scope")],
            "properties": props}


def write_schema_file():
    save_json(ROOT / "schema" / "entry.schema.json", entry_schema())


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
    te = g("techniques") or {}
    chk_list(te.get("tactics"), "tactics", "techniques.tactics")
    for x in te.get("attack", []):
        if not (isinstance(x, str) and ATTACK_ID.fullmatch(x)):
            probs.append(f"techniques.attack: '{x}' is not a valid ATT&CK id")
    for x in te.get("atlas", []):
        if not (isinstance(x, str) and ATLAS_ID.fullmatch(x)):
            probs.append(f"techniques.atlas: '{x}' is not a valid ATLAS id")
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
    for k, v in (g("dates") or {}).items():
        if v and not (isinstance(v, str) and DATE.fullmatch(v)):
            probs.append(f"dates.{k}: '{v}' should be YYYY, YYYY-MM or YYYY-MM-DD")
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
    return probs
