# 06 部署 · 示例

对应文档：`docs/learning/stages/frontend/06-deploy.md`。`App.tsx` 是部署自检页：显示打包时写死的 API 基地址并探活 `GET /health`。正式部署时把 05 节的界面按同样方式构建即可。

## 如何用 Vite 跑（构建 + 同源托管）

```bash
# 1. 起后端（仓库根；Compose 亦可，后端只绑 127.0.0.1:8000）
.venv/bin/python -m uvicorn app:app

# 2. 构建前端（沿用 01 节的 Vite 项目）
cp react-lab/06-deploy/App.tsx agent-web/src/App.tsx
cd agent-web && npm run build        # 产物在 dist/
npm run preview                      # 本地预览产物（无 /api 代理，探活失败属预期）

# 3. 同源托管：静态服务器服务 dist/，/api/ 反向代理到 127.0.0.1:8000
#    并去掉前缀、关响应缓冲（保 SSE 流式）、SPA 回退不吞 /api/。
#    Nginx 片段见文档 06 节代码示例。
```

跨源对照实验：`VITE_API_BASE=http://127.0.0.1:8000 npm run build` 后单独托管 `dist/`，后端不设白名单时复现 CORS 报错；再以 `AGENT_CORS_ORIGINS=<前端精确 Origin>` 重启后端验证恢复。注意 `VITE_API_BASE` 打包时写死，换地址必须重新构建；`AGENT_API_TOKEN` 绝不能进前端产物。
