// 阶段 4 · 02 组件与状态：本地假数据版聊天骨架。
// 数据形状对齐后端 app/persistence/models.py，03 节只换数据来源。
// 运行方式见同目录 README.md（复制为 Vite 项目的 src/App.tsx）。
import { useState } from "react";

interface Conversation {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

interface Message {
  id: string;
  conversation_id: string;
  role: "system" | "user" | "assistant" | "tool";
  content: string;
  created_at: string;
}

const now = () => new Date().toISOString();
let seq = 100;
const nextId = (prefix: string) => `${prefix}-${++seq}`;

const initialConversations: Conversation[] = [
  { id: "conv-1", title: "计算演示", created_at: now(), updated_at: now() },
  { id: "conv-2", title: "待办演示", created_at: now(), updated_at: now() },
];

const initialMessages: Message[] = [
  { id: "msg-1", conversation_id: "conv-1", role: "user", content: "calc 12*8+5", created_at: now() },
  { id: "msg-2", conversation_id: "conv-1", role: "assistant", content: "结果是 101", created_at: now() },
  { id: "msg-3", conversation_id: "conv-2", role: "user", content: "todo 明天下午3点开会", created_at: now() },
  { id: "msg-4", conversation_id: "conv-2", role: "assistant", content: "已添加待办：明天下午3点开会", created_at: now() },
];

function ConversationList(props: {
  items: Conversation[];
  selectedId: string | null;
  onSelect: (id: string) => void;
  onCreate: () => void;
}) {
  return (
    <aside style={{ width: 220, borderRight: "1px solid #ddd", padding: 12 }}>
      <button onClick={props.onCreate}>新建会话</button>
      <ul style={{ listStyle: "none", padding: 0 }}>
        {props.items.map((c) => (
          <li key={c.id}>
            <button
              aria-current={c.id === props.selectedId}
              onClick={() => props.onSelect(c.id)}
              style={{
                fontWeight: c.id === props.selectedId ? "bold" : "normal",
              }}
            >
              {c.title}
            </button>
          </li>
        ))}
      </ul>
    </aside>
  );
}

function MessageList(props: { items: Message[] }) {
  const visible = props.items.filter(
    (m) => m.role === "user" || m.role === "assistant",
  );
  if (visible.length === 0) return <p>暂无消息，发一条试试。</p>;
  return (
    <div>
      {visible.map((m) => (
        <p key={m.id} style={{ textAlign: m.role === "user" ? "right" : "left" }}>
          <strong>{m.role === "user" ? "我" : "Agent"}：</strong>
          {m.content}
        </p>
      ))}
    </div>
  );
}

function Composer(props: { onSend: (text: string) => void }) {
  const [text, setText] = useState("");
  const trimmed = text.trim();
  // 与后端 AgentRequest.text 一致：1-500 字
  const valid = trimmed.length >= 1 && trimmed.length <= 500;
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        if (!valid) return;
        props.onSend(trimmed);
        setText("");
      }}
      style={{ display: "flex", gap: 8 }}
    >
      <input
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="输入消息…"
        style={{ flex: 1 }}
      />
      <button disabled={!valid}>发送</button>
      <span>{trimmed.length}/500</span>
    </form>
  );
}

export default function App() {
  const [conversations, setConversations] = useState(initialConversations);
  const [messages, setMessages] = useState(initialMessages);
  const [selectedId, setSelectedId] = useState<string | null>("conv-1");

  const createConversation = () => {
    const conv: Conversation = {
      id: nextId("conv"),
      title: "新会话",
      created_at: now(),
      updated_at: now(),
    };
    setConversations((prev) => [conv, ...prev]);
    setSelectedId(conv.id);
  };

  const send = (text: string) => {
    if (!selectedId) return;
    const msg: Message = {
      id: nextId("msg"),
      conversation_id: selectedId,
      role: "user",
      content: text,
      created_at: now(),
    };
    // 函数式更新 + 新数组：连发不丢消息
    setMessages((prev) => [...prev, msg]);
  };

  return (
    <main style={{ fontFamily: "system-ui", display: "flex", minHeight: "100vh" }}>
      <ConversationList
        items={conversations}
        selectedId={selectedId}
        onSelect={setSelectedId}
        onCreate={createConversation}
      />
      <section style={{ flex: 1, padding: 16, display: "flex", flexDirection: "column" }}>
        <div style={{ flex: 1 }}>
          <MessageList
            items={messages.filter((m) => m.conversation_id === selectedId)}
          />
        </div>
        <Composer onSend={send} />
      </section>
    </main>
  );
}
