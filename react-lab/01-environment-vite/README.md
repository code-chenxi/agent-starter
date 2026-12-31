# 01 环境与 Vite · 示例

对应文档：`docs/learning/stages/frontend/01-environment-vite.md`。本目录 `App.tsx` 请求本项目后端 `GET /health` 并显示模式与工具名单，验证前端→代理→后端链路。

## 如何用 Vite 跑

```bash
# 1. 起后端（仓库根，另开终端）
.venv/bin/python -m uvicorn app:app --reload
curl -s http://127.0.0.1:8000/health

# 2. 起前端骨架（任意目录）
npm create vite@latest agent-web -- --template react-ts
cd agent-web && npm install

# 3. 在 vite.config.ts 的 defineConfig 里加 server.proxy：
#    "/api": { target: "http://127.0.0.1:8000", changeOrigin: true,
#              rewrite: (path) => path.replace(/^\/api/, "") }

# 4. 用本目录 App.tsx 替换 src/App.tsx，然后：
npm run dev   # 打开 http://localhost:5173
```

预期：页面显示后端 `status`、`mode`、`orchestrator` 与工具名单；停掉后端刷新，页面显示失败提示而非白屏。后续每节都复用这个 Vite 项目，只替换 `src/App.tsx`（个别节另加 `src/api.ts` / `src/sse.ts`）。
