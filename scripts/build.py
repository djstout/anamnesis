#!/usr/bin/env python3
"""Generate static index.html from books.json for GitHub Pages.

Usage:
    python3 scripts/build.py                # rebuild index.html from books.json
    python3 scripts/build.py --sync-covers  # also re-optimize covers from ~/Projects/Anamnesis Editions/
"""

from __future__ import annotations

import argparse
import hashlib
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BOOKS_JSON = ROOT / "books.json"
INDEX_HTML = ROOT / "index.html"
COVERS_DIR = ROOT / "covers"

LOCAL_COVER_SOURCES = {
    "process-and-reality.jpg": Path.home() / "Projects/Anamnesis Editions/Whitehead - Process and Reality (1929)/artwork/cover.jpg",
    "mysticism.jpg": Path.home() / "Projects/Anamnesis Editions/Underhill - Mysticism (1930)/artwork/cover.jpg",
    "cosmic-consciousness.jpg": Path.home() / "Projects/Anamnesis Editions/Bucke - Cosmic Consciousness (1905)/artwork/cover.jpg",
    "the-hidden-life-in-freemasonry.jpg": Path.home() / "Projects/Anamnesis Editions/Leadbeater - The Hidden Life in Freemasonry (1926)/artwork/cover.jpg",
    "tertium-organum.jpg": Path.home() / "Projects/Anamnesis Editions/Ouspensky - Tertium Organum (1922)/artwork/cover.jpg",
    "an-experiment-with-time.jpg": Path.home() / "Projects/Anamnesis Editions/Dunne - An Experiment with Time (1929)/artwork/cover.jpg",
    "the-projection-of-the-astral-body.jpg": Path.home() / "Projects/Anamnesis Editions/Muldoon & Carrington - The Projection of the Astral Body (1929)/artwork/cover.jpg",
    "stout-and-allied-families.jpg": Path.home() / "Projects/Anamnesis Editions/Stout - Stout & Allied Families (1951)/artwork/cover.jpg",
    "the-idea-of-the-holy.jpg": Path.home() / "Projects/Anamnesis Editions/Otto - The Idea of the Holy (1923)/artwork/cover.jpg",
    "matter-and-memory.jpg": Path.home() / "Projects/Anamnesis Editions/Bergson - Matter and Memory (1911)/artwork/cover.jpg",
    "thirty-years-of-psychical-research.jpg": Path.home() / "Projects/Anamnesis Editions/Richet - Thirty Years of Psychical Research (1923)/artwork/cover.jpg",
    "space-time-and-deity.jpg": Path.home() / "Projects/Anamnesis Editions/Alexander - Space, Time, and Deity (1920)/artwork/cover.jpg",
}


def asset_ver(filename: str) -> str:
    path = ROOT / filename
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8] if path.is_file() else "1"


def esc(value: object) -> str:
    return html.escape(str(value or ""), quote=True)


def sync_covers() -> None:
    from PIL import Image

    COVERS_DIR.mkdir(parents=True, exist_ok=True)
    for filename, src in LOCAL_COVER_SOURCES.items():
        if not src.is_file():
            print(f"skip (missing): {src}")
            continue
        with Image.open(src) as im:
            im = im.convert("RGB").resize((600, 900), Image.Resampling.LANCZOS)
            dst = COVERS_DIR / filename
            im.save(dst, "JPEG", quality=86, optimize=True, progressive=True)
            print(f"synced {dst.name} ({dst.stat().st_size / 1024:.1f} KB)")


