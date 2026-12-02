"""Checks for the run-3 fixes: decoded-byte PDF limits and title cleaning. Dummy data only, no network."""
import os
import sys
from pathlib import Path
import tracemalloc
import zlib

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # the repository root
from tracker import collect, common  # noqa: E402

ok = fail = 0


def check(name, cond):
    global ok, fail
    ok, fail = ok + bool(cond), fail + (not cond)
    print(("PASS " if cond else "FAIL ") + name)


def pdf_checks_available():
    """pypdf is optional, so the PDF checks skip without it. CI sets ACMT_REQUIRE_PYPDF=1 so they never skip there."""
    global fail
    try:
        import pypdf  # noqa: F401
        return True
    except ImportError:
        if os.environ.get("ACMT_REQUIRE_PYPDF"):
            fail += 1
            print("FAIL pypdf is required here (ACMT_REQUIRE_PYPDF is set) but is not installed")
        else:
            print("SKIP PDF checks: the optional pypdf library is not installed "
                  "(python -m pip install -r requirements.txt)")
        return False


def build(objs):
    out, offsets = bytearray(b"%PDF-1.4\n"), {}
    for n in sorted(objs):
        offsets[n] = len(out)
        out += b"%d 0 obj\n" % n + objs[n] + b"\nendobj\n"
    xref, size = len(out), max(objs) + 1
    out += b"xref\n0 %d\n0000000000 65535 f \n" % size
    out += b"".join(b"%010d 00000 n \n" % offsets.get(n, 0) for n in range(1, size))
    out += b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (size, xref)
    return bytes(out)


def flate(data):
    z = zlib.compress(data, 9)
    return b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(z) + z + b"\nendstream"


FONT = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"


def pages_pdf(contents):
    """One page per content bytes; each page has its own FlateDecode stream."""
    objs, kids, n = {1: b"<< /Type /Catalog /Pages 2 0 R >>", 3: FONT}, [], 4
    for c in contents:
        objs[n] = flate(c)
        objs[n + 1] = b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents %d 0 R >>" % n
        kids.append(b"%d 0 R" % (n + 1))
        n += 2
    objs[2] = b"<< /Type /Pages /Kids [" + b" ".join(kids) + b"] /Count %d >>" % len(contents)
    return build(objs)


def forms_pdf(k, size):
    """One page whose content invokes k distinct form XObjects, each decoding to `size` bytes of spaces."""
    objs = {1: b"<< /Type /Catalog /Pages 2 0 R >>", 3: FONT}
    xobj = []
    for i in range(k):
        n = 10 + i
        z = zlib.compress(b" " * size, 9)
        objs[n] = b"<< /Type /XObject /Subtype /Form /BBox [0 0 10 10] /Length %d /Filter /FlateDecode >>\nstream\n" % len(z) + z + b"\nendstream"
        xobj.append(b"/X%d %d 0 R" % (i, n))
    body = b"q " + b" ".join(b"/X%d Do" % i for i in range(k)) + b" Q"
    objs[4] = flate(body)
    objs[5] = (b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> /XObject << "
               + b" ".join(xobj) + b" >> >> /Contents 4 0 R >>")
    objs[2] = b"<< /Type /Pages /Kids [5 0 R] /Count 1 >>"
    return build(objs)


def run(raw, **kw):
    """(text or None, peak MB)."""
    tracemalloc.start()
    try:
        text = common.pdf_to_text(raw, **kw)[1]
    except RuntimeError:
        text = None
    peak = tracemalloc.get_traced_memory()[1] / 1e6
    tracemalloc.stop()
    return text, peak


TEXT = b"BT /F1 10 Tf 40 700 Td (Dummy report text for the tracker audit, page content.) Tj ET\n"

# Titles
padded = "Real report headline" + "\u2800" * 4000 + "HIDDEN-MARKER"
c = common.clean_title(padded)
check(f"blank-glyph padding removed and length capped ({len(c)} chars)", len(c) <= 301 and "\u2800" not in c)
c = common.clean_title("A\u202eB\u200bC\n  D\tE")
check("control and format characters removed, one line", c == "ABC D E")
long = " ".join(["word"] * 200)
check("long title cut on a word boundary with an ellipsis", common.clean_title(long).endswith("…") and len(common.clean_title(long)) <= 301)
t, _ = common.html_to_text("<html><head><title>Real page title</title></head><body><svg><title>facebook</title></svg>"
                           "<p>Body</p><svg><title>linkedin</title></svg></body></html>")
