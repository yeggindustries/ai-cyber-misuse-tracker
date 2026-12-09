"""Checks for the placeholder lint: ai.providers and ai.models hold names or nothing, never "unknown" and the like.
Dummy data only."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the repository root
from tracker.lint import PLACEHOLDERS, lint, placeholder_hits  # noqa: E402

ok = fail = 0


def check(name, cond):
    global ok, fail
    ok, fail = ok + bool(cond), fail + (not cond)
    print(("PASS " if cond else "FAIL ") + name)


def entry(providers=None, models=None):
    return {"ai": {"providers": providers or [], "models": models or []}}


for p in sorted(PLACEHOLDERS):
    check(f"provider {p!r} is flagged", placeholder_hits(entry(providers=[p])))
    check(f"model {p!r} is flagged", placeholder_hits(entry(models=[p])))
for p in ("Unknown", " UNKNOWN ", "N/A", "Unnamed"):
    check(f"{p!r} is flagged regardless of case and spaces", placeholder_hits(entry(providers=[p])))
check("empty lists pass", not placeholder_hits(entry()))
check("missing ai block passes", not placeholder_hits({}))
check("real names pass", not placeholder_hits(entry(["OpenAI", "Unknown Labs"], ["Claude Opus 4.6", "unknown-7b"])))
check("only the placeholder among names is flagged",
      len(placeholder_hits(entry(["Anthropic", "unknown"]))) == 1)
check("the hit names the field and index", placeholder_hits(entry(models=["Kimi K3", "none"]))[0].startswith("ai.models[1]"))
check("lint() includes the rule", any(h.startswith("ai.providers[0]") for h in lint(entry(providers=["unknown"]))))

print(f"\n{ok} passed, {fail} failed")
sys.exit(1 if fail else 0)