def render_book_item(book: dict, order: int) -> str:
    slug = esc(book["slug"])
    title = esc(book["title"])
    author = esc(book["author"])
    year = esc(book["year"])
    category = esc(book["category"])
    edition = esc(book["edition"])
    summary = esc(book["summary"])
    cover = esc(book["cover"])
    search_blob = esc(
        " ".join(
            str(x)
            for x in (
                book.get("title", ""),
                book.get("subtitle", ""),
                book.get("author", ""),
                book.get("contributors", ""),
                book.get("year", ""),
                book.get("category", ""),
                book.get("summary", ""),
            )
        ).lower()
    )

    actions: list[str] = []
    if book.get("epub"):
        actions.append(
            f'<a class="action-chip is-primary" href="{esc(book["epub"]["url"])}" target="_blank" rel="noopener">EPUB</a>'
        )
    if book.get("pdf"):
        actions.append(
            f'<a class="action-chip" href="{esc(book["pdf"]["url"])}" target="_blank" rel="noopener">PDF</a>'
        )
    if book.get("mobi"):
        actions.append(
            f'<a class="action-chip" href="{esc(book["mobi"]["url"])}" target="_blank" rel="noopener" '
            f'title="For a Kindle: its browser downloads this file">MOBI</a>'
        )
    if book.get("extra"):
        actions.append(
            f'<a class="action-chip" href="{esc(book["extra"]["url"])}" target="_blank" rel="noopener">GEDCOM</a>'
        )
    actions_html = "\n              ".join(actions)

    return f"""        <article class="book-item"
          data-order="{order}"
          data-category="{category}"
          data-year="{year}"
          data-title="{title}"
          data-author-sort="{esc(book.get('authorSort', book['author']))}"
          data-search="{search_blob}">
          <button type="button" class="book-cover-trigger" data-open-book="{slug}" aria-label="View edition details for {title}">
            <div class="cover-frame">
              <img src="{cover}" alt="Cover of {title} ({year} Anamnesis Edition)" width="600" height="900" loading="lazy">
            </div>
          </button>
          <div class="book-head">
            <div class="book-meta">
              <span class="meta-cat">{category}</span>
              <span aria-hidden="true">·</span>
              <span>{year}</span>
              <span aria-hidden="true">·</span>
              <span>v{edition}</span>
            </div>
            <h2 class="book-title">
              <button type="button" class="book-title-btn" data-open-book="{slug}">{title}</button>
            </h2>
            <p class="book-byline">{author}</p>
          </div>
          <p class="book-desc">{summary}</p>
          <div class="book-actions">
            {actions_html}
            <button type="button" class="action-notes" data-open-book="{slug}">Edition notes →</button>
          </div>
        </article>"""


def render_upcoming_card(book: dict) -> str:
    scan_link = ""
    if book.get("originalScanUrl"):
        scan_link = (
            f'<a href="{esc(book["originalScanUrl"])}" target="_blank" rel="noopener">'
            f'{esc(book.get("originalScanLabel", "Original Scan"))} ↗</a>'
        )
    if book.get("cover"):
        thumb_html = (
            f'<div class="upcoming-cover">'
            f'<img src="{esc(book["cover"])}" alt="Cover of {esc(book["title"])} ({esc(book["year"])} Anamnesis Edition)" width="600" height="900" loading="lazy">'
            f"</div>"
        )
    else:
        thumb_html = (
            f'<div class="upcoming-placeholder" aria-hidden="true">'
            f'{esc(book["title"])}'
            f"</div>"
        )
    return f"""        <article class="upcoming-card">
          {thumb_html}
          <div>
            <h3>{esc(book["title"])}</h3>
            <p class="book-byline">{esc(book["author"])} · {esc(book["year"])}</p>
            <p>{esc(book["summary"])}</p>
            {scan_link}
          </div>
        </article>"""


def build_html(data: dict) -> str:
    site = data["site"]
    books = data["books"]
    published = [b for b in books if b.get("status") == "published"]
    upcoming = [b for b in books if b.get("status") != "published"]

    categories = list(dict.fromkeys(b["category"] for b in published))
    tabs_html = [
        f'<button type="button" class="tab-btn is-active" data-category="all" aria-pressed="true">All ({len(published)})</button>'
    ]
    for cat in categories:
        count = sum(1 for b in published if b["category"] == cat)
        tabs_html.append(
            f'<button type="button" class="tab-btn" data-category="{esc(cat)}" aria-pressed="false">{esc(cat)} ({count})</button>'
        )

    cards_html = "\n".join(render_book_item(b, idx) for idx, b in enumerate(published))

    upcoming_section = ""
    if upcoming:
        upcoming_cards = "\n".join(render_upcoming_card(b) for b in upcoming)
        upcoming_section = f"""
    <section id="in-preparation" class="upcoming-section">
      <div class="container">
        <h2 class="upcoming-heading">In Preparation</h2>
        <div class="upcoming-grid">
{upcoming_cards}
        </div>
      </div>
    </section>"""

    total_pages = sum(int(b.get("pdf", {}).get("pages", 0)) for b in published)
    upcoming_inline = f" · {len(upcoming)} In Preparation" if upcoming else ""
    embedded_json = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(site["title"])} — Public-Domain Anamnesis Editions</title>
  <meta name="description" content="{esc(site["subtitle"])}">
  <meta property="og:title" content="{esc(site["title"])}">
  <meta property="og:description" content="{esc(site["subtitle"])}">
  <meta property="og:type" content="website">
  {f'<meta property="og:url" content="{esc(site["url"])}">' if site.get("url") else ""}
  {f'<link rel="canonical" href="{esc(site["url"])}">' if site.get("url") else ""}
  <link rel="icon" type="image/svg+xml" href="favicon.svg?v={asset_ver('favicon.svg')}">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,500;0,600;1,400;1,500&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="styles.css?v={asset_ver('styles.css')}">
