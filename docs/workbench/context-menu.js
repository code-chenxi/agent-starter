(() => {
  const script = document.currentScript;
  const root = (script && script.dataset.root) || "./";
  const style = document.createElement("style");
  style.textContent = [
    ".wb-ctx{position:fixed;z-index:9999;min-width:200px;max-width:calc(100vw - 16px);padding:6px;",
    "background:var(--surface,#fff);",
    "color:var(--text,var(--ink,#111));",
    "border:1px solid var(--border,var(--line,#ddd));border-radius:10px;",
    "box-shadow:0 10px 32px rgba(0,0,0,.22);font-size:14px}",
    ".wb-ctx button{display:flex;align-items:center;gap:9px;width:100%;min-height:44px;",
    "text-align:left;background:none;border:0;padding:8px 10px;",
    "border-radius:6px;color:inherit;font:inherit;cursor:pointer}",
    ".wb-ctx button:hover:not(:disabled){background:var(--surface-2,#eee)}",
    ".wb-ctx button:disabled{opacity:.45;cursor:default}",
    ".wb-ctx svg{flex:none;width:16px;height:16px}",
    ".wb-ctx hr{border:0;border-top:1px solid var(--border,var(--line,#ddd));margin:5px 4px}",
    ".wb-toast{position:fixed;left:50%;top:18px;z-index:10000;",
    "transform:translateX(-50%) translateY(-16px);opacity:0;",
    "display:flex;align-items:center;gap:8px;",
    "background:#16a34a;color:#fff;font-weight:600;",
    "border:1px solid #15803d;border-radius:999px;",
    "padding:9px 20px;font-size:14px;pointer-events:none;max-width:calc(100vw - 32px);box-sizing:border-box;text-align:center;",
    ".wb-toast svg{flex:none;width:17px;height:17px}",
    "box-shadow:0 10px 32px rgba(0,0,0,.28);",
    "transition:opacity .18s ease,transform .18s ease}",
    ".wb-toast.show{opacity:1;transform:translateX(-50%)}",
  ].join("");
  document.head.appendChild(style);

  // Inline SVG icons (stroke=currentColor, 24 viewBox paths).
  const ICONS = {
    copy: ["M9 9h11v11H9z", "M5 15V4h11"],
    link: ["M10 14a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-1.5 1.5",
           "M14 10a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7L12.5 18.5"],
    reload: ["M20 12a8 8 0 1 1-2.3-5.6", "M20 3v5h-5"],
    top: ["M12 19V5", "M5 12l7-7 7 7"],
    home: ["M3 11l9-8 9 8", "M5 10v10h14V10"],
    notes: ["M5 3h14v18H5z", "M9 8h6M9 12h6M9 16h4"],
    index: ["M4 5h16M4 12h16M4 19h10"],
    code: ["M8 6l-6 6 6 6", "M16 6l6 6-6 6"],
    check: ["M4 12.5l5 5L20 6.5"],
  };
  const icon = (name) => {
    const svg = document.createElementNS(
      "http://www.w3.org/2000/svg", "svg");
    svg.setAttribute("viewBox", "0 0 24 24");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-width", "2");
    svg.setAttribute("stroke-linecap", "round");
    svg.setAttribute("stroke-linejoin", "round");
    svg.setAttribute("aria-hidden", "true");
    for (const d of ICONS[name] || []) {
      const p = document.createElementNS(
        "http://www.w3.org/2000/svg", "path");
      p.setAttribute("d", d);
      svg.appendChild(p);
    }
    return svg;
  };

  let toast = null;
  let toastTimer = null;
  const showToast = (text) => {
    if (!toast) {
      toast = document.createElement("div");
      toast.className = "wb-toast";
      toast.setAttribute("role", "status");
      document.body.appendChild(toast);
    }
    toast.textContent = "";
    toast.appendChild(icon("check"));
    toast.appendChild(document.createTextNode(text));
    requestAnimationFrame(() => toast.classList.add("show"));
    clearTimeout(toastTimer);
    toastTimer = setTimeout(
      () => toast.classList.remove("show"), 1600);
  };

  let menu = null;
  const close = () => { if (menu) { menu.remove(); menu = null; } };
  document.addEventListener("click", close);
  document.addEventListener("scroll", close, true);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") close();
  });

  const copy = async (text) => {
    try { await navigator.clipboard.writeText(text); }
    catch {
      const ta = document.createElement("textarea");
      ta.value = text; document.body.appendChild(ta);
      ta.select(); document.execCommand("copy"); ta.remove();
    }
    showToast(lang() === "en" ? "Copied" : "复制成功");
  };

  const lang = () => {
    try {
      return localStorage.getItem("workbench-lang") === "en"
        ? "en" : "zh";
    } catch { return "zh"; }
  };
  const STR = {
    zh: { copySel: "复制选中文本", copyLink: "复制本页链接",
          reload: "重新加载", top: "回到顶部", home: "去首页",
          notes: "去学习索引", index: "去索引", code: "去代码运行区" },
    en: { copySel: "Copy selection", copyLink: "Copy page link",
          reload: "Reload", top: "Back to top", home: "Home",
          notes: "Learning index", index: "Index",
          code: "Code playground" },
  };

  document.addEventListener("contextmenu", (e) => {
    if (e.target.closest("input,textarea,select,[contenteditable]")) return;
    e.preventDefault();
    close();
    menu = document.createElement("div");
    menu.className = "wb-ctx";
    menu.setAttribute("role", "menu");
    const selected = String(window.getSelection() || "").trim();
    const t = STR[lang()];
    const add = (iconName, label, fn, disabled) => {
      const b = document.createElement("button");
      b.type = "button"; b.disabled = !!disabled;
      b.appendChild(icon(iconName));
      const span = document.createElement("span");
      span.textContent = label;
      b.appendChild(span);
      b.addEventListener("click", () => { close(); fn(); });
      menu.appendChild(b);
    };
    const sep = () => menu.appendChild(document.createElement("hr"));
    add("copy", t.copySel, () => copy(selected), !selected);
    add("link", t.copyLink, () => copy(location.href));
    add("reload", t.reload, () => location.reload());
    sep();
    add("top", t.top,
        () => window.scrollTo({ top: 0, behavior: "smooth" }));
    add("home", t.home, () => { location.href = root + "index.html"; });
    add("notes", t.notes,
        () => { location.href = root + "docs/learning/README" + (lang() === "en" ? ".en" : "") + ".html"; });
    add("index", t.index, () => { location.href = root + "search/"; });
    add("code", t.code,
        () => { location.href = root + "code/"; });
    document.body.appendChild(menu);
    const r = menu.getBoundingClientRect();
    menu.style.left = Math.max(8, Math.min(e.clientX, innerWidth - r.width - 8)) + "px";
    menu.style.top = Math.max(8, Math.min(e.clientY, innerHeight - r.height - 8)) + "px";
  });
})();

