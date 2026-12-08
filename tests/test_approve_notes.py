"""Checks that approve lints a draft together with its --notes, so an explained date gap needs no --force,
while --force is still needed when the notes explain nothing. The draft is a copy of a published entry with a dummy
source; everything is written to a temporary folder, and there are no network calls."""
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the repository root
from tracker import review  # noqa: E402
from tracker.lint import lint  # noqa: E402

ok = fail = 0


def check(name, cond):
    global ok, fail
    ok, fail = ok + bool(cond), fail + (not cond)
    print(("PASS " if cond else "FAIL ") + name)


ROOT = Path(__file__).resolve().parent.parent
base = json.loads((ROOT / "entries" / "2026" / "ACMT-2026-0065.json").read_text(encoding="utf-8"))
draft = {k: v for k, v in base.items() if k not in ("id", "review", "frameworks", "related")}
draft["_meta"] = {"key": "gapdraft", "drafted_by": "test", "drafted_at": "2026-12-08T00:00:00+00:00"}
draft["sources"] = [{"url": "https://example.com/old", "title": "Old page", "publisher": "Example",
                     "published": "2026-09-01", "kind": "primary"}]  # over 30 days before dates.reported

tmp = Path(tempfile.mkdtemp())
drafts, low, entries = tmp / "drafts", tmp / "low", tmp / "entries"
for d in (drafts, low, entries / "2026"):
    d.mkdir(parents=True)
review.DRAFTS, review.LOW, review.ENTRIES = drafts, low, entries
review.mark_seen = lambda key: None


def put():
    (drafts / "gapdraft.json").write_text(json.dumps(draft), encoding="utf-8")


def run(**kw):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        result = review.approve("gapdraft", **kw)
    return result, out.getvalue()


check("the dummy draft trips only the date-gap lint", [h for h in lint(draft)] and
      all("date gap" in h for h in lint(draft)))

put()
rid, out = run(notes="Reviewed.")
check("notes without a gap explanation: not approved", rid is None and "date gap" in out)
check("the draft is kept when approval is refused", (drafts / "gapdraft.json").exists())

rid, out = run(notes="Checked. Date gap: the older page is cited only for background.")
check("a 'date gap:' note approves without --force", rid == "ACMT-2026-0001")
published = entries / "2026" / "ACMT-2026-0001.json"
check("the published entry exists and keeps the note",
      published.exists() and "Date gap:" in json.loads(published.read_text(encoding="utf-8"))["review"]["notes"])
check("the published entry passes lint", published.exists() and
      lint(json.loads(published.read_text(encoding="utf-8"))) == [])
check("the draft is removed after approval", not (drafts / "gapdraft.json").exists())

put()
rid, out = run(force=True, notes="Reviewed.")
check("--force still approves an unexplained gap", rid == "ACMT-2026-0002")

print(f"\n{ok} passed, {fail} failed")
sys.exit(1 if fail else 0)
