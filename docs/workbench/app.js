(() => {
  const searchInput = document.querySelector("#workbench-search");
  const statusSelect = document.querySelector("#workbench-status");
  const countNode = document.querySelector("#filter-count");
  const emptyState = document.querySelector("#empty-state");
  const weekCards = Array.from(document.querySelectorAll(".week-card"));

  if (!searchInput || !statusSelect || !countNode || !emptyState) {
    return;
  }

  const normalize = (value) =>
    value.normalize("NFKC").trim().toLocaleLowerCase();

  const applyFilters = () => {
    const query = normalize(searchInput.value);
    const selectedStatus = statusSelect.value;
    let visibleCount = 0;

    weekCards.forEach((card) => {
      const statusMatches =
        selectedStatus === "all" ||
        card.dataset.weekStatus === selectedStatus;
      const searchText = card.dataset.search || "";
      const queryMatches = !query || searchText.includes(query);
      const visible = statusMatches && queryMatches;
      card.hidden = !visible;
      if (visible) {
        visibleCount += 1;
      }
    });

    countNode.textContent =
      `Showing ${visibleCount} of ${weekCards.length} weeks`;
    emptyState.hidden = visibleCount !== 0;
  };

  searchInput.addEventListener("input", applyFilters);
  statusSelect.addEventListener("change", applyFilters);

  document.addEventListener("keydown", (event) => {
    const target = event.target;
    const isTyping =
      target instanceof HTMLInputElement ||
      target instanceof HTMLTextAreaElement ||
      target instanceof HTMLSelectElement;
    if (event.key === "/" && !isTyping) {
      event.preventDefault();
      searchInput.focus();
    }
  });

  const themeToggle = document.querySelector("#theme-toggle");
  if (themeToggle) {
    const root = document.documentElement;
    const stored = window.localStorage.getItem("workbench-theme");
    if (stored === "dark" || stored === "light") {
      root.dataset.theme = stored;
    }
    const syncLabel = () => {
      const dark =
        root.dataset.theme === "dark" ||
        (!root.dataset.theme &&
          window.matchMedia("(prefers-color-scheme: dark)").matches);
      themeToggle.textContent = dark ? "浅色" : "深色";
    };
    themeToggle.addEventListener("click", () => {
      const dark =
        root.dataset.theme === "dark" ||
        (!root.dataset.theme &&
          window.matchMedia("(prefers-color-scheme: dark)").matches);
      root.dataset.theme = dark ? "light" : "dark";
      window.localStorage.setItem("workbench-theme", root.dataset.theme);
      syncLabel();
    });
    syncLabel();
  }

  applyFilters();
})();
