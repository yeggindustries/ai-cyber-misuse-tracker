"""Stage 3: a human reviews every draft. Nothing reaches entries/ without this."""
import json
import os
import re
import subprocess
from pathlib import Path

from .common import DRAFTS, ENTRIES, LOW, REJECTED, is_web_url, load_json, mark_seen, now, save_json, today
from .lint import lint
from .schema import validate

PRIVATE_FIELDS = ("relevance", "relevance_reason", "contains_operational_detail", "_meta", "_checks")


def drafts(include_low=False):
    paths = sorted(DRAFTS.glob("*.json"))
    if include_low:
        paths += sorted(LOW.glob("*.json"))
    return paths


def find(key):
    for folder in (DRAFTS, LOW):
        p = folder / f"{key}.json"
        if p.exists():
            return p
    matches = [p for p in drafts(True) if p.stem.startswith(key)]
    if len(matches) == 1:
        return matches[0]
    raise SystemExit(f"No single draft matches '{key}'.")


def show(path):
    d = load_json(path)
    m, c = d.get("_meta", {}), d.get("_checks", {})
    a, ai, te = d.get("actor", {}), d.get("ai", {}), d.get("techniques", {})
    print("=" * 78)
    print(f"{path.stem}   relevance {d.get('relevance', 0):.2f}   drafted by {m.get('drafted_by')} from {m.get('basis')}")
    print(f"TITLE    {d.get('title')}")
    print(f"SOURCE   {d['sources'][0]['url']}")
    print(f"SCOPE    {d.get('scope')}    domain {', '.join(d.get('capability_domain') or [])}    reported {d.get('dates', {}).get('reported')}")
    print(f"ACTOR    {a.get('type')} | {a.get('name_as_reported')} | {a.get('attributed_country')}")
    print(f"AI       roles={','.join(ai.get('roles', []))}  autonomy={ai.get('autonomy')}  access={ai.get('access_mode')}")
    print(f"         providers={','.join(ai.get('providers', []))}  models={','.join(ai.get('models', []))}")
    print(f"TACTICS  {', '.join(te.get('tactics', []))}   ATT&CK {', '.join(te.get('attack', []))}   ATLAS {', '.join(te.get('atlas', []))}")
    print(f"IMPACT   {d.get('impact', {}).get('outcome')} / {d.get('impact', {}).get('severity')}    "
          f"uplift {d.get('assessment', {}).get('uplift')}    novelty {d.get('assessment', {}).get('novelty')}")
    print(f"HOOKS    {', '.join(d.get('governance_hooks', []))}")
    print(f"EVIDENCE {d.get('evidence')}")
    print(f"WHY      {d.get('relevance_reason')}")
    print("\nSUMMARY\n" + (d.get("summary") or ""))
    probs = validate(d) + lint(d) + validate(d, full=True)[len(validate(d)):]
    if probs:
        print("\nTO FIX BEFORE APPROVAL")
        for p in dict.fromkeys(probs):
            print("  - " + p)
    for f in m.get("auto_fixes") or []:
        print(f"(auto-fix: {f})")
    if m.get("fetch_error"):
        print(f"\n(note: page fetch failed, drafted from the feed summary only: {m['fetch_error']})")
    print("=" * 78)


def next_id(year):
    nums = [int(m.group(1)) for p in ENTRIES.rglob(f"ACMT-{year}-*.json")
            if (m := re.match(rf"ACMT-{year}-(\d{{4}})", p.stem))]
    return f"ACMT-{year}-{(max(nums) + 1 if nums else 1):04d}"


def approve(key, force=False, notes=None):
    path = find(key)
    d = load_json(path)
    probs = validate(d, full=True)
    hits = lint({**d, "review": {"notes": notes or ""}})  # lint as published, so a "date gap: ..." note counts
    if probs:
        print("Not approved. Fix these first (edit the draft):")
        for p in probs:
            print("  - " + p)
        return None
    if hits and not force:
        print("Not approved: the uplift lint found possible operational detail:")
        for h in hits:
            print("  - " + h)
        print("Rewrite those parts at policy level, or approve with --force if you have checked it is safe.")
        return None
    m = d.get("_meta", {})
    reported = (d.get("dates") or {}).get("reported") or today()
    year = reported[:4]
    entry = {k: v for k, v in d.items() if k not in PRIVATE_FIELDS}
    entry = {"id": next_id(year), **entry}
    entry["review"] = {"drafted_by": m.get("drafted_by"), "drafted_at": m.get("drafted_at"),
                       "approved_at": now(), "notes": notes or ""}
    out = ENTRIES / year / f"{entry['id']}.json"
    save_json(out, entry)
    mark_seen(m.get("key") or path.stem)
    path.unlink()
    print(f"Approved as {entry['id']} -> {out.relative_to(ENTRIES.parent)}")
    return entry["id"]


def reject(key, reason=""):
    path = find(key)
    d = load_json(path)
    rec = {"key": path.stem, "url": d["sources"][0]["url"], "title": d.get("title"), "reason": reason, "at": now()}
    with open(REJECTED, "a", encoding="utf-8") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    mark_seen(path.stem)
    path.unlink()
    print(f"Rejected {path.stem}.")


def edit(path):
    editor = os.environ.get("EDITOR")
    cmd = editor.split() + [str(path)] if editor else ["notepad.exe", str(path)]
    subprocess.run(cmd)
    try:
        json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        print(f"Warning: the draft is no longer valid JSON ({e}). Edit it again before approving.")


def interactive(include_low=False):
    queue = drafts(include_low)
    if not queue:
        print("No drafts waiting. Run collect and classify first, or 'add <url>'.")
        return
    print(f"{len(queue)} draft(s) to review. Before approving: open the source, check every field,")
    print("set evidence.verification and evidence.admiralty (e.g. B2), and keep the summary at policy level.")
    for path in queue:
        while path.exists():
            show(path)
            choice = input("[a]pprove  [e]dit  [o]pen source  [r]eject  [s]kip  [q]uit > ").strip().lower()
            if choice == "a":
                if approve(path.stem):
                    break
            elif choice == "e":
                edit(path)
            elif choice == "o":
                url = load_json(path)["sources"][0]["url"]
                if is_web_url(url):
                    os.startfile(url)  # opens in your default browser
                else:  # never hand a file:, UNC or custom-protocol string to the Windows shell
                    print(f"Not opening it: the source is not a plain http(s) link: {url!r}")
            elif choice == "r":
                reject(path.stem, input("Reason (optional): ").strip())
            elif choice == "s":
                break
            elif choice == "q":
                return


def listing(include_low=False):
    rows = []
    for p in drafts(include_low):
        d = load_json(p)
        flags = len(validate(d, full=True)) + len(lint(d))
        rows.append((d.get("relevance", 0), p.stem, d.get("scope", ""), d.get("title", "")[:70], flags,
                     "low" if p.parent == LOW else ""))
    if not rows:
        print("No drafts waiting.")
    for r in sorted(rows, reverse=True):
        print(f"{r[0]:.2f}  {r[1]}  {r[2]:<22} {r[3]:<70}  to-fix:{r[4]} {r[5]}")
