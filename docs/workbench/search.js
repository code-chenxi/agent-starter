/* Shared fuzzy search for every workbench page.
   Pages provide #site-search + #search-results and load this script
   with data-root pointing at the workbench root ("./", "../", ...).
   The index comes from an embedded #search-index node when present
   (homepage/board), otherwise it is fetched from search-index.json
   next to the workbench root. Result URLs in the index are stored
   root-relative ("./docs/...") and resolved against data-root. */
(() => {
  const script = document.currentScript;
  const root = (script && script.dataset.root) || "./";
  const input = document.querySelector("#site-search");
  const box = document.querySelector("#search-results");
  if (!input || !box) return;

  const STRINGS = {
    zh: {
      none: "没有找到，换个关键词试试",
      count: "索引 {a} 条 · 显示前 {b} 条",
      kinds: {"主题": "主题", "清单项": "清单项", "子知识点": "子知识点",
              "文档": "文档", "代码": "代码"},
    },
    en: {
      none: "No results — try another keyword",
      count: "{a} indexed · showing first {b}",
      kinds: {"主题": "Theme", "清单项": "Checklist", "子知识点": "Sub-topic",
              "文档": "Document", "代码": "Code"},
    },
  };
  const lang = () =>
    window.localStorage.getItem("workbench-lang") === "en" ? "en" : "zh";
  const t = (key) => STRINGS[lang()][key] || key;
  const normalize = (value) =>
    String(value || "").normalize("NFKC").trim().toLocaleLowerCase();

  let index = [];
  const prepare = (entries) => {
    index = Array.isArray(entries) ? entries : [];
    index.forEach((entry) => {
      entry._hay = normalize(`${entry.t} ${entry.p} ${entry.k}`);
      entry._title = normalize(entry.t);
    });
    if (normalize(input.value)) render();
  };
  const embedded = document.querySelector("#search-index");
  if (embedded) {
    try { prepare(JSON.parse(embedded.textContent || "[]")); }
    catch { prepare([]); }
  } else {
    fetch(`${root}search-index.json`)
      .then((res) => (res.ok ? res.json() : []))
      .then(prepare)
      .catch(() => prepare([]));
  }

  const resolve = (url) =>
    url.startsWith("./") ? root + url.slice(2) : url;

  // Fuzzy score: exact term hits rank first, then title substring,
  // then subsequence (fuzzy) match over the whole haystack.
  const subsequence = (needle, hay) => {
    let i = 0;
    for (const ch of hay) {
      if (ch === needle[i]) i += 1;
      if (i === needle.length) return true;
    }
    return needle.length === 0;
  };
  const rank = (entry, terms) => {
    if (entry._title.startsWith(terms[0])) return 0;
    if (entry._title.includes(terms[0])) return 1;
    if (terms.every((term) => entry._hay.includes(term))) return 2;
    if (terms.every((term) => subsequence(term, entry._hay))) return 3;
    return -1;
  };

  let activeHit = -1;
  const setActiveHit = (idx) => {
    const hits = [...box.querySelectorAll(".search-hit")];
    if (!hits.length) { activeHit = -1; return; }
    activeHit = ((idx % hits.length) + hits.length) % hits.length;
    hits.forEach((hit, i) => {
      hit.classList.toggle("is-active", i === activeHit);
      hit.setAttribute("aria-selected", i === activeHit ? "true" : "false");
    });
    hits[activeHit].scrollIntoView({ block: "nearest" });
  };

  function render() {
    const query = normalize(input.value);
    box.textContent = "";
    if (!query) { box.hidden = true; return; }
    const terms = query.split(/\s+/);
    const hits = index
      .map((entry) => [rank(entry, terms), entry])
      .filter(([score]) => score >= 0)
      .sort((a, b) => a[0] - b[0])
      .slice(0, 12)
      .map(([, entry]) => entry);
    if (!hits.length) {
      const empty = document.createElement("p");
      empty.className = "search-empty";
      empty.textContent = t("none");
      box.appendChild(empty);
    }
    hits.forEach((entry) => {
      const link = document.createElement("a");
      link.className = "search-hit";
      link.href = resolve(entry.u);
      const title = document.createElement("span");
      title.className = "search-hit-title";
      title.textContent = entry.t;
      const meta = document.createElement("span");
      meta.className = "search-hit-meta";
      meta.textContent = `${t("kinds")[entry.k] || entry.k} · ${entry.p}`;
      link.append(title, meta);
      link.addEventListener("mouseenter", () => {
        const all = [...box.querySelectorAll(".search-hit")];
        setActiveHit(all.indexOf(link));
      });
      box.appendChild(link);
    });
    const count = document.createElement("p");
    count.className = "search-count";
    count.textContent = t("count")
      .replace("{a}", index.length).replace("{b}", hits.length);
    box.appendChild(count);
    box.hidden = false;
    setActiveHit(hits.length ? 0 : -1);
  }

  input.addEventListener("input", render);
  input.addEventListener("focus", render);
  const initialQuery = new URLSearchParams(location.search).get("q");
  if (initialQuery) { input.value = initialQuery; render(); }
  document.addEventListener("click", (event) => {
    if (!event.target.closest(".header-search")) box.hidden = true;
  });
  input.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      box.hidden = true;
      input.blur();
    } else if (event.key === "ArrowDown") {
      event.preventDefault();
      if (box.hidden) render();
      else setActiveHit(activeHit + 1);
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setActiveHit(activeHit - 1);
    } else if (event.key === "Enter") {
      const hits = box.querySelectorAll(".search-hit");
      const target = hits[activeHit] || hits[0];
      if (target) {
        event.preventDefault();
        window.location.href = target.href;
      }
    }
  });
  document.addEventListener("keydown", (event) => {
    const target = event.target;
    const isTyping =
      target instanceof HTMLInputElement ||
      target instanceof HTMLTextAreaElement ||
      target instanceof HTMLSelectElement;
    if (event.key === "/" && !isTyping) {
      event.preventDefault();
      input.focus();
    }
  });
  document.addEventListener("workbench-lang", render);
})();
