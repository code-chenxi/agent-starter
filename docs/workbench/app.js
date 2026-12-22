(() => {
  const normalize = (value) =>
    value.normalize("NFKC").trim().toLocaleLowerCase();


  // --- Language (default Chinese, remembered) ---
  const STRINGS = {
    zh: {badge:"学习台",navMindmap:"思维导图",navNotes:"学习笔记",navBoard:"项目看板",boardEyebrow:"12 周计划 · 已完成",navArch:"架构",navRepo:"仓库",
      searchPh:"搜清单、知识点、文档…（ / ）",eyebrow:"FastAPI 学习 · 阶段 0 进行中",title:"FastAPI 学习入口",
      tagline:"十二周建成可测试的 FastAPI Agent，现在从这里学透它。",openMindmap:"打开思维导图",githubRepo:"GitHub 仓库",
      statTasks:"任务进度",tasksDone:"{a}/{b} 个任务完成",statWeeks:"周里程碑",weeksDone:"周已完成",statTests:"测试",
      testsPassing:"最新全量测试通过",statLearn:"学习进度",learnDone:"清单勾选 · {a}%",
      today:"今日任务",todaySub:"阶段 0 三块先行，学完进阶段 1",stages:"学习阶段",stagesSub:"点阶段看计划与材料",
      stage0:"阶段 0 · 前置基础",stage1:"阶段 1 · 官方教程",stage2:"阶段 2 · 进阶主题",stage3:"阶段 3 · 部署",stage4:"阶段 4 · 配套知识",
      stageDone:"{a}/{b} 已学",
      todayDecName:"装饰器原理（0.4）",todayDecDesc:"文档 09 · @app.get 的本质",
      todayPydName:"Pydantic 基础（0.14）",todayPydDesc:"文档 19 · BaseModel 声明即校验",
      todayAsyncName:"async/await（0.8）",todayAsyncDesc:"文档 13 · 协程与事件循环",
      entryMindmapDesc:"阶段 0–4 全清单，点开每项看子知识点",entryChecklist:"FastAPI 学习清单",
      entryChecklistDesc:"唯一进度记录，学完一项勾一项",entryCurrent:"当前学习",entryCurrentDesc:"从阶段 1 开始，先补三块前置",entryNext:"下一步",statItems:"清单项",statSub:"子知识点",statMust:"必学",prereqDec:"装饰器 0.4 · 文档 09",prereqPyd:"Pydantic 0.14 · 文档 19",prereqAsync:"async/await 0.8 · 文档 13",prereqDone:"已勾选",prereqTodo:"待学习",entryStage1:"阶段 1 · 官方教程",entryCurrentNote:"每块看详细版、跑配套示例、做章末自检；三块勾完再进阶段 1。",
      weeksBoard:"项目看板",status:"状态",allWeeks:"全部周",completed:"已完成",
      inProgress:"进行中",pending:"待开始",noMatch:"没有符合筛选的周。",
      showing:"显示 {a} / {b} 周",searchNone:"没有找到，换个关键词试试",
      searchCount:"索引 {a} 条 · 显示前 {b} 条",dark:"深色",light:"浅色",continueReading:"继续上次",continueMeta:"读到 {a}%",
      kinds:{"主题":"主题","清单项":"清单项","子知识点":"子知识点","文档":"文档"}},
    en: {badge:"Workbench",navMindmap:"Mindmap",navNotes:"Notes",navBoard:"Project board",boardEyebrow:"12-week plan · completed",navArch:"Architecture",navRepo:"Repository",
      searchPh:"Search checklist, topics, docs… ( / )",eyebrow:"FastAPI learning · Stage 0 in progress",title:"FastAPI Learning Hub",
      tagline:"A testable FastAPI Agent built across twelve focused engineering weeks — now learn it end to end.",
      openMindmap:"Open the mindmap",githubRepo:"GitHub repository",
      statTasks:"Task progress",tasksDone:"{a}/{b} tasks complete",statWeeks:"Weekly milestones",weeksDone:"weeks complete",
      statTests:"Tests",testsPassing:"latest tests passing",statLearn:"Learning progress",learnDone:"checklist · {a}%",
      today:"Today's tasks",todaySub:"Three Stage 0 blocks first, then Stage 1",stages:"Stages",stagesSub:"Open a stage for its plan and materials",
      stage0:"Stage 0 · Foundations",stage1:"Stage 1 · Tutorial",stage2:"Stage 2 · Advanced",stage3:"Stage 3 · Deployment",stage4:"Stage 4 · Companion topics",
      stageDone:"{a}/{b} done",
      todayDecName:"Decorators (0.4)",todayDecDesc:"Doc 09 · what @app.get really does",
      todayPydName:"Pydantic basics (0.14)",todayPydDesc:"Doc 19 · declare fields, get validation",
      todayAsyncName:"async/await (0.8)",todayAsyncDesc:"Doc 13 · coroutines and the event loop",
      entryMindmapDesc:"Full Stage 0–4 checklist, expand any item for sub-topics",entryChecklist:"FastAPI checklist",
      entryChecklistDesc:"The single progress record — check items off as you learn",entryCurrent:"Current learning",entryCurrentDesc:"Start at Stage 1 after three prerequisites",entryNext:"Next",statItems:"items",statSub:"sub-topics",statMust:"Required",prereqDec:"Decorators 0.4 · Doc 09",prereqPyd:"Pydantic 0.14 · Doc 19",prereqAsync:"async/await 0.8 · Doc 13",prereqDone:"Checked",prereqTodo:"To learn",entryStage1:"Stage 1 · Tutorial",entryCurrentNote:"For each block: read the detailed doc, run its example, and do the end-of-chapter check; then start Stage 1.",
      weeksBoard:"Project board",status:"Status",allWeeks:"All weeks",completed:"Completed",
      inProgress:"In progress",pending:"Pending",noMatch:"No milestones match this filter.",
      showing:"Showing {a} of {b} weeks",searchNone:"No results — try another keyword",
      searchCount:"{a} indexed · showing first {b}",dark:"Dark",light:"Light",continueReading:"Continue reading",continueMeta:"{a}% read",
      kinds:{"主题":"Theme","清单项":"Checklist","子知识点":"Sub-topic","文档":"Document"}},
  };
  let lang = window.localStorage.getItem("workbench-lang") === "en" ? "en" : "zh";
  const t = (key) => STRINGS[lang][key] || key;
  const tpl = (key, a, b) =>
    t(key).replace("{a}", a).replace("{b}", b);
  const applyLang = () => {
    document.documentElement.lang = lang === "en" ? "en" : "zh-CN";
    document.querySelectorAll("[data-i18n]").forEach((el) => {
      el.textContent = t(el.dataset.i18n);
    });
    document.querySelectorAll("[data-i18n-tpl]").forEach((el) => {
      el.textContent = tpl(el.dataset.i18nTpl, el.dataset.a, el.dataset.b);
    });
    document.querySelectorAll("[data-i18n-ph]").forEach((el) => {
      el.placeholder = t(el.dataset.i18nPh);
    });
    const langToggle = document.querySelector("#lang-toggle");
    if (langToggle) langToggle.textContent = lang === "en" ? "中文" : "EN";
  };

  // --- Real search over checklist items, mindmap nodes and doc titles ---
  const searchInput = document.querySelector("#site-search");
  const resultsBox = document.querySelector("#search-results");
  const indexNode = document.querySelector("#search-index");
  let index = [];
  try {
    index = JSON.parse(indexNode ? indexNode.textContent : "[]");
  } catch {
    index = [];
  }
  index.forEach((entry) => {
    entry._hay = normalize(`${entry.t} ${entry.p} ${entry.k}`);
  });

  let activeHit = -1;
  const setActiveHit = (idx) => {
    const hits = [...resultsBox.querySelectorAll(".search-hit")];
    if (!hits.length) { activeHit = -1; return; }
    activeHit = ((idx % hits.length) + hits.length) % hits.length;
    hits.forEach((h, i) => {
      h.classList.toggle("is-active", i === activeHit);
      h.setAttribute("aria-selected", i === activeHit ? "true" : "false");
    });
    hits[activeHit].scrollIntoView({ block: "nearest" });
  };
  const renderResults = () => {
    if (!searchInput || !resultsBox) return;
    const query = normalize(searchInput.value);
    resultsBox.textContent = "";
    if (!query) {
      resultsBox.hidden = true;
      return;
    }
    const terms = query.split(/\s+/);
    const hits = index
      .filter((entry) => terms.every((term) => entry._hay.includes(term)))
      .sort((a, b) => {
        const rank = (entry) => {
          const title = normalize(entry.t);
          if (title.startsWith(terms[0])) return 0;
          if (title.includes(terms[0])) return 1;
          return 2;
        };
        return rank(a) - rank(b);
      })
      .slice(0, 12);
    if (!hits.length) {
      const empty = document.createElement("p");
      empty.className = "search-empty";
      empty.textContent = t("searchNone");
      resultsBox.appendChild(empty);
    }
    hits.forEach((entry) => {
      const link = document.createElement("a");
      link.className = "search-hit";
      link.href = entry.u;
      const title = document.createElement("span");
      title.className = "search-hit-title";
      title.textContent = entry.t;
      const meta = document.createElement("span");
      meta.className = "search-hit-meta";
      meta.textContent = `${t("kinds")[entry.k] || entry.k} · ${entry.p}`;
      link.append(title, meta);
      link.addEventListener("mouseenter", () => {
        const hits = [...resultsBox.querySelectorAll(".search-hit")];
        setActiveHit(hits.indexOf(link));
      });
      resultsBox.appendChild(link);
    });
    const count = document.createElement("p");
    count.className = "search-count";
    count.textContent = tpl("searchCount", index.length, hits.length);
    resultsBox.appendChild(count);
    resultsBox.hidden = false;
    setActiveHit(hits.length ? 0 : -1);
  };

  if (searchInput && resultsBox) {
    searchInput.addEventListener("input", renderResults);
    const initialQuery = new URLSearchParams(location.search).get("q");
    if (initialQuery) { searchInput.value = initialQuery; renderResults(); }
    searchInput.addEventListener("focus", renderResults);
    document.addEventListener("click", (event) => {
      if (!event.target.closest(".header-search")) {
        resultsBox.hidden = true;
      }
    });
    searchInput.addEventListener("keydown", (event) => {
      if (event.key === "Escape") {
        resultsBox.hidden = true;
        searchInput.blur();
      } else if (event.key === "ArrowDown") {
        event.preventDefault();
        if (resultsBox.hidden) renderResults();
        else setActiveHit(activeHit + 1);
      } else if (event.key === "ArrowUp") {
        event.preventDefault();
        setActiveHit(activeHit - 1);
      } else if (event.key === "Enter") {
        const hits = resultsBox.querySelectorAll(".search-hit");
        const target = hits[activeHit] || hits[0];
        if (target) {
          event.preventDefault();
          window.location.href = target.href;
        }
      }
    });
  }

  // --- Weekly board status filter (secondary section) ---
  const statusSelect = document.querySelector("#workbench-status");
  const countNode = document.querySelector("#filter-count");
  const emptyState = document.querySelector("#empty-state");
  const weekCards = Array.from(document.querySelectorAll(".week-card"));

  const applyFilters = () => {
    if (!statusSelect || !countNode || !emptyState) return;
    const selectedStatus = statusSelect.value;
    let visibleCount = 0;
    weekCards.forEach((card) => {
      const visible =
        selectedStatus === "all" ||
        card.dataset.weekStatus === selectedStatus;
      card.hidden = !visible;
      if (visible) visibleCount += 1;
    });
    countNode.textContent =
      tpl("showing", visibleCount, weekCards.length);
    emptyState.hidden = visibleCount !== 0;
  };
  if (statusSelect) statusSelect.addEventListener("change", applyFilters);

  document.addEventListener("keydown", (event) => {
    const target = event.target;
    const isTyping =
      target instanceof HTMLInputElement ||
      target instanceof HTMLTextAreaElement ||
      target instanceof HTMLSelectElement;
    if (event.key === "/" && !isTyping && searchInput) {
      event.preventDefault();
      searchInput.focus();
    }
  });

  // --- Theme toggle ---
  const themeToggle = document.querySelector("#theme-toggle");
  if (themeToggle) {
    const root = document.documentElement;
    const stored = window.localStorage.getItem("workbench-theme");
    if (stored === "dark" || stored === "light") {
      root.dataset.theme = stored;
    }
    const isDark = () =>
      root.dataset.theme === "dark" ||
      (!root.dataset.theme &&
        window.matchMedia("(prefers-color-scheme: dark)").matches);
    const syncLabel = () => {
      themeToggle.textContent = isDark() ? t("light") : t("dark");
    };
    themeToggle.addEventListener("click", () => {
      root.dataset.theme = isDark() ? "light" : "dark";
      window.localStorage.setItem("workbench-theme", root.dataset.theme);
      syncLabel();
    });
    syncLabel();
  }

  const langToggle = document.querySelector("#lang-toggle");
  if (langToggle) {
    langToggle.addEventListener("click", () => {
      lang = lang === "en" ? "zh" : "en";
      window.localStorage.setItem("workbench-lang", lang);
      applyLang();
      applyFilters();
      if (themeToggle) {
        themeToggle.textContent = document.documentElement.dataset.theme === "dark" ? t("light") : t("dark");
      }
      renderResults();
      renderContinue();
      renderChecklist();
    });
  }
  // Continue-reading card from the last doc position (localStorage).
  const renderContinue = () => {
    const card = document.querySelector("#continue-card");
    if (!card) return;
    let last = null;
    try { last = JSON.parse(localStorage.getItem("workbench-last-read") || "null"); } catch { last = null; }
    if (!last || !last.url) { card.hidden = true; return; }
    card.hidden = false;
    const link = document.querySelector("#continue-link");
    link.href = last.url + "?resume=1";
    document.querySelector("#continue-title").textContent =
      last.section ? `${last.title} · ${last.section}` : last.title;
    document.querySelector("#continue-meta").textContent =
      tpl("continueMeta", last.pct || 0);
    document.querySelector("#continue-bar").style.width = `${last.pct || 0}%`;
  };

  // --- Checklist sync: localStorage overrides from the checklist page
  // (key "stage:token" -> bool). No GitHub token in the browser; the
  // checklist page exports change text to land in the repo manually.
  const renderChecklist = () => {
    const node = document.querySelector("#checklist-data");
    if (!node) return;
    let items = [];
    try { items = JSON.parse(node.textContent || "[]"); } catch { items = []; }
    let overrides = {};
    try {
      overrides = JSON.parse(
        localStorage.getItem("workbench-checklist") || "{}");
    } catch { overrides = {}; }
    const doneOf = (item) =>
      item.key in overrides ? !!overrides[item.key] : !!item.done;
    const total = items.length;
    const done = items.filter(doneOf).length;
    const pct = total ? Math.round((done * 100) / total) : 0;
    document.querySelectorAll("[data-learn-value]").forEach((el) => {
      el.textContent = `${done}/${total}`;
    });
    document.querySelectorAll("[data-learn-pct]").forEach((el) => {
      el.dataset.a = pct;
      el.textContent = tpl("learnDone", pct);
    });
    document.querySelectorAll("[data-learn-bar]").forEach((el) => {
      el.style.width = `${pct}%`;
      const track = el.closest("[role=progressbar]");
      if (track) track.setAttribute("aria-valuenow", pct);
    });
    for (let stage = 0; stage < 5; stage += 1) {
      const inStage = items.filter((i) => i.stage === stage);
      const stageDone = inStage.filter(doneOf).length;
      const stagePct = inStage.length
        ? Math.round((stageDone * 100) / inStage.length) : 0;
      document.querySelectorAll(`[data-stage-count="${stage}"]`)
        .forEach((el) => {
          el.dataset.a = stageDone;
          el.dataset.b = inStage.length;
          el.textContent = tpl("stageDone", stageDone, inStage.length);
        });
      document.querySelectorAll(`[data-stage-bar="${stage}"]`)
        .forEach((el) => { el.style.width = `${stagePct}%`; });
      document.querySelectorAll(`[data-stage-mini="${stage}"]`)
        .forEach((el) => {
          el.textContent = `${stageDone}/${inStage.length}`;
        });
    }
    // Prerequisite rows + next-step on the current-learning card.
    const prereqs = ["0:0.4", "0:0.14", "0:0.8"];
    let prereqDone = 0;
    let nextKey = null;
    prereqs.forEach((key) => {
      const item = items.find((i) => i.key === key);
      const isDone = item ? doneOf(item) : false;
      if (isDone) prereqDone += 1;
      else if (!nextKey) nextKey = key;
      document.querySelectorAll(`[data-prereq="${key}"]`).forEach((row) => {
        row.classList.toggle("is-done", isDone);
        const mark = row.querySelector(".prereq-check");
        if (mark) mark.textContent = isDone ? "✓" : "○";
        const state = row.querySelector(".prereq-state");
        if (state) {
          state.dataset.i18n = isDone ? "prereqDone" : "prereqTodo";
          state.textContent = t(state.dataset.i18n);
        }
      });
    });
    document.querySelectorAll("[data-prereq-count]").forEach((el) => {
      el.textContent = `${prereqDone}/3`;
    });
    document.querySelectorAll("[data-prereq-bar]").forEach((el) => {
      el.style.width = `${Math.round((prereqDone * 100) / 3)}%`;
    });
    const nextCard = document.querySelector("[data-next-card]");
    if (nextCard) {
      const targets = {
        "0:0.4": ["prereqDec", "./docs/learning/stages/stage0/detailed/09-decorators.html"],
        "0:0.14": ["prereqPyd", "./docs/learning/stages/stage0/detailed/19-pydantic.html"],
        "0:0.8": ["prereqAsync", "./docs/learning/stages/stage0/detailed/13-async.html"],
      };
      const label = nextCard.querySelector("[data-next-label]");
      if (nextKey && targets[nextKey]) {
        nextCard.href = targets[nextKey][1];
        if (label) {
          label.dataset.i18n = targets[nextKey][0];
          label.textContent = t(targets[nextKey][0]);
        }
      } else {
        nextCard.href = "./docs/learning/stages/stage1/README.html";
        if (label) {
          label.dataset.i18n = "entryStage1";
          label.textContent = t("entryStage1");
        }
      }
    }
  };
  applyLang();
  applyFilters();
  renderContinue();
  renderChecklist();
  // --- Mobile hamburger menu (phone breakpoint) ---
  const burger = document.querySelector(".nav-burger");
  if (burger) {
    burger.addEventListener("click", () => {
      const open = document.body.classList.toggle("menu-open");
      burger.setAttribute("aria-expanded", open ? "true" : "false");
    });
    document.querySelectorAll(".top-nav a").forEach((a) =>
      a.addEventListener("click", () =>
        document.body.classList.remove("menu-open")));
    document.addEventListener("click", (e) => {
      if (!e.target.closest(".site-header"))
        document.body.classList.remove("menu-open");
    });
    document.addEventListener("keydown", (e) => {
      if (e.key === "Escape")
        document.body.classList.remove("menu-open");
    });
  }

})();
