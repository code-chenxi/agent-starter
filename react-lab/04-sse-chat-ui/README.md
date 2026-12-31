# 04 SSE 流式聊天界面 · 示例

对应文档：`docs/learning/stages/frontend/04-sse-chat-ui.md`。`sse.ts` 用 fetch 流式读取 `POST /agent/stream` 并逐帧解析，`App.tsx` 增量渲染、支持停止。

## 如何用 Vite 跑

先起后端并配好 `/api` 代理（见 `../01-environment-vite/README.md`），然后：

```bash
cp react-lab/04-sse-chat-ui/App.tsx react-lab/04-sse-chat-ui/sse.ts agent-web/src/
cd agent-web && npm run dev   # 打开 http://localhost:5173
```

预期：发 `calc 12*8+5`（mock 模式）依次看到思考中、工具调用进度、回答逐段出现；生成中点「停止」恢复输入且部分文本标记已取消；发 `delete record-1` 在完成时提示待审批与 `approval_id`。