</head>
<body>
  <header id="top">
    <div class="press-bar">
      <div class="container press-bar-inner">
        <span class="press-stats">{len(published)} Editions{upcoming_inline} · {total_pages:,} Pages · EPUB 3.4, Kindle MOBI &amp; 6×9″ PDF</span>
        <nav class="press-nav" aria-label="Primary">
          <a href="#about">About</a>
          <a href="https://github.com/{esc(site["githubUser"])}" target="_blank" rel="noopener">GitHub</a>
          <a href="{esc(site["archiveOrgSearch"])}" target="_blank" rel="noopener">Archive.org</a>
          <button type="button" id="theme-toggle" class="theme-toggle" aria-pressed="false">Evening Mode</button>
        </nav>
      </div>
    </div>

    <div class="masthead">
      <div class="container">
        <a href="#top" class="masthead-link" aria-label="{esc(site['title'])} home">
          <svg class="brand-emblem" viewBox="0 0 64 64" width="56" height="56" aria-hidden="true">
            <line class="emblem-gold-stroke" x1="32" y1="6.5" x2="32" y2="54.5" stroke-width="1.15" opacity="0.6"/>
            <circle class="emblem-gold-fill" cx="32" cy="5.5" r="1.75"/>
            <circle class="emblem-primary-stroke" cx="32" cy="29.5" r="20.5" fill="none" stroke-width="2"/>
            <circle class="emblem-gold-stroke" cx="32" cy="29.5" r="17.2" fill="none" stroke-width="0.85" opacity="0.65"/>
            <ellipse class="emblem-primary-stroke" cx="32" cy="29.5" rx="20.5" ry="7.2" transform="rotate(-26 32 29.5)" fill="none" stroke-width="1.45"/>
            <ellipse class="emblem-gold-stroke" cx="32" cy="29.5" rx="8.4" ry="20.5" transform="rotate(14 32 29.5)" fill="none" stroke-width="1.05" opacity="0.72"/>
            <circle class="emblem-knockout" cx="32" cy="29.5" r="7"/>
            <path class="emblem-gold-fill" d="M32 21.8 L33.4 27.6 L39.2 29.5 L33.4 31.4 L32 37.2 L30.6 31.4 L24.8 29.5 L30.6 27.6 Z"/>
            <path class="emblem-primary-fill" d="M27.4 24.9 L31.2 28.4 L36.6 34.1 L32.8 30.6 Z M36.6 24.9 L32.8 28.4 L27.4 34.1 L31.2 30.6 Z" opacity="0.88"/>
            <circle class="emblem-knockout" cx="32" cy="29.5" r="1.35"/>
            <line class="emblem-gold-stroke" x1="22" y1="54.5" x2="42" y2="54.5" stroke-width="1.5" stroke-linecap="round"/>
            <line class="emblem-primary-stroke" x1="17.5" y1="58" x2="46.5" y2="58" stroke-width="2.1" stroke-linecap="round"/>
          </svg>
          <h1 class="masthead-title">ANAMNESIS</h1>
          <span class="masthead-sub">BOOKS</span>
        </a>
        <p class="masthead-tagline">Public-domain books rebuilt from original page scans for phones, e-readers, and print.</p>
      </div>
    </div>
  </header>

  <main>
    <section id="catalog" class="catalog-controls" aria-label="Catalogue controls">
      <div class="container">
        <div class="controls-bar">
          <div class="filter-tabs" role="group" aria-label="Filter by subject">
            {" ".join(tabs_html)}
          </div>
          <div class="search-sort">
            <label for="book-search" class="sr-only">Search books</label>
            <span class="search-wrap">
              <svg class="search-icon" viewBox="0 0 16 16" width="14" height="14" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true">
                <circle cx="7" cy="7" r="4.8"/>
                <path d="M10.6 10.6 L14 14" stroke-linecap="round"/>
              </svg>
              <input type="search" id="book-search" class="search-input" placeholder="Search title, author, year…">
            </span>
            <label for="book-sort" class="sr-only">Sort books</label>
            <select id="book-sort" class="sort-select">
              <option value="featured">Featured</option>
              <option value="year-asc">Oldest first</option>
              <option value="year-desc">Newest first</option>
              <option value="title">Title A–Z</option>
              <option value="author">Author A–Z</option>
            </select>
          </div>
        </div>
      </div>
    </section>

    <section class="catalog-section" aria-label="Published Editions">
      <div class="container">
        <div id="book-grid" class="book-grid">
{cards_html}
        </div>
        <div id="empty-state" class="empty-state" hidden>
          No editions match that search. Try clearing the filter.
        </div>
      </div>
    </section>
{upcoming_section}

    <section id="about" class="about-section">
      <div class="container">
        <div class="about-layout">
          <div class="about-intro">
            <h2>How Every Edition Is Made</h2>
            <p>Each volume is rebuilt non-destructively from original historical scans—preserving the printed book's typography, notes, plates, and pagination for modern readers.</p>
          </div>
          <div class="principles-list">
            <div class="principle">
              <span class="principle-num">01</span>
              <h3>Scan-Verified Proofreading</h3>
              <p>Every page is read several times over, from the main scan and from other surviving copies of the book, by independent OCR engines; the readings are compared word by word, and every place where they disagree is settled by eye against the scan. Original spellings stay intact, and the few obvious misprints corrected are listed.</p>
            </div>
            <div class="principle">
              <span class="principle-num">02</span>
              <h3>Typography &amp; Plates Restored</h3>
              <p>Italics are recovered via glyph-slant analysis, small-print blocks by line pitch, footnotes linked bidirectionally, and plates cropped at full resolution in colour where printed.</p>
            </div>
            <div class="principle">
              <span class="principle-num">03</span>
              <h3>Built for Real E-Readers</h3>
              <p>Every EPUB 3.4 passes W3C EPUBCheck with zero errors, includes original Roman and Arabic page anchors for citation, and adapts cleanly to phones, Kobo, Apple Books, and KOReader. A MOBI of each edition downloads straight to a Kindle from its browser.</p>
            </div>
            <div class="principle">
              <span class="principle-num">04</span>
              <h3>Open &amp; Reproducible</h3>
              <p>Original scans remain untouched, every correction lives in open build scripts on GitHub, and finished EPUB and 6 × 9″ PDF editions are archived freely on Archive.org.</p>
            </div>
          </div>
        </div>
      </div>
    </section>
  </main>

  <footer class="site-footer">
    <div class="container footer-inner">
      <div class="footer-brand">
        <svg class="footer-emblem" viewBox="0 0 64 64" width="24" height="24" aria-hidden="true">
          <circle class="emblem-primary-stroke" cx="32" cy="29.5" r="20.5" fill="none" stroke-width="2.6"/>
          <ellipse class="emblem-primary-stroke" cx="32" cy="29.5" rx="20.5" ry="7.2" transform="rotate(-26 32 29.5)" fill="none" stroke-width="2"/>
          <ellipse class="emblem-gold-stroke" cx="32" cy="29.5" rx="8.4" ry="20.5" transform="rotate(14 32 29.5)" fill="none" stroke-width="1.6" opacity="0.8"/>
          <circle class="emblem-knockout" cx="32" cy="29.5" r="7.2"/>
          <path class="emblem-gold-fill" d="M32 21.6 L33.5 27.6 L39.5 29.5 L33.5 31.4 L32 37.4 L30.5 31.4 L24.5 29.5 L30.5 27.6 Z"/>
          <line class="emblem-primary-stroke" x1="18" y1="58" x2="46" y2="58" stroke-width="2.6" stroke-linecap="round"/>
        </svg>
        <span>{esc(site["title"])} · Free public-domain editions</span>
      </div>
      <div class="footer-links">
        <a href="https://github.com/{esc(site["githubUser"])}" target="_blank" rel="noopener">GitHub</a>
        <a href="{esc(site["archiveOrgSearch"])}" target="_blank" rel="noopener">Archive.org</a>
        <a href="#top">Top ↑</a>
      </div>
    </div>
  </footer>

  <div id="modal-backdrop" class="modal-backdrop" hidden role="dialog" aria-modal="true" aria-labelledby="modal-title">
    <div class="modal-panel">
      <button type="button" id="modal-close" class="modal-close" aria-label="Close details">&times;</button>
      <div id="modal-content"></div>
    </div>
  </div>

  <script id="catalog-data" type="application/json">{embedded_json}</script>
  <script src="app.js?v={asset_ver('app.js')}"></script>
</body>
</html>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Build static index.html from books.json")
    parser.add_argument(
        "--sync-covers",
        action="store_true",
        help="Re-optimize covers from local ~/Projects/Anamnesis Editions/ folders before building",
    )
    args = parser.parse_args()

    if args.sync_covers:
        sync_covers()

    data = json.loads(BOOKS_JSON.read_text(encoding="utf-8"))
    rendered = build_html(data)
    INDEX_HTML.write_text(rendered, encoding="utf-8")
    published = sum(1 for b in data["books"] if b.get("status") == "published")
    upcoming = len(data["books"]) - published
    print(f"Built {INDEX_HTML} ({published} published, {upcoming} in preparation)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
