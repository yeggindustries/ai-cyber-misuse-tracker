"""Stage 2: the local model reads each inbox item and drafts an entry."""
import copy
import json
import re
import time
import urllib.request

from .common import (DRAFTS, INBOX, LOW, MODEL, clean_title, NUM_CTX, OLLAMA_URL, RELEVANCE_MIN, fetch, html_to_text,
                     http_get, is_pdf, load_json, now, pdf_to_text, save_json, taxonomy)
from . import catalogs
from .lint import lint
from .schema import ATLAS_ID, ATTACK_ID, DATE, draft_schema, validate

MAX_DOC_CHARS = 24_000  # ~6k tokens; leaves room in a 16k context for the prompt and answer


def _vocab_block(t):
    lines = []
    for name in ("scope", "capability_domain", "actor_type", "ai_role", "autonomy", "access_mode", "bypass_category",
                 "provider_response", "uplift", "novelty", "governance_hooks"):
        lines.append(f"{name}:")
        lines += [f"  - {k}: {v}" for k, v in t[name].items()]
    return "\n".join(lines)


SYSTEM = """You are an analyst for the AI Cyber Misuse Tracker, a public dataset for policymakers on
AI-enabled offensive cyber activity. You read one source document and fill in a structured entry.

SCOPE TEST. Decide relevance before anything else by asking whether the document's MAIN subject is one of:
  (a) a real-world event in which AI was used offensively (cyber or influence) or an AI system was attacked;
  (b) a measurement of what AI can do AS AN ATTACKER (offensive cyber capability, including AI-found attacks
      on cryptographic algorithms);
  (c) a government, lab or industry action that responds to AI-enabled offense (law, advisory, enforcement,
      takedown, review group, framework or disclosure-policy change).
If none applies, relevance must be below 0.3. A paper that proposes a defense, detector or guardrail is OUT of
scope even when it describes an attack to motivate the defense. A company's bug bounty or security program for
its own products is OUT of scope even when the company or product is an AI one; (c) covers only actions that
respond to AI being used offensively (for example, a disclosure policy changed because AI finds bugs faster).

RELEVANCE SCALE (write relevance_reason first, naming the band, then the number):
  0.9-1.0  Primary report of a real operation or incident (lab, vendor, government or CERT disclosure), or a
           frontier lab or government evaluation of offensive cyber capability.
  0.7-0.8  Primary policy action responding to AI-enabled offense; or a study whose main finding is what AI
           agents can do as attackers against real software or realistic targets.
  0.5-0.6  News coverage of an in-scope event (a primary source likely exists elsewhere); or research on
           attacks against AI systems that reports real-world occurrence or affects deployed frontier models.
  0.3-0.4  Attacks on AI systems shown only in the lab (backdoors, jailbreak methods, prompt injection, fault
           injection, privacy leakage) with no real-world occurrence.
  0.0-0.2  Defensive research (detectors, guardrails, defenses, secure-coding methods, honeypots, monitoring);
           benchmarks or methodology for agent robustness; surveys and systematizations; bug bounties and
           product-security programs; ordinary software vulnerabilities with no AI angle; defensive AI products;
           marketing; opinion with no new facts; general AI news.
Claims of cryptographic breaks that rest only on rumor or social media score 0.3 or less unless the document
itself is a primary source (a paper, a lab or vendor post, a standards body or a review group).

RULES
1. Use only facts stated in the document. If something is not stated, use "unknown", null or an empty list.
   Never guess attribution: name_as_reported and attributed_country only if the document says so.
2. Write the summary for a policymaker: who, what, when, what role AI played, what happened next.
   NEVER include technique details, commands, code, prompts, jailbreak wording, payloads, tool settings,
   step-by-step procedures, or anything that would help someone repeat the activity.
   If an accurate summary would need such detail, set contains_operational_detail to true.
3. ATT&CK and ATLAS ids: include an id only if you are confident it is correct for what the document
   describes. An empty list is better than a wrong id.
4. Severity, uplift and novelty are judgments; keep them conservative and explain uplift in one sentence.
5. Use the vocabularies below exactly.

VOCABULARIES
{vocab}
"""


