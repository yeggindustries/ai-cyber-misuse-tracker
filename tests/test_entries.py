"""Checks every published entry: schema, uplift lint, IDs, sources, and that docs/entries.json is up to date."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent  # the repository root
sys.path.insert(0, str(ROOT))
from tracker.common import is_web_url, taxonomy  # noqa: E402
from tracker.lint import LONG_SUMMARY_EXCEPTIONS, SUMMARY_MAX, lint  # noqa: E402
from tracker.render import load_entries  # noqa: E402
from tracker.schema import related_problems, validate  # noqa: E402

ok = fail = 0


def check(name, cond, detail=""):
    global ok, fail
    if cond:
        ok += 1
    else:
        fail += 1
        print("FAIL:", name, detail)


t = taxonomy()
files = sorted((ROOT / "entries").rglob("ACMT-*.json"))
check("entries exist", len(files) > 0)
ids = []
for p in files:
    e = json.loads(p.read_text(encoding="utf-8"))
    ids.append(e.get("id"))
    probs = validate(e, full=True)
    check(f"{p.stem} validates", not probs, "; ".join(probs))
    hits = lint(e)
    check(f"{p.stem} passes the lint", not hits, "; ".join(hits))
    check(f"{p.stem} id matches its file name", e.get("id") == p.stem)
    check(f"{p.stem} sources are web links", all(is_web_url(s.get("url")) for s in e.get("sources") or [{}]))
check("ids are unique", len(ids) == len(set(ids)))
long_ids = {e["id"] for e in (json.loads(p.read_text(encoding="utf-8")) for p in files)
            if len((e.get("summary") or "").split()) > SUMMARY_MAX}
stale = sorted(LONG_SUMMARY_EXCEPTIONS - long_ids)
check("summary-length exceptions list only entries still over the limit", not stale,
      "remove from LONG_SUMMARY_EXCEPTIONS in tracker/lint.py: " + ", ".join(stale))
rel = related_problems([json.loads(p.read_text(encoding="utf-8")) for p in files])
check("related links exist and go both ways", not rel, "; ".join(rel))

published = json.loads((ROOT / "docs" / "entries.json").read_text(encoding="utf-8"))
check("docs/entries.json matches entries/ (run: python -m tracker render)", published == load_entries())

print(f"{ok} passed, {fail} failed")
sys.exit(1 if fail else 0)
