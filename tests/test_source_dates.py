"""Checks for source dates: schema validation of sources[].published and the lint that compares the earliest
primary source with dates.reported. Dummy data only."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the repository root
from tracker import schema  # noqa: E402
from tracker.lint import GAP_DAYS, lint, source_date_hits  # noqa: E402

ok = fail = 0


def check(name, cond):
    global ok, fail
    ok, fail = ok + bool(cond), fail + (not cond)
    print(("PASS " if cond else "FAIL ") + name)


def entry(reported, *sources, notes=""):
    return {"dates": {"reported": reported},
            "sources": [{"url": "https://example.org/" + str(n), "title": "t", "publisher": "p", "published": d,
                         "kind": k} for n, (d, k) in enumerate(sources)],
            "review": {"notes": notes}}


def source_probs(e):
    return [x for x in schema.validate(e) if x.startswith("sources[")]


# Schema: sources[].published must look like a date (this let "August 2025" through before).
check("prose source date is rejected", source_probs(entry("2025-08-27", ("August 2025", "primary"))))
check("bad source date names its index", any(x.startswith("sources[1].published")
                                             for x in source_probs(entry("2025", ("2025", "primary"), ("25/8", "secondary")))))
for good in ("2025", "2025-08", "2025-08-27"):
    check(f"source date {good} is accepted", not source_probs(entry("2025-08-27", (good, "primary"))))
check("missing source date is accepted", not source_probs(
    {"dates": {}, "sources": [{"url": "https://example.org", "title": "t", "publisher": "p", "kind": "primary"}]}))

# Approval: every primary source needs a date (the lint cannot compare an undated one); drafts and secondaries may lack one.
undated = {"url": "https://example.org/u", "title": "t", "publisher": "p", "kind": "primary"}
e = entry("2026-07-21", ("2026-07-21", "primary"))
e["sources"].append(dict(undated))
check("undated primary blocks approval", any(x.startswith("sources[1].published") for x in schema.validate(e, full=True)))
check("undated primary is fine in a draft", not source_probs(e))
e["sources"][1]["kind"] = "secondary"
check("undated secondary does not block approval",
      not [x for x in schema.validate(e, full=True) if x.startswith("sources[")])

# Lint: earliest primary source against dates.reported.
check("same day passes", not source_date_hits(entry("2026-07-21", ("2026-07-21", "primary"))))
check("a few days before passes", not source_date_hits(entry("2026-10-25", ("2026-10-21", "primary"))))
check("primary after reported is flagged", source_date_hits(entry("2026-07-21", ("2026-08-26", "primary"))))
check("primary 59 days before is flagged (the 2025-0006 case)",
      source_date_hits(entry("2025-11-13", ("2025-09-15", "primary"))))
check(f"exactly {GAP_DAYS} days before passes", not source_date_hits(entry("2026-03-31", ("2026-03-01", "primary"))))
check("later follow-up is fine when the original is listed too",
      not source_date_hits(entry("2026-07-21", ("2026-08-26", "primary"), ("2026-07-21", "primary"))))
check("secondary sources are ignored", not source_date_hits(entry("2026-07-21", ("2026-07-21", "primary"),
                                                                  ("2025-01-01", "secondary"), ("2027-01-01", "secondary"))))
check("'date gap' note explains it", not source_date_hits(
    entry("2026-07-21", ("2026-01-01", "primary"), notes="Date gap: the report was republished in July.")))
check("unrelated note does not excuse it", source_date_hits(
    entry("2026-07-21", ("2026-01-01", "primary"), notes="Dates checked.")))
check("month-only reported date covers its month", not source_date_hits(entry("2026-06", ("2026-06-22", "primary"))))
check("month-only primary inside the window passes", not source_date_hits(entry("2026-08-04", ("2026-08", "primary"))))
check("year-only primary is too vague to flag", not source_date_hits(entry("2026-11-30", ("2026", "primary"))))
check("no reported date: nothing to compare", not source_date_hits(entry(None, ("2026-01-01", "primary"))))
check("no primary date: nothing to compare", not source_date_hits(entry("2026-07-21", (None, "primary"))))
check("invalid dates are left to the schema", not source_date_hits(entry("2026-07-21", ("2026-13-40", "primary"))))
check("lint() includes the date hit", any("dates.reported" in h for h in lint(entry("2026-07-21", ("2026-09-01", "primary")))))

print(f"{ok} passed, {fail} failed")
sys.exit(1 if fail else 0)