def _ollama_schema():
    """Ollama's grammar builder dislikes a few JSON-Schema keywords; strip them (we validate afterwards)."""
    s = copy.deepcopy(draft_schema())

    def walk(n):
        if isinstance(n, dict):
            for k in ("pattern", "uniqueItems", "minimum", "maximum", "description"):
                n.pop(k, None)
            for v in n.values():
                walk(v)
        elif isinstance(n, list):
            for v in n:
                walk(v)
    walk(s)
    return s


def ollama_chat(messages, schema, keep_alive="5m", timeout=600, temperature=0.1):
    # num_predict caps runaway repetition (a full entry is ~1,000 tokens); repeat_penalty discourages loops
    body = {"model": MODEL, "messages": messages, "stream": False, "format": schema, "think": False,
            "keep_alive": keep_alive, "options": {"temperature": temperature, "num_ctx": NUM_CTX,
                                                  "num_predict": 3000, "repeat_penalty": 1.1}}
    req = urllib.request.Request(f"{OLLAMA_URL}/api/chat", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        out = json.loads(r.read())
    return out["message"]["content"], out


def unload_model():
    """Free VRAM right away (the GPU is shared with gaming and mining)."""
    try:
        body = {"model": MODEL, "keep_alive": 0}
        req = urllib.request.Request(f"{OLLAMA_URL}/api/generate", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        urllib.request.urlopen(req, timeout=30).read()
    except Exception:
        pass


def fetch_document(item):
    """Full article text if we can get it, else the feed summary."""
    if item.get("text"):
        return item["text"][:MAX_DOC_CHARS], "supplied_text"
    try:
        data, ctype = fetch(item["url"], timeout=60)
        if is_pdf(data, ctype):
            title, text = pdf_to_text(data)  # raises with install help if pypdf is missing
            if not item.get("title") or item["title"] == item["url"]:
                item["title"] = title
            return text[:MAX_DOC_CHARS], "pdf_text"
        raw, ctype = http_get(item["url"], timeout=40)
        if "html" in ctype or raw.lstrip().startswith("<"):
            title, text = html_to_text(raw)
            if not item.get("title") or item["title"] == item["url"]:
                item["title"] = title
        else:
            text = raw
        if len(text) > 400:
            return text[:MAX_DOC_CHARS], "full_text"
    except Exception as e:
        item["fetch_error"] = f"{type(e).__name__}: {e}"
    return (item.get("title", "") + "\n\n" + item.get("summary", ""))[:MAX_DOC_CHARS], "feed_summary_only"


UNKNOWN_WORDS = {"", "unknown", "n/a", "na", "none", "null", "not stated", "unspecified"}
MONTHS = {m: i for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"], 1)}


def _normalize_date(s):
    """'August 2025' -> '2025-08', 'Sept 15, 2025' / '15 September 2025' -> '2025-09-15'; else None."""
    s = s.strip().lower().replace(",", " ")
    year = re.search(r"\b(19|20)\d{2}\b", s)
    if not year:
        return None
    month = next((n for name, n in MONTHS.items() if re.search(rf"\b{name}", s)), None)
    if not month:
        return year.group(0)
    day = re.search(r"\b([0-3]?\d)\b(?!\d)", re.sub(r"\b(19|20)\d{2}\b", "", s))
    return f"{year.group(0)}-{month:02d}" + (f"-{int(day.group(1)):02d}" if day and 1 <= int(day.group(1)) <= 31 else "")


def sanitize(d):
    """Fix the small, predictable mistakes local models make, and record what was changed."""
    fixes = []
    r = d.get("relevance")
    if isinstance(r, (int, float)) and not 0 <= r <= 1:
        d["relevance"] = min(max(float(r), 0.0), 1.0)
        fixes.append(f"relevance {r} clamped to {d['relevance']}")
    for k, v in list((d.get("dates") or {}).items()):
        if isinstance(v, str) and v.strip().lower() in UNKNOWN_WORDS:
            d["dates"][k] = None
        elif isinstance(v, str) and DATE.fullmatch(v.strip()):
            d["dates"][k] = v.strip()  # keep valid dates, minus stray whitespace or newlines
        elif isinstance(v, str):
            fixed = _normalize_date(v)
            d["dates"][k] = fixed
            fixes.append(f"dates.{k}: '{v}' -> {fixed}")
    actor = d.get("actor") or {}
    for k in ("name_as_reported", "attributed_country"):
        if isinstance(actor.get(k), str) and actor[k].strip().lower() in UNKNOWN_WORDS:
            actor[k] = None
    te = d.get("techniques") or {}
    for field, rx in (("attack", ATTACK_ID), ("atlas", ATLAS_ID)):
        good, bad = [], []
        for x in te.get(field, []):
            x = str(x).strip().upper() if field == "attack" else str(x).strip()
            (good if rx.fullmatch(x) and not catalogs.check(field, x) else bad).append(x)
        te[field] = list(dict.fromkeys(good))
        if bad:
            fixes.append(f"dropped invalid or unknown {field} ids:{', '.join(bad)} (add real ids by hand if they apply)")

    def dedupe(container, key):
        if isinstance(container.get(key), list):
            container[key] = list(dict.fromkeys(container[key]))
    dedupe(te, "tactics")
    dedupe(d.get("ai") or {}, "roles")
    dedupe(d, "provider_response")
    dedupe(d, "capability_domain")
    dedupe(d, "governance_hooks")
    return fixes


def classify_item(item, system):
    doc, basis = fetch_document(item)
    item["title"] = clean_title(item.get("title"))  # bounded before it enters the prompt or the draft
    user = (f"SOURCE: {item.get('source')}\nURL: {item['url']}\nPUBLISHED: {item.get('published') or 'unknown'}\n"
            f"TITLE: {item.get('title')}\n\nDOCUMENT ({basis}):\n{doc}")
    t0 = time.time()
    msgs = [{"role": "system", "content": system}, {"role": "user", "content": user}]
    try:
        content, raw = ollama_chat(msgs, _ollama_schema())
        draft = json.loads(content)
    except json.JSONDecodeError:
        # The model looped or ran out of room; retry once on a shorter document with a little more randomness.
        msgs[1]["content"] = user[: len(user) // 2]
        content, raw = ollama_chat(msgs, _ollama_schema(), temperature=0.4)
        draft = json.loads(content)
    fixes = sanitize(draft)
    draft["_meta"] = {
        "auto_fixes": fixes,
        "key": item["key"], "drafted_by": f"ollama:{MODEL}", "drafted_at": now(),
        "seconds": round(time.time() - t0, 1), "basis": basis, "fetch_error": item.get("fetch_error"),
        "collected": item.get("collected"), "match_score": item.get("match_score"), "note": item.get("note"),
    }
    draft["sources"] = [{"url": item["url"], "title": clean_title(item.get("title")), "publisher": item.get("source") or "",
                         "published": item.get("published") or (draft.get("dates") or {}).get("reported"),
                         "kind": "primary"}]
    from urllib.parse import urlparse
    for u in item.get("also") or []:
        draft["sources"].append({"url": u, "title": "", "publisher": urlparse(u).hostname or "", "published": None,
                                 "kind": "secondary"})
    draft["evidence"] = {"verification": "unknown", "admiralty": (item.get("trust") or "F") + "?"}
    draft["_checks"] = {"schema": validate(draft), "lint": lint(draft)}
    return draft


def process(path, system=None):
    """Classify one inbox file and move it to drafts/ or low_relevance/. Returns the new path."""
    system = system or SYSTEM.format(vocab=_vocab_block(taxonomy()))
    draft = classify_item(load_json(path), system)
    dest = DRAFTS if draft.get("relevance", 0) >= RELEVANCE_MIN else LOW
    out = dest / path.name
    save_json(out, draft)
    path.unlink()
    return out, draft


def run(limit=None, verbose=True, only=None):
    items = sorted(INBOX.glob("*.json")) if only is None else [p for p in only if p.exists()]
    if limit:
        items = items[:limit]
    if not items:
        print("Classify: inbox is empty.")
        return []
    system = SYSTEM.format(vocab=_vocab_block(taxonomy()))
    outs = []
    print(f"Classify: {len(items)} item(s) with {MODEL} (this uses the GPU; it is unloaded when finished)")
    try:
        for path in items:
            try:
                out, draft = process(path, system)
            except Exception as e:
                print(f"  ! {path.stem}: {type(e).__name__}: {e}")
                continue
            outs.append(out)
            if verbose:
                flag = "" if out.parent == DRAFTS else "  (low relevance)"
                warn = f"  [{len(draft['_checks']['lint'])} lint]" if draft["_checks"]["lint"] else ""
                print(f"  {draft.get('relevance', 0):.2f}  {draft.get('title', '')[:80]}{flag}{warn}  ({draft['_meta']['seconds']}s)")
    finally:
        unload_model()
    return outs
