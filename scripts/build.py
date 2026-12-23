#!/usr/bin/env python3
"""Generate static index.html from books.json for GitHub Pages.

Usage:
    python3 scripts/build.py                # rebuild index.html from books.json
    python3 scripts/build.py --sync-covers  # also re-optimize covers from ~/Projects/Readers Editions/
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
    "mysticism.jpg": Path.home() / "Projects/Readers Editions/Underhill - Mysticism (1930)/artwork/cover.jpg",
    "cosmic-consciousness.jpg": Path.home() / "Projects/Readers Editions/Bucke - Cosmic Consciousness (1905)/artwork/cover.jpg",
    "the-hidden-life-in-freemasonry.jpg": Path.home() / "Projects/Readers Editions/Leadbeater - The Hidden Life in Freemasonry (1926)/artwork/cover.jpg",
    "tertium-organum.jpg": Path.home() / "Projects/Readers Editions/Ouspensky - Tertium Organum (1922)/artwork/cover.jpg",
    "an-experiment-with-time.jpg": Path.home() / "Projects/Readers Editions/Dunne - An Experiment with Time (1929)/artwork/cover.jpg",
    "the-projection-of-the-astral-body.jpg": Path.home() / "Projects/Readers Editions/Muldoon & Carrington - The Projection of the Astral Body (1929)/artwork/cover.jpg",
    "stout-and-allied-families.jpg": Path.home() / "Projects/Stout & Allied Families/artwork/cover.jpg",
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


def render_book_card(book: dict, order: int) -> str:
    slug = esc(book["slug"])
    title = esc(book["title"])
    author = esc(book["author"])
    year = esc(book["year"])
    category = esc(book["category"])
    edition = esc(book["edition"])
    rights = esc(book["rightsShort"])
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

    epub_btn = ""
    if book.get("epub"):
        epub_btn = (
            f'<a class="btn btn-primary" href="{esc(book["epub"]["url"])}" '
            f'target="_blank" rel="noopener">EPUB</a>'
        )
    pdf_btn = ""
    if book.get("pdf"):
        pdf_btn = (
            f'<a class="btn btn-secondary" href="{esc(book["pdf"]["url"])}" '
            f'target="_blank" rel="noopener">PDF</a>'
        )
    extra_btn = ""
    if book.get("extra"):
        extra_btn = (
            f'<a class="btn btn-secondary" href="{esc(book["extra"]["url"])}" '
            f'target="_blank" rel="noopener">{esc(book["extra"]["label"])}</a>'
        )

    return f"""        <article class="book-card"
          data-order="{order}"
          data-category="{category}"
          data-year="{year}"
          data-title="{title}"
          data-author-sort="{esc(book.get('authorSort', book['author']))}"
          data-search="{search_blob}">
          <div class="book-cover-stage" data-open-book="{slug}" role="button" tabindex="0" aria-label="View details for {title}">
            <span class="edition-pill">v{edition} · {year}</span>
            <div class="cover-frame">
              <img src="{cover}" alt="Cover of {title} ({year} Reader's Edition)" width="600" height="900" loading="lazy">
            </div>
          </div>
          <div class="book-body">
            <div class="book-meta-row">
              <span class="tag-category">{category}</span>
              <span class="tag-sep">·</span>
              <span class="tag-rights">{rights}</span>
            </div>
            <h3 class="book-title">
              <button type="button" class="book-title-btn" data-open-book="{slug}">{title}</button>
            </h3>
            <p class="book-author">{author}</p>
            <p class="book-summary">{summary}</p>
            <div class="book-actions">
              {epub_btn}
              {pdf_btn}
              {extra_btn}
              <button type="button" class="btn btn-ghost" data-open-book="{slug}">Details →</button>
            </div>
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
            f'<img src="{esc(book["cover"])}" alt="Cover of {esc(book["title"])} ({esc(book["year"])} Reader\'s Edition)" width="600" height="900" loading="lazy">'
            f"</div>"
        )
    else:
        thumb_html = (
            f'<div class="upcoming-placeholder" aria-hidden="true">'
            f'{esc(book["title"])}'
            f'<span>{esc(book["year"])}</span>'
            f"</div>"
        )
    return f"""        <article class="upcoming-card">
          {thumb_html}
          <div>
            <span class="status-badge">In Preparation</span>
            <h3>{esc(book["title"])}</h3>
            <p class="book-author">{esc(book["author"])} ({esc(book["year"])})</p>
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
    pills_html = ['<button type="button" class="pill is-active" data-category="all" aria-pressed="true">All Editions</button>']
    for cat in categories:
        pills_html.append(
            f'<button type="button" class="pill" data-category="{esc(cat)}" aria-pressed="false">{esc(cat)}</button>'
        )

    cards_html = "\n".join(render_book_card(b, idx) for idx, b in enumerate(published))

    upcoming_section = ""
    if upcoming:
        upcoming_cards = "\n".join(render_upcoming_card(b) for b in upcoming)
        upcoming_section = f"""
    <section id="in-preparation" class="upcoming-section">
      <div class="container">
        <div class="section-header">
          <h2>In Preparation</h2>
          <p>Currently undergoing multi-OCR proofreading, typography recovery, and cover design.</p>
        </div>
        <div class="upcoming-grid">
{upcoming_cards}
        </div>
      </div>
    </section>"""

    total_pages = sum(int(b.get("pdf", {}).get("pages", 0)) for b in published)
    upcoming_stat = f'\n            <span><strong>{len(upcoming)}</strong> In Preparation</span>' if upcoming else ""
    eyebrow_html = (
        f'\n          <p class="hero-eyebrow">{esc(site["eyebrow"])}</p>'
        if site.get("eyebrow")
        else ""
    )
    embedded_json = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{esc(site["title"])} — Public-Domain Reader's Editions</title>
  <meta name="description" content="{esc(site["subtitle"])}">
  <meta property="og:title" content="{esc(site["title"])}">
  <meta property="og:description" content="{esc(site["subtitle"])}">
  <meta property="og:type" content="website">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,500;0,600;0,700;1,400;1,500&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
  <link rel="stylesheet" href="styles.css?v={asset_ver('styles.css')}">
</head>
<body>
  <header class="topbar">
    <div class="container topbar-inner">
      <a href="#top" class="brand-mark">
        <span class="brand-fleuron" aria-hidden="true">&#10086;</span>
        <span>{esc(site["title"])}</span>
      </a>
      <nav class="topbar-nav" aria-label="Primary">
        <a href="#catalog">Catalogue</a>
        <a href="#craft">How They're Made</a>
        <a href="https://github.com/{esc(site["githubUser"])}" target="_blank" rel="noopener">GitHub</a>
        <a href="{esc(site["archiveOrgSearch"])}" target="_blank" rel="noopener">Archive.org</a>
        <button type="button" id="theme-toggle" class="theme-toggle" aria-pressed="false">Evening Mode</button>
      </nav>
    </div>
  </header>

  <main id="top">
    <section class="hero">
      <div class="container">
        <div class="title-plate">{eyebrow_html}
          <h1>{esc(site["title"])}</h1>
          <div class="ornament-divider" aria-hidden="true">&#10086;</div>
          <p class="hero-subtitle">{esc(site["subtitle"])}</p>
          <div class="stats-strip" aria-label="Collection summary">
            <span><strong>{len(published)}</strong> Published Volumes</span>{upcoming_stat}
            <span><strong>{total_pages:,}</strong> Typeset Pages</span>
            <span><strong>EPUB 3.4</strong> &amp; <strong>6 × 9″ PDF</strong></span>
          </div>
        </div>
      </div>
    </section>

    <section id="catalog" class="controls-section" aria-label="Filter and search catalog">
      <div class="container">
        <div class="controls-bar">
          <div class="filter-pills" role="group" aria-label="Filter by subject">
            {" ".join(pills_html)}
          </div>
          <div class="search-sort">
            <label for="book-search" class="sr-only">Search books</label>
            <input type="search" id="book-search" class="search-input" placeholder="Search title, author, year…">
            <label for="book-sort" class="sr-only">Sort books</label>
            <select id="book-sort" class="sort-select">
              <option value="featured">Sort: Featured</option>
              <option value="year-asc">Year: Oldest first</option>
              <option value="year-desc">Year: Newest first</option>
              <option value="title">Title: A–Z</option>
              <option value="author">Author: A–Z</option>
            </select>
          </div>
        </div>
        <p id="results-meta" class="results-meta">Showing all {len(published)} published editions</p>
      </div>
    </section>

    <section class="catalog-section" aria-label="Published Reader's Editions">
      <div class="container">
        <div id="book-grid" class="book-grid">
{cards_html}
        </div>
        <div id="empty-state" class="empty-state" hidden>
          No editions match your current filter. Try clearing the search box or switching categories.
        </div>
      </div>
    </section>
{upcoming_section}

    <section id="craft" class="craft-section">
      <div class="container">
        <div class="section-header">
          <h2>How Every Edition Is Made</h2>
          <p>Non-destructive, reproducible builds checked against the original printed page.</p>
        </div>
        <div class="craft-grid">
          <div class="craft-item">
            <span class="craft-num">I.</span>
            <h3>Scan-Verified Proofreading</h3>
            <p>Each book starts from an untouched historical scan and is cross-checked word by word across multiple independent OCR readings and human transcriptions until automated worklists reach zero.</p>
          </div>
          <div class="craft-item">
            <span class="craft-num">II.</span>
            <h3>Recovered Typography &amp; Plates</h3>
            <p>Italics are recovered by measuring glyph slant directly from page scans, small-print passages by line pitch, footnotes linked bidirectionally, and plates cropped at full resolution in colour where printed.</p>
          </div>
          <div class="craft-item">
            <span class="craft-num">III.</span>
            <h3>Built for Real E-Readers</h3>
            <p>Every EPUB passes W3C EPUBCheck with zero errors, preserves original Roman and Arabic page numbers for citation, respects Day/Sepia/Dark themes, and is tested on phones and KOReader e-ink screens.</p>
          </div>
          <div class="craft-item">
            <span class="craft-num">IV.</span>
            <h3>Open &amp; Archival</h3>
            <p>Original scans remain untouched, every correction lives in transparent build scripts on GitHub, and finished EPUB and 6 × 9″ print-ready PDF editions are mirrored freely on Archive.org.</p>
          </div>
        </div>
      </div>
    </section>
  </main>

  <footer class="site-footer">
    <div class="container footer-inner">
      <div class="footer-colophon">
        <span class="footer-fleuron" aria-hidden="true">&#10086;</span>
        <span><strong>{esc(site["title"])}</strong> · Prepared by {esc(site["editor"])} · Public-domain editions freely downloadable.</span>
      </div>
      <div class="footer-links">
        <a href="https://github.com/{esc(site["githubUser"])}" target="_blank" rel="noopener">GitHub</a>
        <a href="{esc(site["archiveOrgSearch"])}" target="_blank" rel="noopener">Archive.org</a>
        <a href="#top">Back to top ↑</a>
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
        help="Re-optimize covers from local ~/Projects/Readers Editions/ folders before building",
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