// Custom language dropdown (shared by every page via this script):
// the native <select id="lang-select"> stays hidden as the state
// holder so each page's existing change handler keeps working;
// picking an option sets its value and fires "change".
(() => {
  const menu = document.querySelector(".lang-menu");
  const select = document.getElementById("lang-select");
  if (!menu || !select) return;
  const btn = menu.querySelector(".lang-btn");
  const options = menu.querySelector(".lang-options");
  const current = menu.querySelector(".lang-current");
  const items = Array.from(menu.querySelectorAll("[data-lang]"));
  const labels = { zh: "中文", en: "English" };
  const sync = () => {
    const value = select.value === "en" ? "en" : "zh";
    current.textContent = labels[value];
    items.forEach((item) =>
      item.setAttribute("aria-selected",
        item.dataset.lang === value ? "true" : "false"));
  };
  const close = () => {
    options.hidden = true;
    btn.setAttribute("aria-expanded", "false");
  };
  btn.addEventListener("click", (e) => {
    e.stopPropagation();
    const open = options.hidden;
    options.hidden = !open;
    btn.setAttribute("aria-expanded", open ? "true" : "false");
  });
  items.forEach((item) => item.addEventListener("click", () => {
    close();
    if (select.value !== item.dataset.lang) {
      select.value = item.dataset.lang;
      select.dispatchEvent(new Event("change", { bubbles: true }));
    }
    sync();
  }));
  document.addEventListener("click", (e) => {
    if (!menu.contains(e.target)) close();
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") close();
  });
  select.addEventListener("change", sync);
  document.addEventListener("workbench-lang", sync);
  try {
    select.value =
      localStorage.getItem("workbench-lang") === "en" ? "en" : "zh";
  } catch (err) { /* keep markup default */ }
  sync();
})();

// Image lightbox: click any doc image to preview enlarged;
// Esc or click outside (or on the image) closes.
(() => {
  const style = document.createElement("style");
  style.textContent = [
    "img.wb-zoomable{cursor:zoom-in}",
    ".wb-lightbox{position:fixed;inset:0;z-index:10001;display:flex;box-sizing:border-box;",
    "align-items:center;justify-content:center;padding:16px;",
    "background:rgba(0,0,0,.82);cursor:zoom-out}",
    ".wb-lightbox img{max-width:100%;max-height:100%;object-fit:contain;",
    "border-radius:8px;box-shadow:0 18px 60px rgba(0,0,0,.5)}",
    ".wb-lightbox[hidden]{display:none}",
  ].join("");
  document.head.appendChild(style);

  const box = document.createElement("div");
  box.className = "wb-lightbox";
  box.hidden = true;
  box.setAttribute("role", "dialog");
  box.setAttribute("aria-modal", "true");
  const big = document.createElement("img");
  box.appendChild(big);
  document.body.appendChild(box);

  const close = () => { box.hidden = true; big.removeAttribute("src"); };
  box.addEventListener("click", close);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !box.hidden) close();
  });

  document.querySelectorAll("img").forEach((img) => {
    if (img.closest(".wb-lightbox")) return;
    img.classList.add("wb-zoomable");
    img.addEventListener("click", (e) => {
      e.preventDefault();
      big.src = img.currentSrc || img.src;
      big.alt = img.alt || "";
      box.hidden = false;
    });
  });
})();
