# Reader's Editions — Collection Website

A fast, zero-dependency static website for GitHub Pages showcasing the **Reader's Editions** public-domain book collection (prepared by Daniel Stout II).

## Features

- **Pre-rendered static HTML (`index.html`)** generated from [`books.json`](books.json) — works seamlessly on GitHub Pages and when opened directly via `file://`.
- **Category filtering, live search, and sorting** (by Featured, Publication Year, Title, or Author).
- **Deep-linkable Book Detail Modal** (`#tertium-organum`, `#an-experiment-with-time`, etc.) showing full edition notes, what each edition adds, accuracy/proofreading summary, copyright details, and direct EPUB 3.4, 6 × 9″ PDF, GEDCOM, Archive.org, GitHub, and original scan links.
- **Paper / Evening Reading mode** toggle with warm archival paper (`#f6f2ea`), indigo (`#1b355c`), and antique gold (`#8b6324`) styling matching the editions themselves.
- **Web-optimized covers** (`600 × 900`, ~85–133 KB each in `covers/`).

## Adding or Updating a Book

1. Edit [`books.json`](books.json) with the new book's metadata (or promote an `in-progress` book to `published`).
2. Copy its optimized cover into `covers/<slug>.jpg` (or add its local path to `LOCAL_COVER_SOURCES` in `scripts/build.py` and run `--sync-covers`).
3. Rebuild `index.html`:
   ```sh
   python3 scripts/build.py
   ```
4. Preview locally:
   ```sh
   python3 -m http.server 8000
   ```
   Then open `http://localhost:8000` (or simply double-click `index.html`).

## Deploying to GitHub Pages

1. Create a public GitHub repo (e.g., `djstout/readers-editions`) and push `main`:
   ```sh
   gh repo create djstout/readers-editions --public --source=. --push
   ```
2. In GitHub → **Settings → Pages**, set **Source** to **GitHub Actions** (the included [`.github/workflows/deploy.yml`](.github/workflows/deploy.yml) deploys automatically on every push to `main`).
   - Alternatively, setting **Source** to **Deploy from a branch (`main` / `/root`)** works immediately too thanks to `.nojekyll` and pre-built `index.html`.
