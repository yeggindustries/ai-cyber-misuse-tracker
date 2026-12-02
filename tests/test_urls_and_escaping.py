"""Checks for the URL allowlist and Markdown escaping fixes. Dummy data only; writes only to a temp dir."""
import io
import json
import sys
import tempfile
from contextlib import redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the repository root
from tracker import collect, common, render, review  # noqa: E402

ok = fail = 0


def check(name, cond):
    global ok, fail
    ok, fail = ok + bool(cond), fail + (not cond)
    print(("PASS " if cond else "FAIL ") + name)


# 1. is_web_url
for u, want in [("https://www.example.com/a", True), ("http://example.com", True), ("HTTPS://Example.com/x", True),
                ("file:///C:/Windows/win.ini", False), ("file:////dummy-host.invalid/share/x", False),
                (r"\\dummy-host.invalid\share\x", False), ("search-ms:query=x", False), ("data:text/plain,hi", False),
                ("httpx://example.com", False), ("https://", False), ("https://example.com/a\rSOURCE x", False),
                ("https://example.com/\u202ex", False), ("https://exa mple.com", False), ("https://[::1", False),
                ("https://example.com/" + "a" * 3000, False), ("", False), (None, False)]:
    check(f"is_web_url({u!r:.50}) == {want}", common.is_web_url(u) is want)

# 2. fetch refuses non-web links before any I/O
for u in ("file:///C:/Windows/win.ini", "file:////dummy-host.invalid/share/x"):
    try:
        common.fetch(u)
        check(f"fetch refuses {u}", False)
    except ValueError:
        check(f"fetch refuses {u}", True)

# 3. collect.run drops non-web feed links, keeps the web one
rss = """<rss><channel>
<item><title>AI agent attack on banks</title><link>file:////dummy-host.invalid/share/x</link><description>LLM exploit</description></item>
<item><title>AI agent attack on banks</title><link>search-ms:query=x</link><description>LLM exploit</description></item>
<item><title>AI agent attack on banks</title><link>https://example.com/report</link><description>LLM exploit</description></item>
</channel></rss>"""
tmp = Path(tempfile.mkdtemp())
collect.INBOX = tmp
collect.http_get = lambda url, timeout=40: (rss, "application/rss+xml")
collect.sources = lambda: {"feeds": [{"name": "dummy", "type": "rss", "url": "https://example.com/feed"}],
                           "filters": {"ai_exact": ["LLM"], "ai_terms": ["AI agent"], "offense_terms": ["attack", "exploit"],
                                       "max_age_days": 0}}
collect.known_keys = lambda: set()
buf = io.StringIO()
with redirect_stdout(buf):
    collect.run()
saved = [json.loads(p.read_text(encoding="utf-8"))["url"] for p in tmp.glob("*.json")]
check("collect keeps only the https item", saved == ["https://example.com/report"])
check("collect reports refused links", "2 non-http(s) link(s) refused" in buf.getvalue())

# 4. review 'o' refuses non-web links (os.startfile stubbed)
opened = []
review.os.startfile = opened.append
d = tmp / "drafts"
d.mkdir()
review.DRAFTS, review.LOW = d, tmp / "low"
review.LOW.mkdir()
draft = {"title": "t", "summary": "s", "sources": [{"url": "file:////dummy-host.invalid/share/x"}], "_meta": {}, "_checks": {}}
(d / "k1.json").write_text(json.dumps(draft), encoding="utf-8")
answers = iter(["o", "q"])
review.input = lambda prompt="": next(answers)
review.show = lambda p: None
buf = io.StringIO()
with redirect_stdout(buf):
    review.interactive()
check("review does not open a UNC file: link", opened == [] and "Not opening it" in buf.getvalue())
draft["sources"][0]["url"] = "https://example.com/report"
(d / "k1.json").write_text(json.dumps(draft), encoding="utf-8")
answers = iter(["o", "q"])
with redirect_stdout(io.StringIO()):
    review.interactive()
check("review opens an https link", opened == ["https://example.com/report"])

# 5. Markdown escaping
e = {"id": "ACMT-2099-0001", "title": "Dummy](https://example.invalid/other) [x", "summary": "2026. Line one\n\n# MARKER-HEADING",
     "governance_notes": "Note\n<!-- MARKER", "defensive_takeaways": ["<b>MARKER-HTML</b>", "- item"],
     "dates": {"reported": "2099-01-01"},
     "sources": [{"url": "https://example.invalid/a)b<c", "publisher": "P [x]"}, {"url": "file:////dummy-host.invalid/s", "publisher": "bad"}]}
md = render.tracker_md([e])
check("title link breakout escaped", "Dummy\\]\\(https://example.invalid/other\\) \\[x" in md)
check("link destination encoded", "(https://example.invalid/a%29b%3Cc)" in md)
check("no raw heading from summary", "\n# MARKER" not in md and "\\# MARKER-HEADING" in md)
check("leading '2026.' cannot start a list", "2026\\. Line one" in md)
check("HTML comment and tags escaped", "<!--" not in md and "<b>" not in md)
check("non-web secondary source rendered without a link", "bad" in md and "dummy-host.invalid/s)" not in md)

# 6. Every real entry's sources still render as links
ents = render.load_entries()
bad = [s["url"] for x in ents for s in x["sources"] if not common.is_web_url(s["url"])]
check(f"all {sum(len(x['sources']) for x in ents)} published source URLs pass is_web_url", not bad)
print(bad[:5])
print(f"\n{ok} passed, {fail} failed")
sys.exit(1 if fail else 0)
