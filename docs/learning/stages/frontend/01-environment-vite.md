# 01 环境与 Vite

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套：`react-lab/01-environment-vite/`。项目落点：`app/main.py` 的 `GET /health`、`app/core/cors.py`、根 `README.md` 的启动命令。

## 目标

- 本机装好 Node.js，用 Vite 脚手架起一个 React + TypeScript 项目并跑起 dev server；
- 搞清前端（5173）与后端（8000）是两个进程、两个源，开发期用 Vite 代理绕开跨源；
- 页面能请求到本项目的 `GET /health` 并显示 `mode` 与工具名单，证明链路通了。

## 必要概念

### 两个进程、两个源

后端是 FastAPI：`.venv/bin/python -m uvicorn app:app --reload` 监听 `127.0.0.1:8000`。前端开发期是 Vite dev server，默认 `http://localhost:5173`，负责把 TSX 即时编译、热更新（HMR）。浏览器看来 `localhost:5173` 与 `127.0.0.1:8000` 是不同源，直接 `fetch("http://127.0.0.1:8000/health")` 会触发 CORS 检查；本项目默认不返回任何 `Access-Control-*` 头（`AGENT_CORS_ORIGINS` 未配置时 CORS 关闭，见 `app/core/cors.py`），浏览器会拦下响应。两条正道，开发期优先第一条：

1. **Vite 代理**：前端只请求同源的 `/api/health`，dev server 在服务端转发到 8000 并去掉 `/api` 前缀。浏览器全程同源，无 CORS 问题，也不必改后端配置。
2. **后端开白名单**：启动后端时设 `AGENT_CORS_ORIGINS=http://localhost:5173`（精确 Origin，通配符 `*` 会被配置校验拒绝），前端直连 `http://127.0.0.1:8000`。注意 Origin 必须与浏览器地址栏逐字一致：用 `127.0.0.1:5173` 打开页面，白名单里写 `localhost:5173` 就不匹配。

### 脚手架生成了什么

`npm create vite@latest agent-web -- --template react-ts` 生成的骨架里只需先认识四处：`index.html`（页面入口，挂载 `<div id="root">`）、`src/main.tsx`（把 `<App />` 渲染进 root）、`src/App.tsx`（根组件，本阶段每节示例都替换它）、`vite.config.ts`（dev server、代理、构建配置）。`package.json` 的 `dev` / `build` / `preview` 三个脚本分别对应开发、生产构建、本地预览构建产物。

### 环境变量只有 VITE_ 前缀进浏览器

Vite 只把 `VITE_` 开头的变量通过 `import.meta.env` 暴露给前端代码，其余留在构建机上。由此推出一条铁律：**任何进前端的变量都是公开的**，打包后任何人都能在 JS 里看到。本项目的 `AGENT_API_TOKEN` 是后端共享密钥，绝不能写成 `VITE_...` 打进前端；06 节会讲它在部署时的正确位置。前端能放的只有非秘密配置，如 API 基地址 `VITE_API_BASE`。

## 动手任务

给本项目的 Agent 接口做前端，第一步只求链路通：

1. 起后端：仓库根执行 `.venv/bin/python -m uvicorn app:app --reload`，另开终端 `curl -s http://127.0.0.1:8000/health`，确认返回 `{"status":"ok","mode":...,"tools":[...]}`。
2. 起前端骨架：`npm create vite@latest agent-web -- --template react-ts`，进目录 `npm install`，`npm run dev`，浏览器打开 `http://localhost:5173` 看到默认页。
3. 配代理：在 `vite.config.ts` 的 `server.proxy` 里把 `/api` 转发到 `http://127.0.0.1:8000` 并 `rewrite` 去掉前缀（代码见下）。
4. 换上配套示例：把 `react-lab/01-environment-vite/App.tsx` 复制为 `src/App.tsx`，页面应显示后端 `mode`、`orchestrator` 与工具名单；停掉后端刷新，应看到明确的失败提示而不是白屏。
5. 对照实验（可选）：去掉代理、改直连 8000，观察浏览器控制台的 CORS 报错；再给后端设 `AGENT_CORS_ORIGINS=http://localhost:5173` 重启，确认直连恢复。做完把代理方案留作默认。

## 代码示例

代理配置（`vite.config.ts`，在脚手架生成文件上加 `server` 段）：

```ts
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": {
        target: "http://127.0.0.1:8000",
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ""),
      },
    },
  },
});
```

探活组件（节选自配套 `App.tsx`）：`useEffect` 里发请求，`useState` 存结果，失败进错误分支——这三件套后面每节都用。

```tsx
import { useEffect, useState } from "react";

interface Health {
  status: string;
  mode: string;
  orchestrator: string;
  tools: string[];
}

export default function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch("/api/health")
      .then(async (res) => {
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        setHealth((await res.json()) as Health);
      })
      .catch((e: unknown) =>
        setError(e instanceof Error ? e.message : String(e)),
      );
  }, []);

  if (error) return <p>连不上后端：{error}（先起 uvicorn 再刷新）</p>;
  if (!health) return <p>正在探活…</p>;
  return (
    <main>
      <h1>Agent 前端</h1>
      <p>状态 {health.status} · 模式 {health.mode} · 编排 {health.orchestrator}</p>
      <ul>{health.tools.map((t) => <li key={t}>{t}</li>)}</ul>
    </main>
  );
}
```

## 官方文档

- React 中文：[快速入门](https://zh-hans.react.dev/learn)、[使用 TypeScript](https://zh-hans.react.dev/learn/typescript)
- Vite：[入门指南](https://vite.dev/guide/)、[环境变量与模式](https://vite.dev/guide/env-and-mode)、[server.proxy 配置](https://vite.dev/config/server-options)
- TypeScript：[日常类型](https://www.typescriptlang.org/docs/handbook/2/everyday-types.html)

## 验收标准

- [ ] 后端、前端两个进程能分别启动，浏览器打开 5173 能看到 `/health` 的真实 `mode` 与工具名单（与 `curl` 结果一致）；
- [ ] 能说清代理与 CORS 白名单两种方案的区别，以及为什么开发期默认用代理；
- [ ] 停掉后端后页面显示可理解的失败提示，控制台无未捕获异常；
- [ ] 能指出 `VITE_` 变量会进浏览器包，并说明 `AGENT_API_TOKEN` 为什么不能放前端。

## 常见坑

- **端口/地址写混**：后端是 `127.0.0.1:8000`，前端是 `localhost:5173`；代理 `target` 写成 5173 会自己转自己。
- **Origin 对不上**：走白名单方案时，`localhost` 与 `127.0.0.1` 是两个 Origin，地址栏用什么白名单就写什么。
- **改了 `vite.config.ts` 不重启**：代理配置不热更新，改完要重启 `npm run dev`。
- **把密钥放 `.env` 前端变量**：`VITE_` 开头即公开，Token、模型 Key 一律不进前端（06 节展开）。
- **Node 版本太旧**：Vite 新版要求较新的 Node，脚手架报错先 `node --version` 对照 Vite 指南的版本要求升级。
