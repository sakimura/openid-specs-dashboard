#!/usr/bin/env python3
"""Import the one-line spec descriptions from https://openid.net/developers/specs/.

    python3 crawler/import_descriptions.py              # add new entries to descriptions.json
    python3 crawler/import_descriptions.py --update     # also replace existing entries
    python3 crawler/import_descriptions.py --page FILE  # read a saved copy of the page

The page lists specs as `<li><a href="https://openid.net/specs/FILE">Title</a> – text</li>`.
Each link is mapped to a spec key the way the crawler does it (the filename stem without
its revision suffix); build_data.py resolves former names to the current key.

descriptions.json is the maintained source: once the dashboard replaces that page there
is nothing left to import from, so this is run by hand, and entries are edited directly.
Specs without an entry get a description from their document's Abstract instead.
Standard library only, like the crawler.
"""
import argparse
import html
import json
import os
import re
import sys
import urllib.parse

import build_data as b

PAGE_URL = "https://openid.net/developers/specs/"
DEFAULT_OUT = os.path.join(b.ROOT, "crawler", "descriptions.json")
MAX_PAGE_BYTES = 4 << 20
COMMENT = ("Short descriptions shown under each spec's name and in its detail panel. Keys are spec "
           "keys (filename stem without revision suffix), current or former. Values are plain text. "
           "Imported once from https://openid.net/developers/specs/ by import_descriptions.py and "
           "maintained here since. Specs without an entry use their document's Abstract.")

ITEM = re.compile(r"<li\b[^>]*>(.*?)</li>", re.S | re.I)
LINK = re.compile(r'\s*<a\s[^>]*href="([^"]+)"[^>]*>(.*?)</a>(.*)', re.S | re.I)
DASH = re.compile(r"^\s*(?:\([^)]*\)\s*)?[–—-]\s*")
READ_MORE = re.compile(r"\s*Read more\s*$", re.I)
# Some items end with the revision they link to, which the dashboard shows by itself.
MOST_RECENT = re.compile(r"\s+[–—-]\s+Most recent [^–—]*$", re.I)


def parse_page(text):
    """[(spec key, file, description or None, problem or None)] in page order."""
    out = []
    for li in ITEM.findall(text):
        m = LINK.match(li)
        if not m:
            continue
        href, _, rest = m.groups()
        u = urllib.parse.urlsplit(html.unescape(href))
        if u.hostname != "openid.net" or not u.path.startswith("/specs/"):
            continue
        name = u.path[len("/specs/"):]
        if not b.safe_name(name) or "." not in name:
            out.append((None, name, None, "not a spec file name"))
            continue
        stem, ext = name.rsplit(".", 1)
        if ext.lower() not in b.FORMATS:
            out.append((None, name, None, "not a spec format"))
            continue
        c = b.classify(stem)
        key = c[0] if c else stem
        rest = b.text_of(rest)
        d = DASH.match(rest)
        if not d:
            out.append((key, name, None, "no description" + (" (%r)" % rest if rest else "")))
            continue
        desc = MOST_RECENT.sub("", READ_MORE.sub("", rest[d.end():])).strip()
        desc = b._tidy(desc)
        desc = desc[:1].upper() + desc[1:]
        if len(desc) < 10:
            out.append((key, name, None, "description too short (%r)" % desc))
            continue
        out.append((key, name, desc, None))
    return out


def clean(text):
    """A description as the dashboard stores it: one line of plain text, at most
    MAX_DESCRIPTION characters. Returns None for anything else."""
    if not isinstance(text, str):
        return None
    text = b.WS.sub(" ", re.sub(r"[\x00-\x1f\x7f]", " ", text)).strip()
    if not text:
        return None
    return b.shorten(text, target=b.MAX_DESCRIPTION) if len(text) > b.MAX_DESCRIPTION else text


def load(path):
    if not os.path.exists(path):
        return {}
    with open(path, encoding="utf-8") as f:
        return {k: v for k, v in json.load(f).items() if not k.startswith("_")}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--page", help="a saved copy of the page instead of fetching it")
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--update", action="store_true", help="replace entries that already exist")
    args = ap.parse_args()

    if args.page:
        with open(args.page, encoding="utf-8", errors="replace") as f:
            text = f.read()
    else:
        text = b.http_get(PAGE_URL, max_bytes=MAX_PAGE_BYTES).decode("utf-8", "replace")

    existing = load(args.out)
    found, conflicts, skipped = {}, [], []
    for key, name, desc, problem in parse_page(text):
        if problem:
            skipped.append("%s: %s" % (name, problem))
            continue
        desc = clean(desc)
        if key in found:
            if desc != found[key]:
                conflicts.append("%s: kept the first, skipped %r (from %s)" % (key, desc, name))
            continue
        found[key] = desc

    result = dict(existing)
    added = replaced = 0
    for key, desc in found.items():
        if key not in existing:
            result[key] = desc
            added += 1
        elif args.update and existing[key] != desc:
            result[key] = desc
            replaced += 1

    data = {"_comment": COMMENT}
    data.update(sorted(result.items()))
    b.write_atomic(args.out, json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    print("%d descriptions: %d added, %d replaced -> %s" % (len(result), added, replaced, args.out),
          file=sys.stderr)
    for title, items in (("Listed on the page without a usable description", skipped),
                         ("Listed more than once with different descriptions", conflicts)):
        if items:
            print("\n%s:" % title, file=sys.stderr)
            for i in items:
                print("  " + i, file=sys.stderr)


if __name__ == "__main__":
    main()
