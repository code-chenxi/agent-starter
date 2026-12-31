// 阶段 4 · 04 SSE 流式聊天界面：逐帧渲染 + 取消。
// 运行方式见同目录 README.md（App.tsx + sse.ts 一起复制进 src/）。
import { useRef, useState } from "react";
import { streamAgent, type AgentEvent } from "./sse";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  note?: string;
}

export default function App() {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [conversationId, setConversationId] = useState<string | undefined>();
  const [text, setText] = useState("");
  const [streaming, setStreaming] = useState(false);
  const [progress, setProgress] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const abortRef = useRef<AbortController | null>(null);

  const patchAssistant = (id: string, patch: Partial<ChatMessage>) =>
    setMessages((prev) =>
      prev.map((m) => (m.id === id ? { ...m, ...patch } : m)),
    );
  const appendToken = (id: string, chunk: string) =>
    setMessages((prev) =>
      prev.map((m) => (m.id === id ? { ...m, content: m.content + chunk } : m)),
    );

  const send = async () => {
    const trimmed = text.trim();
    if (!trimmed || trimmed.length > 500 || streaming) return;
    const assistantId = `local-${Date.now()}`;
    setText("");
    setError(null);
    setStreaming(true);
    setProgress("已发送…");
    setMessages((prev) => [
      ...prev,
      { id: `${assistantId}-user`, role: "user", content: trimmed },
      { id: assistantId, role: "assistant", content: "" },
    ]);
    const controller = new AbortController();
    abortRef.current = controller;
    let sawError = false;
    try {
      await streamAgent(trimmed, conversationId, {
        signal: controller.signal,
        onEvent: (e: AgentEvent) => {
          switch (e.type) {
            case "status":
              setProgress("思考中…");
              break;
            case "tool_call":
              setProgress(`调用工具 ${e.data.tool}…`);
              break;
            case "tool_result":
              setProgress(
                `工具 ${e.data.step.tool} ${e.data.step.status}` +
                  (e.data.step.result ? ` → ${e.data.step.result}` : ""),
              );
              break;
            case "token":
              // token 是完整回答切块逐段推送，追加到当前助手消息
              appendToken(assistantId, e.data.text);
              break;
            case "error":
              sawError = true;
              setError(`${e.data.error.message}（${e.data.error.code}）`);
              break;
            case "done": {
              // done 是唯一收口信号：校准会话 id 与全文
              if (e.data.conversation_id) {
                setConversationId(e.data.conversation_id);
              }
              if (e.data.result?.content) {
                patchAssistant(assistantId, { content: e.data.result.content });
              }
              if (e.data.status === "approval_required") {
                patchAssistant(assistantId, {
                  note: `待审批 approval_id=${e.data.approval_id ?? "?"}（05 节做确认按钮）`,
                });
              } else if (!e.data.ok && !sawError) {
                patchAssistant(assistantId, {
                  note: `本轮未完成（${e.data.reason ?? "unknown"}）`,
                });
              }
              break;
            }
          }
        },
      });
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        // 取消即断开：后端会把任务记为失败，已收到文本只是部分结果
        patchAssistant(assistantId, { note: "已取消（部分结果）" });
      } else {
        setError(err instanceof Error ? err.message : String(err));
      }
    } finally {
      setStreaming(false);
      setProgress(null);
      abortRef.current = null;
    }
  };

  return (
    <main style={{ fontFamily: "system-ui", padding: 16, maxWidth: 760, margin: "0 auto" }}>
      <h1>流式聊天</h1>
      <p>
        当前会话：{conversationId ?? "（未建，首发自动新建）"}。试试
        calc 12*8+5、multi 23*4 -&gt; review plan、delete record-1。
      </p>
      {error && <p role="alert" style={{ color: "crimson" }}>{error}</p>}
      <div style={{ whiteSpace: "pre-wrap" }}>
        {messages.map((m) => (
          <p key={m.id} style={{ textAlign: m.role === "user" ? "right" : "left" }}>
            <strong>{m.role === "user" ? "我" : "Agent"}：</strong>
            {m.content}
            {m.note && <em> {m.note}</em>}
          </p>
        ))}
        {progress && <p aria-live="polite">{progress}</p>}
      </div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void send();
        }}
        style={{ display: "flex", gap: 8 }}
      >
        <input
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="输入消息…（1-500 字）"
          disabled={streaming}
          style={{ flex: 1 }}
        />
        <button disabled={streaming || !text.trim() || text.trim().length > 500}>
          发送
        </button>
        {streaming && (
          <button type="button" onClick={() => abortRef.current?.abort()}>
            停止
          </button>
        )}
      </form>
    </main>
  );
}
