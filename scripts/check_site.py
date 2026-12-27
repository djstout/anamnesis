#!/usr/bin/env python3
"""Check the catalog before the site is deployed (standard library only).

    python3 scripts/check_site.py              # the catalog and index.html
    python3 scripts/check_site.py --network    # also ask GitHub and the Internet Archive that every link answers

Fails (exit 1) on:
  - books.json that does not parse, or a book missing a field its status needs;
  - a slug used twice, a cover file that is not in the repo, an edition or date in the wrong form;
  - a download link that is not in the book's own GitHub repository, or a size or page count in the wrong form;
  - index.html that is not what scripts/build.py makes from books.json (run python3 scripts/build.py).

Links that do not answer are reported as warnings, not failures, so a slow server never blocks a deploy; pass --strict
to fail on them too.
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

PUBLISHED = ["slug", "status", "title", "author", "authorSort", "year", "originalEdition", "category", "edition",
             "releaseDate", "cover", "rightsShort", "rightsScope", "rightsDetail", "summary", "why", "highlights",
             "accuracy", "epub", "pdf", "mobi", "githubUrl"]
UPCOMING = ["slug", "status", "title", "author", "year", "cover"]
SIZE = re.compile(r"\d+(\.\d+)? (KB|MB|GB)")


def check(data):
    errors, urls = [], []
    books = data.get("books")
    if not isinstance(books, list) or not books:
        return ["books.json has no list of books"], urls
    seen = set()
    for n, b in enumerate(books, 1):
        name = b.get("slug") or f"book {n}"
        need = PUBLISHED if b.get("status") == "published" else UPCOMING
        for k in need:
            if b.get(k) in (None, "", []):
                errors.append(f"{name}: no {k}")
        if b.get("slug") in seen:
            errors.append(f"{name}: slug used twice")
        seen.add(b.get("slug"))
        if b.get("cover") and not (ROOT / b["cover"]).is_file():
            errors.append(f"{name}: cover {b['cover']} is not in the repo")
        if b.get("status") != "published":
            continue
        if not re.fullmatch(r"\d+\.\d+", str(b.get("edition", ""))):
            errors.append(f"{name}: edition {b.get('edition')!r} is not like 1.0")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(b.get("releaseDate", ""))):
            errors.append(f"{name}: releaseDate {b.get('releaseDate')!r} is not YYYY-MM-DD")
        gh = str(b.get("githubUrl", "")).rstrip("/")
        if not re.fullmatch(r"https://github\.com/djstout/[\w.-]+", gh):
            errors.append(f"{name}: githubUrl {gh!r} is not a djstout repository")
        for kind in ("epub", "pdf", "mobi"):
            f = b.get(kind) or {}
            url = f.get("url", "")
            if not url.startswith(gh + "/releases/"):
                errors.append(f"{name}: {kind} link is not a release of {gh}")
            if not SIZE.fullmatch(str(f.get("size", ""))):
                errors.append(f"{name}: {kind} size {f.get('size')!r} is not like '1.2 MB'")
            urls.append((name, kind, url))
        if "pages" in (b.get("pdf") or {}) and not re.fullmatch(r"[\d,]+", str(b["pdf"]["pages"])):
            errors.append(f"{name}: pdf pages {b['pdf']['pages']!r}")
        urls += [(name, "github", gh)] + ([(name, "archive", b["archiveUrl"])] if b.get("archiveUrl") else [])
    return errors, urls


def answers(url):
    req = urllib.request.Request(url, method="HEAD", headers={"User-Agent": "anamnesis-site-check"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status < 400
    except urllib.error.HTTPError as e:
        return e.code in (403, 405, 429)        # servers that refuse HEAD or limit rates still have the file
    except Exception:
        return False


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--network", action="store_true")
    ap.add_argument("--strict", action="store_true")
    a = ap.parse_args()
    try:
        data = json.loads((ROOT / "books.json").read_text(encoding="utf-8"))
    except Exception as e:
        print(f"FAIL books.json: {e}")
        return 1
    errors, urls = check(data)

    import build
    if build.build_html(data) != (ROOT / "index.html").read_text(encoding="utf-8"):
        errors.append("index.html is out of date: run python3 scripts/build.py and commit it")

    warnings = []
    if a.network:
        with ThreadPoolExecutor(8) as ex:
            for (name, kind, url), ok in zip(urls, ex.map(lambda u: answers(u[2]), urls)):
                if not ok:
                    warnings.append(f"{name}: {kind} link does not answer: {url}")
    for w in warnings:
        print(f"warning {w}")
    for e in errors:
        print(f"FAIL {e}")
    n = sum(b.get("status") == "published" for b in data["books"])
    print(f"{len(data['books'])} books ({n} published): {len(errors)} errors, {len(warnings)} warnings"
          + (f", {len(urls)} links asked" if a.network else ""))
    return 1 if errors or (a.strict and warnings) else 0


if __name__ == "__main__":
    raise SystemExit(main())
