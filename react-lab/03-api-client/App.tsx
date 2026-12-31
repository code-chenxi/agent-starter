// 阶段 4 · 03 调 FastAPI 接口：会话 CRUD + 同步 POST /agent。
// 运行方式见同目录 README.md（App.tsx + api.ts 一起复制进 src/）。
import { useCallback, useEffect, useRef, useState } from "react";
import {
  ApiError,
  createConversation,
  deleteConversation,
  getConversation,
  listConversations,
  renameConversation,
  runAgent,
  type Conversation,
  type StoredMessage,
} from "./api";

interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
}

const errText = (e: unknown) =>
  e instanceof ApiError
    ? `${e.message}（${e.code}）`
    : e instanceof Error
      ? e.message
      : String(e);

export default function App() {
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  // 递增序号丢弃过期响应，避免快速切换会话时旧数据盖新数据
  const loadSeq = useRef(0);

  const refreshList = useCallback(async () => {
    setConversations(await listConversations());
  }, []);

  useEffect(() => {
    refreshList().catch((e: unknown) => setError(errText(e)));
  }, [refreshList]);

  const openConversation = async (id: string) => {
    const seq = ++loadSeq.current;
    setSelectedId(id);
    setError(null);
    try {
      const detail = await getConversation(id);
      if (seq !== loadSeq.current) return;
      setMessages(
        detail.messages
          .filter(
            (m): m is StoredMessage & { role: "user" | "assistant" } =>
              m.role === "user" || m.role === "assistant",
          )
          .map((m) => ({ id: m.id, role: m.role, content: m.content })),
      );
    } catch (e) {
      if (seq === loadSeq.current) setError(errText(e));
    }
  };

  const create = async () => {
    try {
      const conv = await createConversation();
      setConversations((prev) => [conv, ...prev]);
      setSelectedId(conv.id);
      setMessages([]);
    } catch (e) {
      setError(errText(e));
    }
  };

  const rename = async (conv: Conversation) => {
    const title = window.prompt("新标题", conv.title)?.trim();
    if (!title) return;
    try {
      const updated = await renameConversation(conv.id, title);
      setConversations((prev) =>
        prev.map((c) => (c.id === updated.id ? updated : c)),
      );
    } catch (e) {
      setError(errText(e));
    }
  };

  const remove = async (conv: Conversation) => {
    if (!window.confirm(`删除会话「${conv.title}」？不可恢复。`)) return;
    try {
      await deleteConversation(conv.id);
      setConversations((prev) => prev.filter((c) => c.id !== conv.id));
      if (selectedId === conv.id) {
        setSelectedId(null);
        setMessages([]);
      }
    } catch (e) {
      setError(errText(e));
    }
  };

  const send = async () => {
    const trimmed = text.trim();
    if (!trimmed || trimmed.length > 500 || busy) return;
    setBusy(true);
    setError(null);
    setText("");
    setMessages((prev) => [
      ...prev,
      { id: `local-${Date.now()}`, role: "user", content: trimmed },
    ]);
    try {
      const res = await runAgent(trimmed, selectedId ?? undefined);
      // 用响应校准会话（省略 conversation_id 时后端新建了会话）
      if (res.conversation_id !== selectedId) {
        setSelectedId(res.conversation_id);
        await refreshList();
      }
      const note =
        res.status === "approval_required"
          ? `\n（待审批：${res.pending_action?.tool ?? "工具"}，approval_id=${res.approval_id ?? "?"}，05 节做确认按钮）`
          : "";
      const steps = res.steps
        .map((s) => `· ${s.tool} ${s.status}${s.result ? ` → ${s.result}` : ""}`)
        .join("\n");
      setMessages((prev) => [
        ...prev,
        {
          id: res.task_id,
          role: "assistant",
          content: [res.result, steps, note].filter(Boolean).join("\n"),
        },
      ]);
    } catch (e) {
      setError(errText(e));
    } finally {
      setBusy(false);
    }
  };

  return (
    <main style={{ fontFamily: "system-ui", display: "flex", minHeight: "100vh" }}>
      <aside style={{ width: 240, borderRight: "1px solid #ddd", padding: 12 }}>
        <button onClick={create}>新建会话</button>
        <ul style={{ listStyle: "none", padding: 0 }}>
          {conversations.map((c) => (
            <li key={c.id} style={{ margin: "6px 0" }}>
              <button
                aria-current={c.id === selectedId}
                onClick={() => openConversation(c.id)}
                style={{ fontWeight: c.id === selectedId ? "bold" : "normal" }}
              >
                {c.title}
              </button>{" "}
              <button onClick={() => rename(c)}>改名</button>{" "}
              <button onClick={() => remove(c)}>删除</button>
            </li>
          ))}
        </ul>
      </aside>
      <section style={{ flex: 1, padding: 16, display: "flex", flexDirection: "column" }}>
        {error && <p role="alert" style={{ color: "crimson" }}>{error}</p>}
        <div style={{ flex: 1, whiteSpace: "pre-wrap" }}>
          {messages.length === 0 && <p>选一个会话，或直接发消息新建会话。试试 calc 12*8+5</p>}
          {messages.map((m) => (
            <p key={m.id} style={{ textAlign: m.role === "user" ? "right" : "left" }}>
              <strong>{m.role === "user" ? "我" : "Agent"}：</strong>
              {m.content}
            </p>
          ))}
          {busy && <p>思考中…</p>}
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
            disabled={busy}
            style={{ flex: 1 }}
          />
          <button disabled={busy || !text.trim() || text.trim().length > 500}>
            发送
          </button>
        </form>
      </section>
    </main>
  );
}
