# Anamnesis

A fast, zero-dependency static website for GitHub Pages showcasing **Anamnesis** — a collection of public-domain Anamnesis Editions prepared by Daniel Stout II.

## Features

- **Pre-rendered static HTML (`index.html`)** generated from [`books.json`](books.json) — works seamlessly on GitHub Pages and when opened directly via `file://`.
- **Category filtering, live search, and sorting** (by Featured, Publication Year, Title, or Author), with a remembered one- to four-column catalogue layout.
- **Deep-linkable Book Detail Modal** (`#tertium-organum`, `#an-experiment-with-time`, etc.) showing full edition notes, what each edition adds, accuracy/proofreading summary, copyright details, and direct EPUB 3.4, 6 × 9″ PDF, GEDCOM, Archive.org, GitHub, and original scan links.
- **Paper / Evening Reading mode** toggle with warm archival paper (`#f6f2ea`), indigo (`#1b355c`), and antique gold (`#8b6324`) styling matching the editions themselves. Wide-gamut displays use Display P3, with sRGB colors available on other screens.
- **Web-optimized covers** (`600 × 900`, ~85–133 KB each in `covers/`).

## Adding or Updating a Book

1. Edit [`books.json`](books.json) with the new book's metadata (or promote an `in-progress` book to `published`).
2. Copy its optimized cover into `covers/<slug>.jpg` (or add its local path to `LOCAL_COVER_SOURCES` in `scripts/build.py` and run `--sync-covers`).
3. Rebuild `index.html`:
   ```sh
   python3 scripts/build.py
   ```
4. Check it (the deploy runs the same check and stops on any failure):
   ```sh
   python3 scripts/check_site.py --network
   ```
5. Preview locally:
   ```sh
   python3 -m http.server 8000
   ```
   Then open `http://localhost:8000` (or simply double-click `index.html`).

## Live Site

**https://anamnesisbooks.org**

## Deploying to GitHub Pages

Pushes to `main` automatically deploy via [`.github/workflows/deploy.yml`](.github/workflows/deploy.yml) (with `.nojekyll` and pre-built `index.html`).
