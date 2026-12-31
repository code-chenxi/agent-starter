(() => {
  const script = document.currentScript;
  const root = (script && script.dataset.root) || "./";
  const style = document.createElement("style");
  style.textContent = [
    ".wb-ctx{position:fixed;z-index:9999;min-width:190px;padding:6px;",
    "background:var(--surface,#fff);",
    "color:var(--text,var(--ink,#111));",
    "border:1px solid var(--border,var(--line,#ddd));border-radius:10px;",
    "box-shadow:0 10px 32px rgba(0,0,0,.22);font-size:14px}",
    ".wb-ctx button{display:block;width:100%;text-align:left;",
    "background:none;border:0;padding:8px 10px;border-radius:6px;",
    "color:inherit;font:inherit;cursor:pointer}",
    ".wb-ctx button:hover:not(:disabled){background:var(--surface-2,#eee)}",
    ".wb-ctx button:disabled{opacity:.45;cursor:default}",
    ".wb-ctx hr{border:0;border-top:1px solid var(--border,var(--line,#ddd));margin:5px 4px}",
  ].join("");
  document.head.appendChild(style);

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
  };

  // Checklist key for the current learning doc, if any.
  const docKey = () => {
    const m = location.pathname.match(
      /stages\/(stage0|stage1|stage2|stage3|stage4|howto|app|agent|frontend|misc)\/([^/]+)\.html$/);
    if (!m || m[2] === "README") return null;
    const prefix = { stage0: "0", stage1: "1", stage2: "2",
      stage3: "3", stage4: "4" }[m[1]] || m[1];
    return prefix + ":" + m[2];
  };
  const doneState = () => {
    try {
      return JSON.parse(localStorage.getItem("workbench-checklist") || "{}");
    } catch { return {}; }
  };

  document.addEventListener("contextmenu", (e) => {
    if (e.target.closest("input,textarea,select,[contenteditable]")) return;
    e.preventDefault();
    close();
    menu = document.createElement("div");
    menu.className = "wb-ctx";
    menu.setAttribute("role", "menu");
    const selected = String(window.getSelection() || "").trim();
    const add = (label, fn, disabled) => {
      const b = document.createElement("button");
      b.type = "button"; b.textContent = label; b.disabled = !!disabled;
      b.addEventListener("click", () => { close(); fn(); });
      menu.appendChild(b);
    };
    const sep = () => menu.appendChild(document.createElement("hr"));
    add("复制选中文本", () => copy(selected), !selected);
    add("复制本页链接", () => copy(location.href));
    const key = docKey();
    if (key) {
      const done = !!doneState()[key];
      add(done ? "取消标记完成" : "标记完成", () => {
        const state = doneState();
        state[key] = !done;
        localStorage.setItem("workbench-checklist", JSON.stringify(state));
        document.querySelectorAll(
          '.check-box[data-check-key="' + key + '"]')
          .forEach((box) => { box.checked = !done; });
      });
    }
    sep();
    add("回到顶部", () => window.scrollTo({ top: 0, behavior: "smooth" }));
    add("去首页", () => { location.href = root + "index.html"; });
    add("去索引", () => { location.href = root + "search/"; });
    add("去代码运行区", () => { location.href = root + "code/"; });
    document.body.appendChild(menu);
    const r = menu.getBoundingClientRect();
    menu.style.left = Math.min(e.clientX, innerWidth - r.width - 8) + "px";
    menu.style.top = Math.min(e.clientY, innerHeight - r.height - 8) + "px";
  });
})();
