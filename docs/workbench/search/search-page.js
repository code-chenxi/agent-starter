/* Standalone search page: full search over search-index.json with
   type / stage / required filters and pagination. Also hosts the
   project-board tab (merged page): #board or ?tab=board opens it. */
(() => {
  const PER_PAGE = 20;
  const params = new URLSearchParams(location.search);
  const state = {
    q: params.get("q") || "",
    type: params.get("type") || "",
    stage: params.get("stage") || "",
    must: params.get("must") === "1",
    page: Math.max(1, parseInt(params.get("page") || "1", 10) || 1),
  };
  const qInput = document.querySelector("#q");
  const mustInput = document.querySelector("#must");
  const resultsEl = document.querySelector("#results");
  const countEl = document.querySelector("#result-count");
  const pagerEl = document.querySelector("#pager");
  let index = [];

  const normalize = (v) =>
    String(v || "").normalize("NFKC").trim().toLocaleLowerCase();
  const subsequence = (needle, hay) => {
    let i = 0;
    for (const ch of hay) {
      if (ch === needle[i]) i += 1;
      if (i === needle.length) return true;
    }
    return needle.length === 0;
  };
  const stageOf = (entry) => {
    const m = String(entry.u).match(/stage(\d)/) ||
      String(entry.p).match(/阶段\s*(\d)/);
    return m ? m[1] : "";
  };
  const resolve = (url) =>
    url.startsWith("./") ? "../" + url.slice(2) : url;

  function syncUrl() {
    const p = new URLSearchParams();
    if (state.q) p.set("q", state.q);
    if (state.type) p.set("type", state.type);
    if (state.stage) p.set("stage", state.stage);
    if (state.must) p.set("must", "1");
    if (state.page > 1) p.set("page", String(state.page));
    const qs = p.toString();
    history.replaceState(null, "", qs ? `?${qs}` : location.pathname);
  }

  function matched() {
    const terms = normalize(state.q).split(/\s+/).filter(Boolean);
    return index
      .map((entry) => {
        let score = 0;
        if (terms.length) {
          if (entry._title.startsWith(terms[0])) score = 0;
          else if (entry._title.includes(terms[0])) score = 1;
          else if (terms.every((t) => entry._hay.includes(t))) score = 2;
          else if (terms.every((t) => subsequence(t, entry._hay))) score = 3;
          else return null;
        }
        return [score, entry];
      })
      .filter(Boolean)
      .filter(([, e]) => !state.type || e.k === state.type)
      .filter(([, e]) => !state.stage || stageOf(e) === state.stage)
      .filter(([, e]) => !state.must || e.s)
      .sort((a, b) => a[0] - b[0])
      .map(([, e]) => e);
  }

  function render() {
    const hits = matched();
    const pages = Math.max(1, Math.ceil(hits.length / PER_PAGE));
    state.page = Math.min(state.page, pages);
    const start = (state.page - 1) * PER_PAGE;
    const pageHits = hits.slice(start, start + PER_PAGE);
    countEl.textContent = hits.length
      ? `匹配 ${hits.length} 条 · 第 ${state.page}/${pages} 页`
      : "没有匹配结果，换个关键词或放宽筛选。";
    resultsEl.textContent = "";
    pageHits.forEach((entry) => {
      const row = document.createElement("div");
      row.className = "result-row";
      const head = document.createElement("button");
      head.type = "button";
      head.className = "result-head";
      head.setAttribute("aria-expanded", "false");
      const chev = document.createElement("span");
      chev.className = "result-chev";
      chev.textContent = "›";
      head.appendChild(chev);
      const title = document.createElement("span");
      title.className = "result-title";
      title.textContent = entry.t;
      head.appendChild(title);
      if (entry.s) {
        const badge = document.createElement("span");
        badge.className = "req-badge";
        badge.textContent = "必学";
        head.appendChild(badge);
      }
      const detail = document.createElement("div");
      detail.className = "result-detail";
      detail.hidden = true;
      const stage = stageOf(entry);
      const rows = [
        ["路径", entry.p],
        ["类型", entry.k],
      ];
      if (stage) rows.push(["阶段", `阶段 ${stage}`]);
      if (entry.s) rows.push(["标记", "必学"]);
      rows.forEach(([label, value]) => {
        const line = document.createElement("div");
        line.className = "result-field";
        const k = document.createElement("span");
        k.className = "result-field-k";
        k.textContent = label;
        const v = document.createElement("span");
        v.textContent = value;
        line.append(k, v);
        detail.appendChild(line);
      });
      const open = document.createElement("a");
      open.className = "result-open";
      open.href = resolve(entry.u);
      open.textContent = "打开 →";
      detail.appendChild(open);
      head.addEventListener("click", () => {
        const openNow = detail.hidden;
        detail.hidden = !openNow;
        head.setAttribute("aria-expanded", String(openNow));
        row.classList.toggle("is-open", openNow);
      });
      row.append(head, detail);
      resultsEl.appendChild(row);
    });
    pagerEl.textContent = "";
    if (pages > 1) {
      const btn = (label, page, opts = {}) => {
        const b = document.createElement("button");
        b.type = "button";
        b.textContent = label;
        if (opts.on) b.className = "is-on";
        b.disabled = !!opts.disabled;
        b.addEventListener("click", () => {
          state.page = page;
          syncUrl();
          render();
          window.scrollTo({ top: 0, behavior: "smooth" });
        });
        pagerEl.appendChild(b);
      };
      btn("‹ 上一页", state.page - 1, { disabled: state.page <= 1 });
      const from = Math.max(1, state.page - 2);
      const to = Math.min(pages, from + 4);
      for (let p = from; p <= to; p += 1) {
        btn(String(p), p, { on: p === state.page });
      }
      btn("下一页 ›", state.page + 1, { disabled: state.page >= pages });
      const info = document.createElement("span");
      info.className = "pager-info";
      info.textContent = `共 ${pages} 页`;
      pagerEl.appendChild(info);
    }
  }

  function bindChips(attr, key) {
    document.querySelectorAll(`[data-${attr}]`).forEach((chip) => {
      chip.classList.toggle("is-on", chip.dataset[attr] === state[key]);
      chip.addEventListener("click", () => {
        state[key] = chip.dataset[attr];
        state.page = 1;
        document.querySelectorAll(`[data-${attr}]`).forEach((c) =>
          c.classList.toggle("is-on", c === chip));
        syncUrl();
        render();
      });
    });
  }
  bindChips("type", "type");
  bindChips("stage", "stage");
  qInput.value = state.q;
  mustInput.checked = state.must;
  let timer = null;
  qInput.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      state.q = qInput.value.trim();
      state.page = 1;
      syncUrl();
      render();
    }, 150);
  });
  mustInput.addEventListener("change", () => {
    state.must = mustInput.checked;
    state.page = 1;
    syncUrl();
    render();
  });

  fetch("../search-index.json")
    .then((res) => (res.ok ? res.json() : []))
    .then((entries) => {
      index = Array.isArray(entries) ? entries : [];
      index.forEach((e) => {
        e._hay = normalize(`${e.t} ${e.p} ${e.k}`);
        e._title = normalize(e.t);
      });
      render();
    })
    .catch(() => render());

  // Tabs: search / project board (merged page).
  const tabs = document.querySelectorAll("[data-tab]");
  function showTab(name) {
    tabs.forEach((t) =>
      t.classList.toggle("is-on", t.dataset.tab === name));
    document.querySelector("#tab-search").hidden = name !== "search";
    document.querySelector("#tab-board").hidden = name !== "board";
    if (name === "board") {
      history.replaceState(null, "", "#board");
    } else if (location.hash === "#board") {
      history.replaceState(null, "", location.pathname + location.search);
    }
  }
  tabs.forEach((t) =>
    t.addEventListener("click", () => showTab(t.dataset.tab)));
  if (location.hash === "#board" || params.get("tab") === "board") {
    showTab("board");
  }
  window.addEventListener("hashchange", () => {
    if (location.hash === "#board") showTab("board");
  });
})();
