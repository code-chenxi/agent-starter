# 02 组件与状态 · 示例

对应文档：`docs/learning/stages/frontend/02-components-state.md`。本目录 `App.tsx` 是本地假数据版聊天骨架：会话列表、消息列表、输入框三个组件，状态在父组件 `App`。本节不需要后端。

## 如何用 Vite 跑

沿用 01 节建好的 Vite 项目（没有则先按 `../01-environment-vite/README.md` 建）：

```bash
cp react-lab/02-components-state/App.tsx agent-web/src/App.tsx
cd agent-web && npm run dev   # 打开 http://localhost:5173
```

预期：切换会话右栏消息随之切换；「新建会话」插入并选中空会话；发送消息追加到当前会话并清空输入；空文本或超过 500 字时发送按钮禁用。
