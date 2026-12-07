"""Checks that overlapping weekly collector runs never draft the same story twice. Dummy data only, no network."""
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the repository root
from tracker import collect  # noqa: E402
from tracker.common import url_key  # noqa: E402

ok = fail = 0


def check(name, cond):
    global ok, fail
    ok, fail = ok + bool(cond), fail + (not cond)
    print(("PASS " if cond else "FAIL ") + name)


def rss(*links):
    items = "".join(f"<item><title>AI agent used in ransomware attack {i}</title><link>{u}</link>"
                    f"<description>An LLM helped the attackers.</description></item>" for i, u in enumerate(links))
    return f"<rss><channel>{items}</channel></rss>"


tmp = Path(tempfile.mkdtemp())
inbox, drafts, low, entries = (tmp / n for n in ("inbox", "drafts", "low", "entries"))
for d in (inbox, drafts, low, entries / "2026"):
    d.mkdir(parents=True)
seen = set()
collect.INBOX, collect.DRAFTS, collect.LOW, collect.ENTRIES = inbox, drafts, low, entries
collect.seen_keys = lambda: set(seen)
collect.sources = lambda: {"feeds": [{"name": "dummy", "type": "rss", "url": "https://example.com/feed"}],
                           "filters": {"ai_exact": ["AI", "LLM"], "ai_terms": ["ai agent"],
                                       "offense_terms": ["ransomware"], "max_age_days": 0}}
feed = {"text": ""}
collect.http_get = lambda url, timeout=40: (feed["text"], "application/rss+xml")


def run(*links):
    feed["text"] = rss(*links)
    with contextlib.redirect_stdout(io.StringIO()):
        collect.run()
    return sorted(json.loads(p.read_text(encoding="utf-8"))["url"] for p in inbox.glob("*.json"))


A, B, C, D = (f"https://example.com/{x}" for x in "abcd")
check("the first run collects both items", run(A, B) == [A, B])
# classify moves A to drafts and B to low relevance, keeping the key as the file name
(inbox / f"{url_key(A)}.json").rename(drafts / f"{url_key(A)}.json")
(inbox / f"{url_key(B)}.json").rename(low / f"{url_key(B)}.json")
check("an overlapping run skips items waiting in drafts or low relevance", run(A, B, C) == [C])
check("a repeat run adds nothing new", run(A, B, C) == [C])
# approve A (key marked seen, draft deleted), reject B the same way
seen.update({url_key(A), url_key(B)})
(drafts / f"{url_key(A)}.json").unlink()
(low / f"{url_key(B)}.json").unlink()
check("approved or rejected items are not collected again", run(A, B, C) == [C])
check("tracking parameters, fragments and a trailing slash don't defeat the check",
      run(A + "/?utm_source=x#top", "HTTPS://EXAMPLE.COM/A") == [C])
# a URL cited only by an entry (added by hand, never in the seen record)
(entries / "2026" / "ACMT-2026-0001.json").write_text(json.dumps(
    {"id": "ACMT-2026-0001", "sources": [{"url": "https://example.org/primary"}, {"url": D + "?ref=feed"}]}),
    encoding="utf-8")
check("a URL already cited by an entry is skipped", run(D) == [C])
check("entry source keys cover every source",
      collect.entry_source_keys(entries) == {url_key("https://example.org/primary"), url_key(D)})
(entries / "2026" / "broken.json").write_text("{not json", encoding="utf-8")
check("an unreadable entry file doesn't stop collection", run(D, "https://example.com/e")
      == [C, "https://example.com/e"])

print(f"{ok} passed, {fail} failed")
