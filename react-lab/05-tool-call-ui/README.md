# 05 工具调用展示 · 示例

对应文档：`docs/learning/stages/frontend/05-tool-call-ui.md`。`App.tsx` 自包含：流式事件归并成工具卡、需审批工具停在确认卡、历史任务步回看、刷新后找回未决审批。

## 如何用 Vite 跑

先起后端并配好 `/api` 代理（见 `../01-environment-vite/README.md`），然后：

```bash
cp react-lab/05-tool-call-ui/App.tsx agent-web/src/App.tsx
cd agent-web && npm run dev   # 打开 http://localhost:5173
```

预期：`calc 12*8+5` 显示一张 `calculator` 卡（参数/结果/耗时）；`multi 23*4 -> review plan` 显示两张卡；`delete record-1` 停在确认卡，批准后才执行并回显结果，拒绝则不执行；审批未决时输入禁用，刷新页面确认卡仍在。
