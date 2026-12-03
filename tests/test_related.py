"""Checks for related-entry links: per-entry format checks and the cross-entry existence and both-ways checks.
Dummy data only."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the repository root
from tracker.schema import related_problems, validate_related  # noqa: E402

ok = fail = 0


def check(name, cond):
    global ok, fail
    ok, fail = ok + bool(cond), fail + (not cond)
    print(("PASS " if cond else "FAIL ") + name)


def entry(i, *links):
    return {"id": i, "related": [{"id": j, "note": "same campaign"} for j in links]}


A, B, C = "ACMT-2026-0001", "ACMT-2026-0002", "ACMT-2026-0003"
check("no related field is fine", not validate_related({"id": A}))
check("a valid link passes", not validate_related(entry(A, B)))
check("related must be a list", validate_related({"id": A, "related": B}))
check("a bad id is rejected", validate_related(entry(A, "ACMT-26-1")))
check("a self-link is rejected", validate_related(entry(A, A)))
check("a duplicate link is rejected", validate_related(entry(A, B, B)))
check("an empty note is rejected", validate_related({"id": A, "related": [{"id": B, "note": " "}]}))
check("a missing note is rejected", validate_related({"id": A, "related": [{"id": B}]}))
check("extra keys are rejected", validate_related({"id": A, "related": [{"id": B, "note": "x", "kind": "y"}]}))

check("links both ways pass", not related_problems([entry(A, B), entry(B, A)]))
check("a one-way link is flagged", any("does not list" in p for p in related_problems([entry(A, B), entry(B)])))
check("a link to a missing entry is flagged", any("does not exist" in p for p in related_problems([entry(A, C)])))
check("a group of three linked both ways passes",
      not related_problems([entry(A, B, C), entry(B, A, C), entry(C, A, B)]))
check("entries without links pass", not related_problems([{"id": A}, {"id": B}]))

print(f"{ok} passed, {fail} failed")
sys.exit(1 if fail else 0)
