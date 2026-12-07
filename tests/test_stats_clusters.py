"""Checks for the cluster notes in STATS.md: values whose entries were mostly reported within one week.
Dummy data only."""
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the repository root
from tracker.render import clusters  # noqa: E402

ok = fail = 0


def check(name, cond):
    global ok, fail
    ok, fail = ok + bool(cond), fail + (not cond)
    print(("PASS " if cond else "FAIL ") + name)


def e(reported, *domains):
    return {"dates": {"reported": reported}, "capability_domain": list(domains)}


def get(x):
    return x.get("capability_domain", [])


week = [e("2026-12-01", "cryptanalysis"), e("2026-12-02", "cryptanalysis"), e("2026-12-03", "cryptanalysis"),
        e("2026-12-07", "cryptanalysis")]
found = clusters(week + [e("2026-01-10", "cryptanalysis")], get)
check("four of five in one week is a cluster",
      found == [("cryptanalysis", 4, 5, date(2026, 12, 1), date(2026, 12, 7))])
check("the window is seven days, not eight",
      not clusters(week[:3] + [e("2026-12-08", "cryptanalysis")], get))
check("three entries are too few", not clusters(week[:3], get))
spread = [e(f"2026-{m:02d}-15", "cryptanalysis") for m in range(1, 6)]
check("a cluster holding under half the value is not noted", not clusters(week + spread, get))
check("exactly half is noted", len(clusters(week + spread[:4], get)) == 1)
check("placeholder values are never noted",
      not clusters([e(f"2026-12-0{d}", "unknown", "other") for d in range(1, 6)], get))
check("entries without a usable date are skipped",
      clusters(week + [e("", "cryptanalysis"), e("unknown", "cryptanalysis"), {"capability_domain": ["cryptanalysis"]}],
               get)[0][2] == 4)
check("each value is judged on its own",
      [v for v, *_ in clusters(week + [e("2026-12-02", "malware_development")], get)] == ["cryptanalysis"])

print(f"{ok} passed, {fail} failed")
