"""Checks for the run-2 fixes: '$' and hidden-character escaping, date/ID checks, PDF caps. Dummy data only."""
import copy
import os
import sys
from pathlib import Path
import tracemalloc
import types

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the repository root
from tracker import classify, common, render, schema  # noqa: E402

ok = fail = 0


def check(name, cond):
    global ok, fail
    ok, fail = ok + bool(cond), fail + (not cond)
    print(("PASS " if cond else "FAIL ") + name)


def pdf_checks_available():
    """pypdf is optional, so the PDF checks skip without a usable one (7.2 or later). CI sets ACMT_REQUIRE_PYPDF=1
    so they never skip there. It asks the tracker's own pdf_support(), so tests and code agree on what is usable."""
    global fail
    usable, help_text = common.pdf_support()
    if usable:
        return True
    reason = help_text.splitlines()[0]
    if os.environ.get("ACMT_REQUIRE_PYPDF"):
        fail += 1
        print(f"FAIL ACMT_REQUIRE_PYPDF is set, but: {reason}")
    else:
        print(f"SKIP PDF checks. {reason}")
    return False


# 1. '$' and hidden characters
e = {"id": "ACMT-2099-0001", "title": "T $x$", "summary": "Cost $\\href{https://example.invalid/}{AUDIT-LINK}$ here",
     "governance_notes": "A\u202eB\u200bC", "defensive_takeaways": ["$$\\color{red}{x}$$"],
     "dates": {"reported": "2099-01-01\n"}, "sources": [{"url": "https://example.invalid/a", "publisher": "P"}]}
md = render.tracker_md([e])
check("every $ is escaped", "$" not in md.replace("\\$", ""))
check("bidi and zero-width characters removed", "\u202e" not in md and "\u200b" not in md and "Governance: ABC" in md)
row = [l for l in md.splitlines() if l.startswith("| ACMT-2099-0001")]
check("date with trailing newline stays on one table row", len(row) == 1 and row[0].count("|") == 11)

# 2. validate and sanitize
base = {"title": "t", "summary": "s", "scope": "ai_enabled_offense", "capability_domain": ["exploitation_and_intrusion"]}
for v, want_ok in [("2026-01-01", True), ("2026", True), ("2026-01-01\n", False), ("\uff12\uff10\uff12\uff16", False),
                   ("2026-1-1", False), (2026, False)]:
    probs = schema.validate({**base, "dates": {"reported": v}})
    check(f"validate date {v!r}: {'ok' if want_ok else 'rejected'}", (not any("dates" in p for p in probs)) == want_ok)
for x, want_ok in [("T1190", True), ("T1078.004", True), ("T1190\n", False), ("T\uff11\uff11\uff19\uff10", False)]:
    probs = schema.validate({**base, "techniques": {"attack": [x]}})
    check(f"validate ATT&CK {x!r}", (not probs) == want_ok)
for a, want_ok in [("B2", True), ("B2\n", False), ("F?", False)]:
    probs = schema.validate({**base, "evidence": {"verification": "vendor_report", "admiralty": a}}, full=True)
    check(f"admiralty {a!r}", (not any("admiralty" in p for p in probs)) == want_ok)
d = {"dates": {"reported": "2026-11-30\n", "activity_start": " 2026-11 ", "activity_end": "November 2026"}, "techniques": {}}
classify.sanitize(d)
check("sanitize strips a valid date's newline", d["dates"]["reported"] == "2026-11-30" and d["dates"]["activity_start"] == "2026-11")
check("sanitize still normalises 'November 2026'", d["dates"]["activity_end"] == "2026-11")


# 3. PDF caps: one shared text stream referenced by P pages
def make_pdf(pages, text="Dummy report text for the tracker audit. " * 20):
    stream = f"BT /F1 10 Tf 40 700 Td ({text}) Tj ET".encode()
    objs = {1: b"<< /Type /Catalog /Pages 2 0 R >>",
            3: b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
            4: b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream"}
    kids = []
    for i in range(pages):
        n = 5 + i
        objs[n] = b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents 4 0 R >>"
        kids.append(f"{n} 0 R")
    objs[2] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {pages} >>".encode()
    out, offsets = bytearray(b"%PDF-1.4\n"), {}
    for n in sorted(objs):
        offsets[n] = len(out)
        out += b"%d 0 obj\n" % n + objs[n] + b"\nendobj\n"
    xref = len(out)
    out += b"xref\n0 %d\n0000000000 65535 f \n" % (max(objs) + 1)
    out += b"".join(b"%010d 00000 n \n" % offsets[n] for n in range(1, max(objs) + 1))
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (max(objs) + 1, xref)
    return bytes(out)


# pypdf missing or too old: a clear message naming what to install or upgrade (no real pypdf needed for these)
def pdf_error_with(fake_module):
    """The RuntimeError text pdf_to_text gives when `import pypdf` yields fake_module (None means not installed)."""
    real = sys.modules.get("pypdf", "absent")
    sys.modules["pypdf"] = fake_module
    try:
        common.pdf_to_text(b"%PDF-1.4 dummy")
        return ""
    except RuntimeError as err:
        return str(err)
    finally:
        if real == "absent":
            sys.modules.pop("pypdf", None)
        else:
            sys.modules["pypdf"] = real


old = types.ModuleType("pypdf")
old.__version__ = "6.17.0"  # imports fine, but has no apply_configuration
msg = pdf_error_with(old)
check("old pypdf: message names the installed version and says to upgrade",
      "6.17.0" in msg and "7.2 or later" in msg and "--upgrade" in msg)
msg = pdf_error_with(None)
check("missing pypdf: message says to install it", "needs the pypdf library" in msg and "--upgrade" not in msg)

if not pdf_checks_available():
    print(f"\n{ok} passed, {fail} failed")
    sys.exit(1 if fail else 0)

title, text = common.pdf_to_text(make_pdf(3))
check("small PDF still extracts text", "Dummy report text" in text and len(text) > 200)
calls = {"n": 0}
import pypdf  # noqa: E402
orig = pypdf.PageObject.extract_text


def counting(self, *a, **k):
    calls["n"] += 1
    return orig(self, *a, **k)


pypdf.PageObject.extract_text = counting
tracemalloc.start()
title, text = common.pdf_to_text(make_pdf(500))
peak = tracemalloc.get_traced_memory()[1]
tracemalloc.stop()
check(f"500-page PDF: stopped after {calls['n']} pages (<= 200)", calls["n"] <= 200)
check(f"500-page PDF: text {len(text)} chars (<= 100,000)", len(text) <= 100_000)
calls["n"] = 0
title, text = common.pdf_to_text(make_pdf(500), max_chars=5_000)
check(f"char budget stops early ({calls['n']} pages read)", calls["n"] < 10 and len(text) <= 5_000)
print(f"peak memory for the 500-page PDF: {peak / 1e6:.1f} MB")
print(f"\n{ok} passed, {fail} failed")
sys.exit(1 if fail else 0)
