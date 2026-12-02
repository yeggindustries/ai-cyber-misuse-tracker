"""Shared paths, settings and small helpers. Standard library only."""
import hashlib
import json
import os
import re
import unicodedata
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"            # working files (git-ignored)
INBOX = DATA / "inbox"          # collected, not yet classified
DRAFTS = DATA / "drafts"        # model-drafted entries waiting for review
LOW = DATA / "low_relevance"    # drafts the model judged out of scope
SEEN = DATA / "seen.json"       # url keys already handled (any stage)
REJECTED = DATA / "rejected.jsonl"
ENTRIES = ROOT / "entries"      # human-approved entries (committed, public)
DOCS = ROOT / "docs"            # generated tables, stats, exports

OLLAMA_URL = os.environ.get("ACMT_OLLAMA_URL", "http://127.0.0.1:11434")  # 127.0.0.1 avoids a ~2 s IPv6 delay on this PC
MODEL = os.environ.get("ACMT_MODEL", "daily")
NUM_CTX = int(os.environ.get("ACMT_NUM_CTX", "16384"))
RELEVANCE_MIN = float(os.environ.get("ACMT_RELEVANCE_MIN", "0.5"))
USER_AGENT = "ai-cyber-misuse-tracker/0.1 (research; +https://github.com/yeggindustries/ai-cyber-misuse-tracker)"

for d in (INBOX, DRAFTS, LOW, ENTRIES, DOCS):
    d.mkdir(parents=True, exist_ok=True)


def load_json(path, default=None):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except FileNotFoundError:
        return default


def save_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def taxonomy():
    return load_json(ROOT / "taxonomy.json")


def sources():
    return load_json(ROOT / "sources.json")


def normalize_url(url: str) -> str:
    url = url.strip()
    url = re.sub(r"#.*$", "", url)
    url = re.sub(r"[?&](utm_[^=&]+|ref|source)=[^&]*", "", url)
    return url.rstrip("/?&")


def is_web_url(url) -> bool:
    """True only for a plain http(s) link with a host, no whitespace or control characters, and a sane length.

    Feed publishers control item links, so every link is checked before it is stored, fetched or opened.
    This keeps out file:, UNC, data: and custom-protocol strings, and text that could hide what is printed.
    """
    if not isinstance(url, str) or not url or len(url) > 2048:
        return False
    if any(c.isspace() or unicodedata.category(c) in ("Cc", "Cf") for c in url):
        return False
    try:
        parts = urllib.parse.urlsplit(url)
        return parts.scheme.lower() in ("http", "https") and bool(parts.hostname)
    except ValueError:
        return False


def url_key(url: str) -> str:
    return hashlib.sha1(normalize_url(url).lower().encode()).hexdigest()[:16]


def seen_keys() -> set:
    return set(load_json(SEEN, []))


def mark_seen(*keys):
    s = seen_keys()
    s.update(keys)
    save_json(SEEN, sorted(s))


def today() -> str:
    return date.today().isoformat()


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def fetch(url: str, timeout=30, max_bytes=20_000_000) -> tuple[bytes, str]:
    """Return (raw bytes, content_type). Raises on HTTP errors and on anything that is not an http(s) link."""
    if not is_web_url(url):
        raise ValueError(f"refusing to fetch a non-http(s) link: {url[:100]!r}")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read(max_bytes), r.headers.get("Content-Type", "")


def is_pdf(raw: bytes, ctype: str = "") -> bool:
    return raw[:5] == b"%PDF-" or "application/pdf" in ctype.lower()


PDF_HELP = ("Reading PDFs needs the pypdf library. Install it once with:  python -m pip install --user \"pypdf>=7.2,<8\"\n"
            "  (or save the text yourself and use --text-file FILE.txt)")
PDF_UPGRADE_HELP = ("Reading PDFs needs pypdf 7.2 or later, but pypdf {version} is installed. Upgrade it with:  "
                    "python -m pip install --user --upgrade \"pypdf>=7.2,<8\"\n"
                    "  (or save the text yourself and use --text-file FILE.txt)")


