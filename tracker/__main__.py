"""AI Cyber Misuse Tracker agent.

    python -m tracker collect            pull feeds into data/inbox
    python -m tracker classify [-n N]    local model drafts entries into data/drafts
    python -m tracker add URL [--note]   queue one report you found yourself, and draft it now
    python -m tracker list [--low]       show drafts waiting for review
    python -m tracker show KEY           show one draft
    python -m tracker review [--low]     step through drafts: approve / edit / reject
    python -m tracker approve KEY [--force] [--notes TEXT]
    python -m tracker reject KEY [--reason TEXT]
    python -m tracker map [ID ...] [--all] [--redo]   draft framework mappings into data/mappings
    python -m tracker map --apply ID [...]            write reviewed mappings into entries
    python -m tracker render             rebuild docs/ from entries/
    python -m tracker run                collect + classify + render (the weekly job)
"""
import argparse
import sys

from . import classify, collect, render, review


def main(argv=None):
    ap = argparse.ArgumentParser(prog="tracker", description="AI Cyber Misuse Tracker agent")
    sub = ap.add_subparsers(dest="cmd", required=True)
    co = sub.add_parser("collect"); co.add_argument("--days", type=int, default=None, help="only items newer than this (default from sources.json)")
    c = sub.add_parser("classify"); c.add_argument("-n", type=int, default=None, help="classify at most N items")
    a = sub.add_parser("add"); a.add_argument("url", nargs="*"); a.add_argument("--note", default=None)
    a.add_argument("--file", help="text file with one URL per line (# comments allowed)")
    a.add_argument("--text-file", help="the report's text (.txt) or a PDF you downloaded (.pdf), for pages the agent can't read (one URL only)")
    a.add_argument("--title", help="title to use with --text-file")
    a.add_argument("--also", action="append", default=[], metavar="URL",
                   help="a corroborating source for the same event (repeatable)")
    l = sub.add_parser("list"); l.add_argument("--low", action="store_true", help="include low-relevance drafts")
    s = sub.add_parser("show"); s.add_argument("key")
    r = sub.add_parser("review"); r.add_argument("--low", action="store_true")
    ap_ = sub.add_parser("approve"); ap_.add_argument("key"); ap_.add_argument("--force", action="store_true"); ap_.add_argument("--notes")
    rj = sub.add_parser("reject"); rj.add_argument("key"); rj.add_argument("--reason", default="")
    mp = sub.add_parser("map", help="draft, review and apply AI governance framework mappings")
    mp.add_argument("ids", nargs="*", help="entry ids such as ACMT-2026-0042")
    mp.add_argument("--all", action="store_true", help="every entry without mappings")
    mp.add_argument("--redo", action="store_true", help="draft again even if a draft or mapping exists")
    mp.add_argument("--apply", action="store_true", help="write the reviewed drafts for the given ids into entries/")
    mp.add_argument("--sheet", action="store_true", help="rebuild the review sheet only")
    sub.add_parser("render")
    ct = sub.add_parser("catalogs", help="rebuild the ATT&CK and ATLAS id catalogs from MITRE release files you downloaded")
    ct.add_argument("--attack", metavar="FILE", help="enterprise-attack-<version>.json (STIX 2.1 bundle)")
    ct.add_argument("--atlas", metavar="FILE", help="ATLAS.yaml from mitre-atlas/atlas-data dist/")
    rn =sub.add_parser("run"); rn.add_argument("-n", type=int, default=None)
    args = ap.parse_args(argv)

    if args.cmd == "collect":
        collect.run(max_age_days=args.days)
    elif args.cmd == "classify":
        classify.run(limit=args.n)
    elif args.cmd == "add":
        from pathlib import Path
        from .common import INBOX, is_web_url
        bad = [u for u in list(args.url) + args.also if not is_web_url(u)]
        if bad:
            ap.error(f"only plain http(s) links are accepted: {', '.join(repr(u) for u in bad)}")
        urls = list(args.url)
        if args.file:
            lines = [l.split("#")[0].strip() for l in Path(args.file).read_text(encoding="utf-8").splitlines()]
            urls += [l for l in lines if is_web_url(l)]  # blank and comment lines drop out here
        if not urls:
            ap.error("give at least one URL, or --file")
        if (args.text_file or args.also) and len(urls) != 1:
            ap.error("--text-file and --also work with exactly one URL")
        text = None
        if args.text_file:
            tf = Path(args.text_file)
            if tf.suffix.lower() == ".pdf":  # a PDF you downloaded yourself
                from .common import pdf_to_text
                try:
                    pdf_title, text = pdf_to_text(tf.read_bytes())
                except RuntimeError as e:
                    ap.error(str(e))
                args.title = args.title or pdf_title
            else:
                text = tf.read_text(encoding="utf-8")
        keys = [collect.add_url(u, args.note, text=text, title=args.title, also=args.also) for u in urls]
        print(f"Queued {len(keys)} report(s); drafting now.")
        outs = classify.run(only=[INBOX / f"{k}.json" for k in keys])
        if len(outs) == 1:
            review.show(outs[0])
        else:
            print("Review them with: python -m tracker review")
    elif args.cmd == "list":
        review.listing(args.low)
    elif args.cmd == "show":
        review.show(review.find(args.key))
    elif args.cmd == "review":
        review.interactive(args.low)
    elif args.cmd == "approve":
        review.approve(args.key, force=args.force, notes=args.notes)
    elif args.cmd == "reject":
        review.reject(args.key, args.reason)
    elif args.cmd == "map":
        from . import frameworks
        if args.sheet:
            print(f"Review sheet: {frameworks.write_sheet()}")
        elif args.apply:
            if not args.ids:
                ap.error("--apply needs the entry ids you reviewed")
            applied = frameworks.apply(args.ids)
            missed = [i for i in args.ids if i not in applied]
            if missed:  # exit non-zero so a chained render or commit does not run on a refused mapping
                print(f"Not applied: {', '.join(missed)}", file=sys.stderr)
                return 1
        else:
            if not args.ids and not args.all:
                ap.error("give entry ids, or --all")
            n = frameworks.draft(None if args.all else args.ids, redo=args.redo)
            print(f"Drafted {n}. Review: {frameworks.MAPPINGS / 'REVIEW.md'}")
    elif args.cmd == "render":
        render.run()
    elif args.cmd == "catalogs":
        if not (args.attack or args.atlas):
            ap.error("give --attack and/or --atlas")
        from . import catalogs
        catalogs.rebuild(args.attack, args.atlas)
    elif args.cmd == "run":
        collect.run()
        classify.run(limit=args.n)
        render.run()
        n = len(review.drafts())
        print(f"\n{n} draft(s) waiting for your review: python -m tracker review")
    return 0


if __name__ == "__main__":
    sys.exit(main())
