"""Stage 1: pull feeds, keep items that mention AI and offensive activity."""
import re
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import date, datetime, timedelta
from email.utils import parsedate_to_datetime

from .common import (DRAFTS, ENTRIES, INBOX, LOW, clean_title, http_get, is_web_url, load_json, normalize_url, save_json,
                     seen_keys, sources, strip_tags, today, url_key)

NS = {"atom": "http://www.w3.org/2005/Atom", "content": "http://purl.org/rss/1.0/modules/content/"}


def _date(s):
    if not s:
        return None
    s = s.strip()
    try:
        return parsedate_to_datetime(s).date().isoformat()
    except Exception:
        pass
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00")).date().isoformat()
    except Exception:
        return s[:10] if re.match(r"\d{4}-\d{2}-\d{2}", s) else None


def parse_feed(xml_text):
    root = ET.fromstring(xml_text.encode("utf-8", errors="replace"))
    items = []
    for it in root.iter("item"):  # RSS 2.0
        items.append({
            "title": clean_title(it.findtext("title")),
            "url": (it.findtext("link") or "").strip(),
            "summary": strip_tags(it.findtext("description") or it.findtext("content:encoded", namespaces=NS) or "")[:1500],
            "published": _date(it.findtext("pubDate")),
        })
    for it in root.iter("{http://www.w3.org/2005/Atom}entry"):  # Atom (also arXiv)
        link = ""
        for l in it.findall("atom:link", NS):
            if l.get("rel") in (None, "alternate"):
                link = l.get("href", "")
                break
        items.append({
            "title": clean_title(it.findtext("atom:title", "", NS)),
            "url": link or (it.findtext("atom:id", "", NS) or "").strip(),
            "summary": strip_tags(it.findtext("atom:summary", "", NS) or it.findtext("atom:content", "", NS))[:1500],
            "published": _date(it.findtext("atom:published", "", NS) or it.findtext("atom:updated", "", NS)),
        })
    return items


def feed_url(feed):
    if feed["type"] == "arxiv":
        q = urllib.parse.urlencode({"search_query": feed["query"], "sortBy": "submittedDate",
                                    "sortOrder": "descending", "max_results": feed.get("max", 50)})
        return "https://export.arxiv.org/api/query?" + q
    return feed["url"]


def make_matcher(filters):
    exact = [re.compile(r"\b" + re.escape(t) + r"\b") for t in filters["ai_exact"]]
    ai = [re.compile(r"\b" + re.escape(t), re.I) for t in filters["ai_terms"]]
    off = [re.compile(r"\b" + re.escape(t), re.I) for t in filters["offense_terms"]]

    def match(text):
        ai_hits = [p.pattern for p in exact + ai if p.search(text)]
        off_hits = [p.pattern for p in off if p.search(text)]
        return (len(ai_hits) + len(off_hits)) if ai_hits and off_hits else 0
    return match


def entry_source_keys(entries_dir=None):
    """Keys of every source URL cited by an approved entry, including sources added to an entry by hand."""
    keys = set()
    for path in (entries_dir or ENTRIES).glob("*/*.json"):
        try:
            entry = load_json(path)
        except ValueError:
            continue
        keys.update(url_key(s["url"]) for s in entry.get("sources", []) if isinstance(s, dict) and s.get("url"))
    return keys


def known_keys():
    """Everything the collector must skip: seen or rejected items, items waiting in any folder, and every URL an
    entry already cites. Weekly runs overlap by a few days, so this is what stops one story being drafted twice."""
    keys = seen_keys() | entry_source_keys()
    for folder in (INBOX, DRAFTS, LOW):
        keys.update(p.stem for p in folder.glob("*.json"))
    return keys


