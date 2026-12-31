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
      count: "匹配 {a} 条 · 显示 {b} 条（下拉滚动）", all: "查看全部结果 →",
      kinds: {"主题": "主题", "清单项": "清单项", "子知识点": "子知识点",
              "文档": "文档", "代码": "代码"},
    },
    en: {
      none: "No results — try another keyword",
      count: "{a} matches · showing {b} (scroll)", all: "View all results →",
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
      entry._hay = normalize(
        `${entry.t} ${entry.p} ${entry.k} ${entry.te || ""} ` +
        `${entry.pe || ""} ${entry.d || ""} ${entry.de || ""}`);
      entry._title = normalize(entry.t);
      entry._titleEn = normalize(entry.te || entry.t);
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

  // Subtitle path, shortened to stage + item so it stays readable:
  // "清单 › 阶段 1 · 官方教程 › 表单与文件 › 22-…" -> "阶段 1 · 表单与文件".
  const shortPath = (path) => {
    const raw = String(path || "");
    if (raw.includes("›")) {
      const parts = raw.split("›").map((part) => part.trim());
      const stage = parts.find((part) => part.startsWith("阶段"));
      const last = parts[parts.length - 1];
      if (stage && last && stage !== last) {
        return `${stage.split("·")[0].trim()} › ${last}`;
      }
      return parts.slice(-2).join(" › ");
    }
    if (raw.includes("/")) {
      const parts = raw.split("/").filter(Boolean);
      return parts.slice(-2).join("/");
    }
    return raw;
  };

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
    const title = lang() === "en" ? entry._titleEn : entry._title;
    if (title.startsWith(terms[0])) return 0;
    if (title.includes(terms[0])) return 1;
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
    const matched = index
      .map((entry) => [rank(entry, terms), entry])
      .filter(([score]) => score >= 0)
      .sort((a, b) => a[0] - b[0])
      .map(([, entry]) => entry);
    const hits = matched.slice(0, 50);
    if (!hits.length) {
      const empty = document.createElement("p");
      empty.className = "search-empty";
      empty.textContent = t("none");
      box.appendChild(empty);
    }
    hits.forEach((entry) => {
      const en = lang() === "en";
      const link = document.createElement("a");
      link.className = "search-hit";
      link.href = resolve(en && entry.ue ? entry.ue : entry.u);
      const title = document.createElement("span");
      title.className = "search-hit-title";
      title.textContent = en && entry.te ? entry.te : entry.t;
      const meta = document.createElement("span");
      meta.className = "search-hit-meta";
      meta.textContent =
        `${t("kinds")[entry.k] || entry.k} · ` +
        shortPath(en && entry.pe ? entry.pe : entry.p);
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
      .replace("{a}", matched.length).replace("{b}", hits.length);
    box.appendChild(count);
    const all = document.createElement("a");
    all.className = "search-all";
    all.href = `${root}search/?q=${encodeURIComponent(input.value.trim())}`;
    all.textContent = t("all");
    box.appendChild(all);
    box.hidden = false;
    setActiveHit(hits.length ? 0 : -1);
  }

  input.addEventListener("input", render);
  input.addEventListener("focus", render);
  const initialQuery = new URLSearchParams(location.search).get("q");
  // On the index page (#q present) the page's own search box carries
  // the query; keep the header search empty instead of reopening
  // the dropdown over the results.
  if (initialQuery && !document.querySelector("#q")) {
    input.value = initialQuery; render();
  }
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