check(f"svg icon labels are not added to the page title ({t!r})", t == "Real page title")
t, body = common.html_to_text("<title>Unclosed title<p>Body text here</p><script>var x=1;</script>")
check(f"an unclosed <title> stops at the first block tag ({t!r})", t == "Unclosed title" and "Body text here" in body)

# Newer Python patch releases parse <title> and <textarea> as raw text, so an unclosed one could hide the page.
# Emulate that parser on any Python version by marking both as raw-text elements, then check the page still reads.
saved = common._TextExtractor.CDATA_CONTENT_ELEMENTS
common._TextExtractor.CDATA_CONTENT_ELEMENTS = tuple(saved) + ("title", "textarea")
try:
    t, body = common.html_to_text("<title>Unclosed title<p>Body text here</p><script>var x=1;</script>")
    check(f"raw-text <title> parser: unclosed title still ends at a block tag ({t!r})",
          t == "Unclosed title" and "Body text here" in body and "var x" not in body)
    t, body = common.html_to_text("<title>T</title><p>Before</p><textarea>Draft<p>After the box</p>")
    check("raw-text <textarea> parser: an unclosed box does not hide the rest", "After the box" in body and t == "T")
finally:
    common._TextExtractor.CDATA_CONTENT_ELEMENTS = saved
t, body = common.html_to_text("<title>T</title><p>Body</p>closing text after the last tag")
check("text after the last tag is kept", "closing text after the last tag" in body)
check("similar tag names are left alone", common._neutralise_raw_text_tags("<titlebar><Title x=1></TITLE>")
      == "<titlebar><acmt-title x=1></acmt-title>")
rss =("<rss><channel><item><title>  Headline \u2800\u2800\u2800 tail  </title><link>https://example.invalid/a</link>"
       "<description>AI exploit</description></item></channel></rss>")
check("RSS titles are cleaned at ingest", collect.parse_feed(rss)[0]["title"] == "Headline tail")

# PDF limits (need the optional pypdf library)
if pdf_checks_available():
    # Text-free pages, each with its own 3 MB stream (the verifier's surviving variant, scaled down)
    raw = pages_pdf([b" " * 3_000_000] * 40)
    print(f"  text-free fixture: {len(raw) / 1e3:.0f} KB compressed, 40 pages x 3 MB decoded")
    text, peak = run(raw)
    check(f"40 text-free pages stop early (peak {peak:.0f} MB, < 60 MB)", peak < 60)

    # One stream above the 4 MB per-stream limit is refused by pypdf, not decoded
    text, peak = run(pages_pdf([TEXT * 40, b" " * 20_000_000] + [TEXT * 40] * 5))
    check(f"a 20 MB stream is refused, other pages still read (peak {peak:.0f} MB)", text and "Dummy report" in text and peak < 30)

    # One page invoking 60 forms of 3 MB each: the 50-invocation limit applies
    text, peak = run(forms_pdf(60, 3_000_000))
    check(f"60 x 3 MB forms on one page stay bounded (peak {peak:.0f} MB, < 200 MB)", peak < 200)

    # Decoded-byte budget: pages with a little text but 3 MB of padding each
    old = common.PDF_DECODED_BUDGET
    common.PDF_DECODED_BUDGET = 10_000_000
    text, peak = run(pages_pdf([TEXT * 3 + b" " * 3_000_000] * 30))
    common.PDF_DECODED_BUDGET = old
    check(f"decoded-byte budget stops low-text pages (peak {peak:.0f} MB, < 40 MB)", peak < 40)

    # Normal PDFs still work
    text, _ = run(pages_pdf([TEXT * 40] * 5))
    check("normal 5-page PDF extracts", text and text.count("Dummy report") >= 5)

print(f"\n{ok} passed, {fail} failed")
sys.exit(1 if fail else 0)