def pdf_support() -> tuple[bool, str]:
    """(True, "") if a pypdf that pdf_to_text can use is installed; otherwise (False, what to install or upgrade).

    pdf_to_text needs pypdf.apply_configuration (7.2 or later) for its safety limits, so an older pypdf counts as
    unusable even though `import pypdf` works."""
    try:
        import pypdf
    except ImportError:
        return False, PDF_HELP
    try:
        from pypdf import apply_configuration  # noqa: F401
    except ImportError:
        return False, PDF_UPGRADE_HELP.format(version=getattr(pypdf, "__version__", "unknown"))
    return True, ""


_JUNK_LINE = re.compile(r"(?i)^(tlp:\s*\w+|\d{1,2}\s+\w+\s+\d{4}|\w+\s+\d{1,2},?\s+\d{4}|flash number|[A-Z]+-\d{6,}-\d+|"
                        r"page \d+|.*actionable cyber intelligence.*|product id.*|alert number.*)$")


def _guess_pdf_title(text: str) -> str:
    """First real heading in the first lines, skipping markings, dates and document numbers."""
    lines = [l.strip() for l in text.splitlines()[:40] if l.strip()]
    for i, line in enumerate(lines):
        if _JUNK_LINE.match(line) or len(line.split()) < 3:
            continue
        nxt = lines[i + 1] if i + 1 < len(lines) else ""
        if nxt and len(nxt.split()) <= 6 and not line.endswith(".") and nxt[:1].isupper() and not _JUNK_LINE.match(nxt):
            line = f"{line} {nxt}"  # a title wrapped onto a second line
        return line
    return ""


PDF_MAX_PAGES = 200             # reports worth tracking are far shorter; crafted PDFs can claim 100,000 pages
PDF_MAX_CHARS = 100_000         # the model only ever sees 24,000 characters
PDF_MAX_EMPTY_PAGES = 10        # stop after this many pages in a row that yield no text
PDF_DECODED_BUDGET = 200_000_000  # total decoded stream bytes pypdf may hold for one document
# Lower pypdf's per-stream limits (defaults: 75 MB per stream, 5,000 form invocations per page), so that one page
# can decode at most about 50 x 4 MB before the per-document budget above is checked again.
PDF_LIMITS = {
    "zlib_maximum_output_length": 4_000_000, "lzw_maximum_output_length": 4_000_000,
    "run_length_maximum_output_length": 4_000_000, "brotli_maximum_output_length": 4_000_000,
    "jbig2_maximum_output_length": 4_000_000, "array_based_stream_maximum_output_length": 4_000_000,
    "image_maximum_buffer_size": 4_000_000, "stream_decoding_work_maximum_length": 16_000_000,
    "xform_maximum_invocations_per_extraction": 50, "page_tree_maximum_entries": 10_000,
}


def _decoded_bytes(reader) -> int:
    """Decoded stream bytes pypdf is caching for this reader (best effort: 0 if pypdf internals change)."""
    total = 0
    try:
        for obj in list(reader.resolved_objects.values()):
            cached = getattr(obj, "decoded_self", None)
            total += len(getattr(cached, "_data", b"") or b"")
    except Exception:
        return 0
    return total


def _extract_pdf(raw, max_pages, max_chars):
    """Extract page text within the page, character, empty-page and decoded-byte budgets. Returns (title, pages, why)."""
    import io
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(raw))
    pages, total, empty, why = [], 0, 0, ""
    for i, page in enumerate(reader.pages):
        if i >= max_pages:
            why = f"page limit {max_pages}"
            break
        try:
            t = page.extract_text() or ""
        except MemoryError:
            why = "out of memory"
            break
        except Exception:  # includes pypdf LimitReachedError from the per-stream limits
            t = ""
        pages.append(t)
        total += len(t)
        empty = 0 if t.strip() else empty + 1
        if total >= max_chars:
            break
        if empty >= PDF_MAX_EMPTY_PAGES:
            why = f"{empty} pages in a row without text"
            break
        if _decoded_bytes(reader) > PDF_DECODED_BUDGET:
            why = "decoded-data budget reached"
            break
    title = ""
    try:
        title = (reader.metadata.title or "").strip() if reader.metadata else ""
    except Exception:
        pass
    return title, pages, why  # reader and page go out of scope here, so pypdf's caches can be freed


