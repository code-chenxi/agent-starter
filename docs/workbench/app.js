(() => {
  const normalize = (value) =>
    value.normalize("NFKC").trim().toLocaleLowerCase();


  // --- Language (default Chinese, remembered) ---
  const STRINGS = {
    zh: {badge:"工作台",navMindmap:"思维导图",navNotes:"学习笔记",navBoard:"项目看板",navCode:"代码运行区",navSearch:"索引",boardEyebrow:"项目看板 · 已完成",navArch:"架构",navRepo:"仓库",
      searchPh:"搜清单、知识点、文档…（ / ）",title:"学习工作台",
      continueLearning:"继续学习",prereqProgress:"今日进度",openMindmap:"打开思维导图",githubRepo:"GitHub 仓库",
      statTasks:"任务进度",tasksDone:"{a}/{b} 个任务完成",statWeeks:"周里程碑",weeksDone:"周已完成",statTests:"测试",
      testsPassing:"最新全量测试通过",statLearn:"学习进度",learnDone:"清单勾选 · {a}%",
      today:"今日任务",todaySub:"默认三块前置，可点设置自己改",stages:"学习阶段",stagesSub:"点阶段看计划与材料",
      stage0:"阶段 0 Python 学习",stage1:"教程-用户指南",stage2:"高级用户指南",stage3:"部署",stageHowto:"如何操作 - 诀窍",stageApp:"阶段 2 项目实战",stageAgent:"阶段 3 Agent 开发",stageFrontend:"阶段 4 前端开发",stageMisc:"配套知识",stage4:"配套知识",
      stageDone:"{a}/{b} 已学",
      todayDecName:"装饰器原理",todayDecDesc:"配套知识 02 · @app.get 的本质",
      todayPydName:"Pydantic 基础",todayPydDesc:"配套知识 07 · BaseModel 声明即校验",
      todayAsyncName:"async/await",todayAsyncDesc:"配套知识 04 · 协程与事件循环",
      entryMindmapDesc:"全清单 161 项，点开每项看子知识点",entryChecklist:"学习索引",
      entryChecklistDesc:"点开条目预览内容，勾选在工作台",entryCurrent:"当前学习",entryCurrentDesc:"从阶段 1 开始，先补三块前置",entryNext:"下一步",statItems:"清单项",statSub:"子知识点",statMust:"必学",prereqDec:"装饰器 · 配套 02",prereqPyd:"Pydantic · 配套 07",prereqAsync:"async/await · 配套 04",prereqDone:"已勾选",prereqTodo:"待学习",entryStage1:"教程-用户指南",entryCurrentNote:"每块看学习文档、跑配套示例、做章末自检；三块勾完再进阶段 1。",
      weeksBoard:"项目看板",status:"状态",allWeeks:"全部周",completed:"已完成",
      inProgress:"进行中",pending:"待开始",noMatch:"没有符合筛选的周。",
      showing:"显示 {a} / {b} 周",searchNone:"没有找到，换个关键词试试",
      searchCount:"索引 {a} 条 · 显示前 {b} 条",dark:"深色",light:"浅色",continueReading:"继续上次",continueMeta:"读到 {a}%",
      kinds:{"主题":"主题","清单项":"清单项","子知识点":"子知识点","文档":"文档"}},
    en: {badge:"Workbench",navMindmap:"Mindmap",navNotes:"Learning notes",navBoard:"12-week board",navCode:"Code playground",navSearch:"Index",boardEyebrow:"Project board · done",navArch:"Architecture",navRepo:"Repository",
      searchPh:"Search checklist, topics, docs… ( / )",title:"Learning Workbench",
      
      continueLearning:"Continue learning",prereqProgress:"Today",openMindmap:"Open the mindmap",githubRepo:"GitHub repository",
      statTasks:"Task progress",tasksDone:"{a}/{b} tasks complete",statWeeks:"Weekly milestones",weeksDone:"weeks complete",
      statTests:"Tests",testsPassing:"latest tests passing",statLearn:"Learning progress",learnDone:"checklist · {a}%",
      today:"Today's tasks",todaySub:"Three default prerequisites — tap Settings to customize",stages:"Stages",stagesSub:"Open a stage for its plan and materials",
      stage0:"Stage 0 · Python",stage1:"Tutorial - User Guide",stage2:"Advanced User Guide",stage3:"Deployment",stageHowto:"How-To Recipes",stageApp:"Stage 2 · Project Practice",stageAgent:"Stage 3 · Agent Development",stageFrontend:"Stage 4 · Frontend",stageMisc:"Companion topics",stage4:"Companion topics",
      stageDone:"{a}/{b} done",
      todayDecName:"Decorators",todayDecDesc:"Companion topics 02 · what @app.get really does",
      todayPydName:"Pydantic basics",todayPydDesc:"Companion topics 07 · declare fields, get validation",
      todayAsyncName:"async/await",todayAsyncDesc:"Companion topics 04 · coroutines and the event loop",
      entryMindmapDesc:"Full 161-item checklist, expand any item for sub-topics",entryChecklist:"Learning index",
      entryChecklistDesc:"Expand entries to preview, tick off on the workbench",entryCurrent:"Current learning",entryCurrentDesc:"Start at Stage 1 after three prerequisites",entryNext:"Next",statItems:"items",statSub:"sub-topics",statMust:"Required",prereqDec:"Decorators · Appendix 02",prereqPyd:"Pydantic · Appendix 07",prereqAsync:"async/await · Appendix 04",prereqDone:"Checked",prereqTodo:"To learn",entryStage1:"Stage 1 · Tutorial",entryCurrentNote:"For each block: read the learning doc, run its example, and do the end-of-chapter check; then start Stage 1.",
      weeksBoard:"Project board",status:"Status",allWeeks:"All weeks",completed:"Done",
      inProgress:"In progress",pending:"Pending",noMatch:"No weeks match the filter.",
      showing:"Showing {a} / {b} weeks",searchNone:"No results — try another keyword",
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
    const langSelect = document.querySelector("#lang-select");
    if (langSelect) langSelect.value = lang;
  };

  // Search lives in shared search.js (every page, fuzzy dropdown).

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
      themeToggle.querySelector(".theme-label").textContent = isDark() ? t("light") : t("dark");
    };
    themeToggle.addEventListener("click", () => {
      root.dataset.theme = isDark() ? "light" : "dark";
      window.localStorage.setItem("workbench-theme", root.dataset.theme);
      syncLabel();
    });
    syncLabel();
  }

  const langSelect = document.querySelector("#lang-select");
  if (langSelect) {
    langSelect.addEventListener("change", () => {
      lang = langSelect.value === "en" ? "en" : "zh";
      window.localStorage.setItem("workbench-lang", lang);
      applyLang();
      applyFilters();
      if (themeToggle) {
        themeToggle.querySelector(".theme-label").textContent = document.documentElement.dataset.theme === "dark" ? t("light") : t("dark");
      }
      document.dispatchEvent(new Event("workbench-lang"));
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
    for (const stage of [0, 1, 2, 3, "howto", "app", "agent", "frontend", 4, "misc", "fastapi", "companion"]) {
      const inStage = stage === "fastapi"
        ? items.filter((i) => [1, 2, 3, "howto"].includes(i.stage))
        : stage === "companion"
          ? items.filter((i) => i.stage === 4 || i.stage === "misc")
          : items.filter((i) => i.stage === stage);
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
    const prereqs = ["misc:02-decorators", "misc:07-pydantic", "misc:04-async"];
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
        "misc:02-decorators": ["prereqDec", "./docs/learning/stages/misc/02-decorators.html"],
        "misc:07-pydantic": ["prereqPyd", "./docs/learning/stages/misc/07-pydantic.html"],
        "misc:04-async": ["prereqAsync", "./docs/learning/stages/misc/04-async.html"],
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

  // --- Custom today's tasks (localStorage, one per line) ---
  const todayList = document.querySelector("#today-list");
  const todayEditor = document.querySelector("#today-editor");
  if (todayList && todayEditor) {
    const KEY = "workbench-today-tasks";
    const defaults = [
      { text: "装饰器原理", href: "./docs/learning/stages/misc/02-decorators.html" },
      { text: "Pydantic 基础", href: "./docs/learning/stages/misc/07-pydantic.html" },
      { text: "async/await", href: "./docs/learning/stages/misc/04-async.html" },
    ];
    const load = () => {
      try { return JSON.parse(window.localStorage.getItem(KEY)) || null; }
      catch { return null; }
    };
    const syncProgress = (tasks) => {
      const done = tasks.filter((x) => x.done).length;
      document.querySelectorAll("[data-prereq-count]").forEach((el) => {
        el.textContent = `${done}/${tasks.length}`;
      });
      document.querySelectorAll("[data-prereq-bar]").forEach((el) => {
        el.style.width = `${tasks.length ? Math.round((done * 100) / tasks.length) : 0}%`;
      });
    };
    const renderToday = () => {
      const stored = load();
      const tasks = stored && stored.length ? stored : defaults;
      syncProgress(tasks);
      todayList.textContent = "";
      tasks.forEach((task, idx) => {
        const li = document.createElement("li");
        const label = document.createElement("label");
        label.className = "today-custom";
        const box = document.createElement("input");
        box.type = "checkbox"; box.checked = !!task.done;
        box.addEventListener("change", () => {
          const cur = load() || defaults.map((x) => ({ text: x.text, done: false }));
          if (cur[idx]) { cur[idx].done = box.checked;
            window.localStorage.setItem(KEY, JSON.stringify(cur)); }
          syncProgress(cur);
          label.classList.toggle("is-done", box.checked);
        });
        const span = document.createElement(task.href ? "a" : "span");
        if (task.href) span.href = task.href;
        span.className = "today-name"; span.textContent = task.text;
        label.classList.toggle("is-done", !!task.done);
        label.append(box, span); li.appendChild(label);
        todayList.appendChild(li);
      });
    };
    const input = document.querySelector("#today-input");
    document.querySelector("#today-edit").addEventListener("click", () => {
      const tasks = load();
      input.value = tasks ? tasks.map((x) => x.text).join("\n") : "";
      todayEditor.hidden = false; input.focus();
    });
    document.querySelector("#today-save").addEventListener("click", () => {
      const tasks = input.value.split("\n").map((x) => x.trim())
        .filter(Boolean).slice(0, 8).map((text) => ({ text, done: false }));
      if (tasks.length) window.localStorage.setItem(KEY, JSON.stringify(tasks));
      else window.localStorage.removeItem(KEY);
      todayEditor.hidden = true; renderToday();
    });
    document.querySelector("#today-reset").addEventListener("click", () => {
      window.localStorage.removeItem(KEY);
      todayEditor.hidden = true; renderToday();
    });
    document.querySelector("#today-cancel").addEventListener("click", () => {
      todayEditor.hidden = true;
    });
    renderToday();
  }

})();
