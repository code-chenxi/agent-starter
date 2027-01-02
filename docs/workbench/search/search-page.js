/* Standalone search page: full search over search-index.json with
   type / stage / required filters and pagination. Also hosts the
   project-board tab (merged page): #board or ?tab=board opens it. */
(() => {
  const PER_PAGE = 20; // default page size
  const PAGE_SIZES = [10, 20, 50];
  const TYPE_CLASS = {
    "清单项": "type-checklist",
    "子知识点": "type-point",
    "文档": "type-doc",
    "代码": "type-code",
    "主题": "type-topic",
  };
  const STRINGS = {
    zh: {kinds: {"清单项":"清单项","子知识点":"子知识点","文档":"文档",
      "代码":"代码","主题":"主题"},
      stages: {fastapi:"阶段 1 FastAPI 学习",app:"阶段 2 项目实战",
      agent:"阶段 3 Agent 开发",frontend:"阶段 4 前端开发",
      "0":"阶段 0 Python 学习","4":"配套知识"},
      all:"全部",type:"类型",stage:"阶段",must:"只看必学",index:"索引",
      ph:"输入关键词，搜全部清单、子知识点、文档、代码…",
      cols:["","标题","类型","阶段","必学","操作"],required:"必学",
      open:"打开",summary:"摘要",path:"路径",empty:"暂无数据",
      expand:"展开详情",loading:"正在加载索引…",perPage:"条/页",perPageLabel:"每页条数",
      prev:"上一页",next:"下一页",
      count:(n)=>n?`匹配 ${n} 条`:"没有匹配结果，换个关键词或放宽筛选。",
      total:(n,a,b)=>n?`共 ${n} 条 · 第 ${a}–${b} 条`:"共 0 条"},
    en: {kinds: {"清单项":"Checklist","子知识点":"Sub-topic",
      "文档":"Document","代码":"Code","主题":"Theme"},
      stages: {fastapi:"Stage 1 · FastAPI",app:"Stage 2 · Project Practice",
      agent:"Stage 3 · Agent Development",frontend:"Stage 4 · Frontend",
      "0":"Stage 0 · Python","4":"Companion topics"},
      all:"All",type:"Type",stage:"Stage",must:"Required only",
      index:"Index",
      ph:"Search checklist, sub-topics, docs and code…",
      cols:["","Title","Type","Stage","Required","Action"],
      required:"Required",open:"Open",summary:"Summary",path:"Path",
      empty:"No data",expand:"Expand details",loading:"Loading index…",perPage:"/ page",
      perPageLabel:"Results per page",prev:"Previous page",
      next:"Next page",
      count:(n)=>n?`${n} matches`
        :"No matches — try another keyword or loosen the filters.",
      total:(n,a,b)=>n?`${n} total · showing ${a}–${b}`:"0 total"},
  };
  const lang = () =>
    localStorage.getItem("workbench-lang") === "en" ? "en" : "zh";
  const t = () => STRINGS[lang()];
  const params = new URLSearchParams(location.search);
  const state = {
    q: params.get("q") || "",
    type: params.get("type") || "",
    stage: params.get("stage") || "",
    must: params.get("must") === "1",
    page: Math.max(1, parseInt(params.get("page") || "1", 10) || 1),
    perPage: PAGE_SIZES.includes(parseInt(params.get("size"), 10))
      ? parseInt(params.get("size"), 10)
      : PER_PAGE,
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
    if (/stages\/app\/|code\/app\//.test(String(entry.u)) ||
        /阶段 2 项目实战|app-lab/.test(String(entry.p))) {
      return "app";
    }
    if (/stages\/agent\/|code\/agent\//.test(String(entry.u)) ||
        /阶段 3 Agent 开发|agent-lab/.test(String(entry.p))) {
      return "agent";
    }
    if (/stages\/frontend\/|code\/frontend\/|react-lab/.test(String(entry.u)) ||
        /阶段 4 前端开发/.test(String(entry.p))) {
      return "frontend";
    }
    if (/stages\/stage4\/|code\/stage4\//.test(String(entry.u)) || /配套知识|companion-lab/.test(String(entry.p))) {
      return "4";
    }
    if (/howto/.test(String(entry.u)) || /如何操作/.test(String(entry.p))) {
      return "fastapi";
    }
    const m = String(entry.u).match(/stage(\d)/) ||
      String(entry.p).match(/阶段\s*(\d)/);
    if (!m) return "";
    return m[1] === "0" || m[1] === "4" ? m[1] : "fastapi";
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
    if (state.perPage !== PER_PAGE) p.set("size", String(state.perPage));
    const qs = p.toString();
    history.replaceState(null, "", qs ? `?${qs}` : location.pathname);
  }

  function matched() {
    const terms = normalize(state.q).split(/\s+/).filter(Boolean);
    return index
      .map((entry) => {
        let score = 0;
        if (terms.length) {
          const title = lang() === "en" ? entry._titleEn : entry._title;
          if (title.startsWith(terms[0])) score = 0;
          else if (title.includes(terms[0])) score = 1;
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
    resultsEl.removeAttribute("aria-busy");
    const hits = matched();
    const pages = Math.max(1, Math.ceil(hits.length / state.perPage));
    state.page = Math.min(state.page, pages);
    const start = (state.page - 1) * state.perPage;
    const pageHits = hits.slice(start, start + state.perPage);
    countEl.textContent = t().count(hits.length);

    // Admin-style table: 标题 / 类型 / 阶段 / 必学 / 操作, with an
    // expandable detail row (full path) under each result.
    resultsEl.textContent = "";
    const wrap = document.createElement("div");
    wrap.className = "table-wrap";
    const table = document.createElement("table");
    table.className = "result-table";
    const thead = document.createElement("thead");
    const headRow = document.createElement("tr");
    t().cols.forEach((label) => {
      const th = document.createElement("th");
      th.scope = "col";
      th.textContent = label;
      headRow.appendChild(th);
    });
    thead.appendChild(headRow);
    table.appendChild(thead);
    const tbody = document.createElement("tbody");

    if (!pageHits.length) {
      const tr = document.createElement("tr");
      const td = document.createElement("td");
      td.colSpan = 6;
      td.className = "table-empty";
      td.textContent = t().empty;
      tr.appendChild(td);
      tbody.appendChild(tr);
    }

    pageHits.forEach((entry) => {
      const stage = stageOf(entry);
      const tr = document.createElement("tr");
      tr.className = "result-row";

      const expandTd = document.createElement("td");
      expandTd.className = "col-expand";
      const expandBtn = document.createElement("button");
      expandBtn.type = "button";
      expandBtn.className = "row-expand";
      expandBtn.textContent = "›";
      expandBtn.setAttribute("aria-expanded", "false");
      expandBtn.setAttribute("aria-label", t().expand);
      expandTd.appendChild(expandBtn);
      tr.appendChild(expandTd);

      const titleTd = document.createElement("td");
      titleTd.className = "col-title";
      const title = document.createElement("span");
      title.className = "result-title";
      title.textContent = lang() === "en" && entry.te
        ? entry.te : entry.t;
      title.title = title.textContent;
      titleTd.appendChild(title);
      tr.appendChild(titleTd);

      const typeTd = document.createElement("td");
      typeTd.className = "col-type";
      const tag = document.createElement("span");
      tag.className = `type-tag ${TYPE_CLASS[entry.k] || "type-topic"}`;
      tag.textContent = t().kinds[entry.k] || entry.k;
      typeTd.appendChild(tag);
      tr.appendChild(typeTd);

      const stageTd = document.createElement("td");
      stageTd.className = "col-stage";
      stageTd.textContent = t().stages[stage] || "—";
      tr.appendChild(stageTd);

      const mustTd = document.createElement("td");
      mustTd.className = "col-must";
      if (entry.s) {
        const badge = document.createElement("span");
        badge.className = "req-badge";
        badge.textContent = t().required;
        mustTd.appendChild(badge);
      } else {
        mustTd.textContent = "—";
        mustTd.classList.add("is-empty");
      }
      tr.appendChild(mustTd);

      const actionTd = document.createElement("td");
      actionTd.className = "col-action";
      const open = document.createElement("a");
      open.className = "result-open";
      open.href = resolve(lang() === "en" && entry.ue
        ? entry.ue : entry.u);
      open.textContent = t().open;
      actionTd.appendChild(open);
      tr.appendChild(actionTd);
      tbody.appendChild(tr);

      const detailTr = document.createElement("tr");
      detailTr.className = "result-detail-row";
      detailTr.hidden = true;
      const detailTd = document.createElement("td");
      detailTd.colSpan = 6;
      // Detail: content summary + path only. Type/stage/required
      // already have their own columns, so do not repeat them.
      const fields = [];
      const en = lang() === "en";
      const desc = en && entry.de ? entry.de : entry.d;
      if (desc) fields.push([t().summary, desc]);
      fields.push([t().path, en && entry.pe ? entry.pe : entry.p]);
      fields.forEach(([label, value]) => {
        const line = document.createElement("div");
        line.className = "result-field";
        const k = document.createElement("span");
        k.className = "result-field-k";
        k.textContent = label;
        const v = document.createElement("span");
        v.textContent = value;
        line.append(k, v);
        detailTd.appendChild(line);
      });
      detailTr.appendChild(detailTd);
      tbody.appendChild(detailTr);

      const toggle = () => {
        const openNow = detailTr.hidden;
        detailTr.hidden = !openNow;
        expandBtn.setAttribute("aria-expanded", String(openNow));
        tr.classList.toggle("is-open", openNow);
      };
      expandBtn.addEventListener("click", (event) => {
        event.stopPropagation();
        toggle();
      });
      tr.addEventListener("click", (event) => {
        if (event.target.closest("a")) return;
        toggle();
      });
    });
    table.appendChild(tbody);
    wrap.appendChild(table);
    resultsEl.appendChild(wrap);

    // Admin pager: total/range, page-size selector, prev/next and
    // page numbers with ellipsis.
    pagerEl.textContent = "";
    const total = document.createElement("span");
    total.className = "pager-total";
    total.textContent = t().total(
      hits.length, start + 1, start + pageHits.length);
    pagerEl.appendChild(total);

    const sizeWrap = document.createElement("label");
    sizeWrap.className = "pager-size";
    const sizeSelect = document.createElement("select");
    sizeSelect.setAttribute("aria-label", t().perPageLabel);
    PAGE_SIZES.forEach((size) => {
      const option = document.createElement("option");
      option.value = String(size);
      option.textContent = `${size} ${t().perPage}`;
      option.selected = size === state.perPage;
      sizeSelect.appendChild(option);
    });
    sizeSelect.addEventListener("change", () => {
      state.perPage = parseInt(sizeSelect.value, 10) || PER_PAGE;
      state.page = 1;
      syncUrl();
      render();
    });
    sizeWrap.appendChild(sizeSelect);
    pagerEl.appendChild(sizeWrap);

    const controls = document.createElement("span");
    controls.className = "pager-controls";
    const go = (page) => {
      state.page = page;
      syncUrl();
      render();
      window.scrollTo({ top: 0, behavior: "smooth" });
    };
    const btn = (label, page, opts = {}) => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = label;
      if (opts.on) {
        b.className = "is-on";
        b.setAttribute("aria-current", "page");
      }
      b.disabled = !!opts.disabled;
      if (opts.label) b.setAttribute("aria-label", opts.label);
      b.addEventListener("click", () => go(page));
      controls.appendChild(b);
    };
    btn("‹", state.page - 1, {
      disabled: state.page <= 1,
      label: t().prev,
    });
    const windowPages = [];
    for (
      let p = Math.max(1, state.page - 2);
      p <= Math.min(pages, state.page + 2);
      p += 1
    ) {
      windowPages.push(p);
    }
    const shown = [...new Set([1, ...windowPages, pages])]
      .sort((a, b) => a - b);
    let prev = 0;
    shown.forEach((p) => {
      if (prev && p - prev > 1) {
        const dots = document.createElement("span");
        dots.className = "pager-dots";
        dots.textContent = "…";
        controls.appendChild(dots);
      }
      btn(String(p), p, { on: p === state.page });
      prev = p;
    });
    btn("›", state.page + 1, {
      disabled: state.page >= pages,
      label: t().next,
    });
    pagerEl.appendChild(controls);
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

  // Loading state until the index arrives (the generated HTML
  // already carries it; this keeps the language switch honest).
  countEl.textContent = t().loading;
  resultsEl.setAttribute("aria-busy", "true");
  resultsEl.innerHTML = "";
  const loadingEl = document.createElement("p");
  loadingEl.className = "search-loading";
  loadingEl.textContent = t().loading;
  resultsEl.appendChild(loadingEl);

  fetch("../search-index.json")
    .then((res) => (res.ok ? res.json() : []))
    .then((entries) => {
      index = Array.isArray(entries) ? entries : [];
      index.forEach((e) => {
        e._hay = normalize(`${e.t} ${e.p} ${e.k} ${e.d || ""} ` +
          `${e.te || ""} ${e.pe || ""} ${e.de || ""}`);
        e._title = normalize(e.t);
        e._titleEn = normalize(e.te || e.t);
      });
      render();
    })
    .catch(() => render());

  function applyChrome() {
    const d = t();
    qInput.placeholder = d.ph;
    document.querySelectorAll(".filter-label").forEach((el, i) => {
      el.textContent = i === 0 ? d.type : d.stage;
    });
    document.querySelectorAll("[data-type]").forEach((chip) => {
      chip.textContent = chip.dataset.type
        ? d.kinds[chip.dataset.type] : d.all;
    });
    document.querySelectorAll("[data-stage]").forEach((chip) => {
      chip.textContent = chip.dataset.stage
        ? d.stages[chip.dataset.stage] : d.all;
    });
    const mustLabel = document.querySelector(".must-toggle");
    if (mustLabel) {
      mustLabel.childNodes.forEach((node) => {
        if (node.nodeType === 3) node.textContent = ` ${d.must}`;
      });
    }
    const searchTab = document.querySelector('[data-tab="search"]');
    if (searchTab) searchTab.textContent = d.index;
  }
  applyChrome();
  document.addEventListener("workbench-lang", () => {
    applyChrome();
    render();
  });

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