def pdf_to_text(raw: bytes, max_pages=PDF_MAX_PAGES, max_chars=PDF_MAX_CHARS) -> tuple[str, str]:
    """Return (title, text) from PDF bytes. Needs pypdf 7.2+; raises RuntimeError with install or upgrade help.

    Extraction runs under lowered pypdf limits and stops at max_pages pages, max_chars characters,
    PDF_MAX_EMPTY_PAGES pages in a row without text, or PDF_DECODED_BUDGET bytes of decoded data, so a crafted
    PDF cannot make the process decode and hold far more than the tracker will ever use.
    """
    usable, help_text = pdf_support()
    if not usable:
        raise RuntimeError(help_text)
    from pypdf import apply_configuration
    import gc
    with apply_configuration(**PDF_LIMITS):
        title, pages, _why = _extract_pdf(raw, max_pages, max_chars)
    gc.collect()  # pypdf's reader and page objects reference each other; free their cached streams now
    text = "\n\n".join(pages)[:max_chars]
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text).strip()
    if not title:
        title = _guess_pdf_title(text)
    if len(text) < 200:
        raise RuntimeError("The PDF has almost no extractable text (it may be scanned images). Use --text-file instead.")
    return title[:200], text


def http_get(url: str, timeout=30, max_bytes=3_000_000) -> tuple[str, str]:
    """Return (text, content_type). Raises on HTTP errors."""
    raw, ctype = fetch(url, timeout=timeout, max_bytes=max_bytes)
    charset = "utf-8"
    m = re.search(r"charset=([\w-]+)", ctype)
    if m:
        charset = m.group(1)
    return raw.decode(charset, errors="replace"), ctype


# Recent Python patch releases parse <title> and <textarea> as raw text up to the matching end tag, so an unclosed
# <title> would hide the rest of the page from the extractor. Renaming both tags before parsing keeps them ordinary
# elements on every Python version, and the extractor ends an unclosed title at the first block tag itself.
_RAW_TEXT_TAGS = re.compile(r"<(/?)(title|textarea)(?=[\s/>]|$)", re.I)
TITLE_TAG = "acmt-title"


def _neutralise_raw_text_tags(html: str) -> str:
    return _RAW_TEXT_TAGS.sub(lambda m: f"<{m.group(1)}acmt-{m.group(2).lower()}", html)


class _TextExtractor(HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "form", "aside", "iframe"}
    BLOCK = {"p", "div", "br", "li", "h1", "h2", "h3", "h4", "h5", "h6", "tr", "section", "article", "blockquote", "pre"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts, self.skip, self.title, self._in_title = [], 0, "", False

    def handle_starttag(self, tag, attrs):
        if tag in self.BLOCK or tag in self.SKIP:
            self._in_title = False  # an unclosed <title> must not swallow the page
        if tag in self.SKIP:
            self.skip += 1
        if tag == TITLE_TAG and not self.skip and not self.title:
            self._in_title = True  # only the first document title, never <svg><title> icon labels
        if tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.skip:
            self.skip -= 1
        if tag == TITLE_TAG:
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        elif not self.skip:
            self.parts.append(data)


def html_to_text(html: str) -> tuple[str, str]:
    """Return (title, readable text) from an HTML page."""
    p = _TextExtractor()
    try:
        p.feed(_neutralise_raw_text_tags(html))
        p.close()  # flush text the parser is still holding at the end of the page
    except Exception:
        pass
    text = "".join(p.parts)
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text).strip()
    return clean_title(p.title), text


TITLE_MAX = 300
_BLANK_GLYPHS = "ᅟᅠ⠀ㅤﾠ"  # characters that render as blank but are not whitespace


def clean_title(s, limit=TITLE_MAX) -> str:
    """A publisher's title, bounded and normalised: no control, format or blank-glyph characters, one line."""
    s = "".join(c for c in str(s or "") if c not in _BLANK_GLYPHS and unicodedata.category(c) not in ("Cc", "Cf")
                or c in "\t\n\r")
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= limit else s[:limit].rsplit(" ", 1)[0].rstrip(" ,;:-") + "…"


def strip_tags(s: str) -> str:
    return html_to_text(s or "")[1] if "<" in (s or "") else (s or "").strip()