def run(verbose=True, max_age_days=None):
    cfg = sources()
    match = make_matcher(cfg["filters"])
    max_age = max_age_days if max_age_days is not None else cfg["filters"].get("max_age_days", 60)
    cutoff = (date.today() - timedelta(days=max_age)).isoformat() if max_age else None
    known = known_keys()
    added, report = 0, []
    for feed in cfg["feeds"]:
        if not feed.get("enabled", True):
            continue
        try:
            text, _ = http_get(feed_url(feed), timeout=feed.get("timeout", 40))
            items = parse_feed(text)
        except Exception as e:
            report.append(f"  ! {feed['name']}: {type(e).__name__}: {e}")
            continue
        kept, refused = 0, 0
        for it in items:
            if not it["url"]:
                continue
            if not is_web_url(it["url"]):  # file:, UNC, data: or custom-protocol links are never stored
                refused += 1
                continue
            if cutoff and it.get("published") and it["published"] < cutoff:
                continue
            it["url"] = normalize_url(it["url"])
            score = match(it["title"] + "\n" + it["summary"])
            if not score:
                continue
            key = url_key(it["url"])
            if key in known:
                continue
            it.update({"key": key, "source": feed["name"], "trust": feed.get("trust", "F"),
                       "match_score": score, "collected": today()})
            save_json(INBOX / f"{key}.json", it)
            known.add(key)
            kept += 1
        added += kept
        note = f", {refused} non-http(s) link(s) refused" if refused else ""
        report.append(f"  {feed['name']}: {len(items)} items, {kept} new matches{note}")
    if verbose:
        print("Collect:")
        print("\n".join(report))
        print(f"  -> {added} new item(s) in the inbox")
    return added


def _in_domain(host, domains):
    """True if host is one of the domains or a subdomain of one: whole labels only, so 'notarxiv.org' is not arxiv.org."""
    return any(host == d or host.endswith("." + d) for d in domains)


def guess_trust(url):
    """Pre-fill an Admiralty reliability letter for a hand-added URL from its domain (reviewer confirms)."""
    host = (urllib.parse.urlparse(url).hostname or "").lower().rstrip(".")
    for feed in sources()["feeds"]:
        fh = urllib.parse.urlparse(feed.get("url", "")).hostname or ""
        if fh and (host == fh or _in_domain(host, [fh.removeprefix("www.")])):
            return feed.get("trust", "F")
    governments = ("gov", "mil", "gov.uk", "europa.eu", "gc.ca", "canada.ca")  # 'gov' and 'mil' are whole top-level domains
    if _in_domain(host, governments):
        return "A"
    vendors = ("anthropic.com", "openai.com", "google.com", "amazon.com", "amazon.science", "datadoghq.com",
               "zscaler.com", "checkpoint.com", "akamai.com", "censys.com", "microsoft.com", "deepmind.google", "mandiant.com",
               "crowdstrike.com", "paloaltonetworks.com", "talosintelligence.com", "proofpoint.com", "sentinelone.com",
               "recordedfuture.com", "eset.com", "kaspersky.com", "trendmicro.com", "sophos.com", "mitre.org")
    if _in_domain(host, vendors):
        return "B"
    if _in_domain(host, ("arxiv.org", "iacr.org")):
        return "C"
    if _in_domain(host, ("zerohedge.com",)):  # sensational aggregation: treat as a lead, find the primary source
        return "E"
    return "F"


def add_url(url, note=None, text=None, title=None, also=None):
    """Put one URL straight into the inbox (for reports you find yourself).

    text:  the document's text, when the URL can't be read automatically (PDF alerts, paywalls).
    also:  extra URLs that corroborate the same event; they become secondary sources, and any copy
           of them already collected is removed from the inbox so it isn't drafted twice.
    """
    from .common import html_to_text, mark_seen
    url = normalize_url(url)
    key = url_key(url)
    summary = ""
    if text:
        summary = text[:1500]
    else:
        try:
            from .common import fetch, is_pdf, pdf_to_text
            data, ctype = fetch(url, timeout=60)
            if is_pdf(data, ctype):
                t, body = pdf_to_text(data)
            else:
                t, body = html_to_text(http_get(url)[0])
            title = title or t
            summary = body[:1500]
        except Exception as e:
            print(f"  (could not read it now: {e})")
    also = [normalize_url(u) for u in (also or [])]
    for u in also:
        k = url_key(u)
        dup = INBOX / f"{k}.json"
        if dup.exists():
            dup.unlink()
            print(f"  removed the separately collected copy of {u} from the inbox")
        mark_seen(k)
    item = {"key": key, "url": url, "title": clean_title(title) or url, "summary": summary, "published": None,
            "source": urllib.parse.urlparse(url).hostname or "manual", "trust": guess_trust(url), "match_score": None,
            "collected": today(), "note": note, "text": text, "also": also}
    save_json(INBOX / f"{key}.json", item)
    return key
