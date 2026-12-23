(() => {
  const dataEl = document.getElementById("catalog-data");
  const catalog = dataEl ? JSON.parse(dataEl.textContent) : { books: [] };
  const booksBySlug = new Map(catalog.books.map((b) => [b.slug, b]));

  /* Theme toggle (Paper / Evening) */
  const root = document.documentElement;
  const themeBtn = document.getElementById("theme-toggle");
  const savedTheme = localStorage.getItem("readers-editions-theme");
  const prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  const initialTheme = savedTheme || (prefersDark ? "dark" : "light");

  function applyTheme(theme) {
    root.setAttribute("data-theme", theme);
    if (themeBtn) {
      themeBtn.setAttribute("aria-pressed", String(theme === "dark"));
      themeBtn.textContent = theme === "dark" ? "Paper Mode" : "Evening Mode";
    }
  }
  applyTheme(initialTheme);

  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      localStorage.setItem("readers-editions-theme", next);
      applyTheme(next);
    });
  }

  /* Filtering, Search & Sorting */
  const grid = document.getElementById("book-grid");
  const cards = grid ? Array.from(grid.querySelectorAll(".book-card")) : [];
  const pills = Array.from(document.querySelectorAll(".pill[data-category]"));
  const searchInput = document.getElementById("book-search");
  const sortSelect = document.getElementById("book-sort");
  const resultsMeta = document.getElementById("results-meta");
  const emptyState = document.getElementById("empty-state");

  let activeCategory = "all";

  function updateCatalogView() {
    const query = (searchInput ? searchInput.value : "").trim().toLowerCase();
    const sortBy = sortSelect ? sortSelect.value : "featured";

    const sorted = [...cards].sort((a, b) => {
      if (sortBy === "year-asc") return Number(a.dataset.year) - Number(b.dataset.year);
      if (sortBy === "year-desc") return Number(b.dataset.year) - Number(a.dataset.year);
      if (sortBy === "title") return a.dataset.title.localeCompare(b.dataset.title);
      if (sortBy === "author") return a.dataset.authorSort.localeCompare(b.dataset.authorSort);
      return Number(a.dataset.order) - Number(b.dataset.order);
    });

    let visibleCount = 0;
    for (const card of sorted) {
      grid.appendChild(card);
      const matchesCat = activeCategory === "all" || card.dataset.category === activeCategory;
      const matchesQuery = !query || card.dataset.search.includes(query);
      const show = matchesCat && matchesQuery;
      card.hidden = !show;
      if (show) visibleCount += 1;
    }

    if (resultsMeta) {
      const total = cards.length;
      resultsMeta.textContent =
        visibleCount === total
          ? `Showing all ${total} published editions`
          : `Showing ${visibleCount} of ${total} published editions`;
    }
    if (emptyState) {
      emptyState.hidden = visibleCount > 0;
    }
  }

  for (const pill of pills) {
    pill.addEventListener("click", () => {
      activeCategory = pill.dataset.category;
      for (const p of pills) {
        const active = p === pill;
        p.classList.toggle("is-active", active);
        p.setAttribute("aria-pressed", String(active));
      }
      updateCatalogView();
    });
  }

  if (searchInput) searchInput.addEventListener("input", updateCatalogView);
  if (sortSelect) sortSelect.addEventListener("change", updateCatalogView);

  /* Accessible Book Detail Modal */
  const backdrop = document.getElementById("modal-backdrop");
  const closeBtn = document.getElementById("modal-close");
  const modalContent = document.getElementById("modal-content");
  let lastTrigger = null;

  function escapeHtml(str) {
    return String(str ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function renderModal(book) {
    const downloads = [];
    if (book.epub) {
      downloads.push(
        `<a class="btn btn-primary" href="${escapeHtml(book.epub.url)}" target="_blank" rel="noopener">
          <span>Download EPUB</span>
          <span class="btn-meta">EPUB 3.4 · ${escapeHtml(book.epub.size)}</span>
        </a>`
      );
    }
    if (book.pdf) {
      const pdfPages = book.pdf.pages ? ` · ${Number(book.pdf.pages).toLocaleString()} pp.` : "";
      downloads.push(
        `<a class="btn btn-secondary" href="${escapeHtml(book.pdf.url)}" target="_blank" rel="noopener">
          <span>Download PDF</span>
          <span class="btn-meta">6×9″ · ${escapeHtml(book.pdf.size)}${escapeHtml(pdfPages)}</span>
        </a>`
      );
    }
    if (book.extra) {
      downloads.push(
        `<a class="btn btn-secondary" href="${escapeHtml(book.extra.url)}" target="_blank" rel="noopener">
          <span>Download ${escapeHtml(book.extra.label)}</span>
          <span class="btn-meta">${escapeHtml(book.extra.size)}</span>
        </a>`
      );
    }

    const extLinks = [];
    if (book.archiveUrl) {
      extLinks.push(
        `<a href="${escapeHtml(book.archiveUrl)}" target="_blank" rel="noopener">Archive.org Mirror ↗</a>`
      );
    }
    if (book.githubUrl) {
      extLinks.push(
        `<a href="${escapeHtml(book.githubUrl)}" target="_blank" rel="noopener">GitHub Repo (v${escapeHtml(book.edition)}) ↗</a>`
      );
    }
    if (book.originalScanUrl) {
      extLinks.push(
        `<a href="${escapeHtml(book.originalScanUrl)}" target="_blank" rel="noopener">${escapeHtml(book.originalScanLabel || "Original Scan")} ↗</a>`
      );
    }

    const highlightsHtml = (book.highlights || [])
      .map((item) => `<li>${escapeHtml(item)}</li>`)
      .join("");

    modalContent.innerHTML = `
      <div class="modal-layout">
        <div class="modal-cover-col">
          <div class="modal-cover-frame">
            <img src="${escapeHtml(book.cover)}" alt="Cover of ${escapeHtml(book.title)}">
          </div>
          <div class="modal-download-stack">
            ${downloads.join("")}
          </div>
        </div>
        <div class="modal-info-col">
          <div class="book-meta-row">
            <span class="tag-category">${escapeHtml(book.category)}</span>
            <span class="tag-sep">·</span>
            <span class="tag-rights">Reader's Edition ${escapeHtml(book.edition)}</span>
            <span class="tag-sep">·</span>
            <span class="tag-rights">${escapeHtml(book.rightsShort)}</span>
          </div>
          <h2 id="modal-title">${escapeHtml(book.title)}</h2>
          ${book.subtitle ? `<p class="modal-subtitle">${escapeHtml(book.subtitle)}</p>` : ""}
          <p class="modal-byline"><strong>${escapeHtml(book.author)}</strong>${book.contributors ? ` — ${escapeHtml(book.contributors)}` : ""}</p>
          <div class="modal-citation">
            <strong>Source Edition:</strong> ${escapeHtml(book.originalEdition)}
          </div>
          <div class="modal-block">
            <h3>About This Edition</h3>
            <p>${escapeHtml(book.why || book.summary)}</p>
          </div>
          ${highlightsHtml ? `
          <div class="modal-block">
            <h3>What This Edition Adds</h3>
            <ul class="modal-highlights">${highlightsHtml}</ul>
          </div>` : ""}
          ${book.accuracy ? `
          <div class="modal-block">
            <h3>Proofreading &amp; Accuracy</h3>
            <p>${escapeHtml(book.accuracy)}</p>
          </div>` : ""}
          <div class="modal-block">
            <h3>Rights &amp; Public Domain</h3>
            <p>${escapeHtml(book.rightsDetail)}</p>
          </div>
          <div class="modal-ext-links">
            ${extLinks.join("")}
          </div>
        </div>
      </div>
    `;
  }

  function openModal(slug, triggerEl, updateHash = true) {
    const book = booksBySlug.get(slug);
    if (!book || book.status !== "published" || !backdrop) return;
    lastTrigger = triggerEl || document.activeElement;
    renderModal(book);
    backdrop.hidden = false;
    document.body.style.overflow = "hidden";
    if (updateHash && window.location.hash !== `#${slug}`) {
      history.replaceState(null, "", `#${slug}`);
    }
    if (closeBtn) closeBtn.focus();
  }

  function closeModal() {
    if (!backdrop || backdrop.hidden) return;
    backdrop.hidden = true;
    document.body.style.overflow = "";
    if (window.location.hash) {
      history.replaceState(null, "", window.location.pathname + window.location.search);
    }
    if (lastTrigger && typeof lastTrigger.focus === "function") {
      lastTrigger.focus();
    }
  }

  document.addEventListener("click", (e) => {
    const trigger = e.target.closest("[data-open-book]");
    if (trigger) {
      e.preventDefault();
      openModal(trigger.dataset.openBook, trigger);
    }
  });

  if (closeBtn) closeBtn.addEventListener("click", closeModal);
  if (backdrop) {
    backdrop.addEventListener("click", (e) => {
      if (e.target === backdrop) closeModal();
    });
  }

  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
      closeModal();
      return;
    }
    if ((e.key === "Enter" || e.key === " ") && e.target.matches("[data-open-book]:not(button):not(a)")) {
      e.preventDefault();
      openModal(e.target.dataset.openBook, e.target);
    }
  });

  /* Support direct deep links like #tertium-organum */
  function openFromHash() {
    const slug = window.location.hash.replace(/^#/, "");
    if (slug && booksBySlug.has(slug)) {
      openModal(slug, null, false);
    }
  }
  window.addEventListener("hashchange", openFromHash);
  openFromHash();
})();
