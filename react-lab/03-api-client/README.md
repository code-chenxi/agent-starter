# 03 调 FastAPI 接口 · 示例

对应文档：`docs/learning/stages/frontend/03-api-client.md`。`api.ts` 收口全部请求与类型，`App.tsx` 做会话增删改查、历史加载与同步 `POST /agent`。

## 如何用 Vite 跑

先起后端并配好 `/api` 代理（见 `../01-environment-vite/README.md`），然后：

```bash
cp react-lab/03-api-client/App.tsx react-lab/03-api-client/api.ts agent-web/src/
cd agent-web && npm run dev   # 打开 http://localhost:5173
```

预期：左栏是后端真实会话列表；新建/改名/删除即时生效且刷新仍在；发 `calc 12*8+5`（mock 模式）能看到回答与 `calculator` 工具步；发 `delete record-1` 显示待审批提示（确认按钮在 05 节）。停掉后端操作，界面显示后端错误信息而非白屏。
