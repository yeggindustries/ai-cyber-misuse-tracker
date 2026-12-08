"""Checks for the provider_response lint: a provider action needs a named AI provider in ai.providers.
Dummy data only."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the repository root
from tracker.lint import NO_PROVIDER_ACTION, lint, provider_response_hits  # noqa: E402

ok = fail = 0


def check(name, cond):
    global ok, fail
    ok, fail = ok + bool(cond), fail + (not cond)
    print(("PASS " if cond else "FAIL ") + name)


def entry(responses, providers):
    return {"provider_response": responses, "ai": {"providers": providers}}


ACTIONS = ["accounts_banned", "safeguards_updated", "public_disclosure", "indicators_shared",
           "law_enforcement_referral"]

for a in ACTIONS:
    check(f"{a} with no provider is flagged", provider_response_hits(entry([a], [])))
    check(f"{a} with a named provider passes", not provider_response_hits(entry([a], ["OpenAI"])))
for v in sorted(NO_PROVIDER_ACTION):
    check(f"{v} with no provider passes", not provider_response_hits(entry([v], [])))
check("a mix of an action and unknown is flagged", provider_response_hits(entry(["unknown", "public_disclosure"], [])))
check("missing ai block with an action is flagged", provider_response_hits({"provider_response": ["accounts_banned"]}))
check("missing provider_response passes", not provider_response_hits({"ai": {"providers": []}}))
check("the hit names the action", "indicators_shared" in provider_response_hits(entry(["indicators_shared"], []))[0])
check("lint() includes the rule", any(h.startswith("provider_response:") for h in lint(entry(["public_disclosure"], []))))

# The taxonomy's provider_response values are exactly the actions above plus the no-provider values.
import json  # noqa: E402
tax = json.loads((Path(__file__).resolve().parent.parent / "taxonomy.json").read_text(encoding="utf-8"))
check("every taxonomy value is classified", set(tax["provider_response"]) == set(ACTIONS) | NO_PROVIDER_ACTION)

print(f"\n{ok} passed, {fail} failed")
sys.exit(1 if fail else 0)
