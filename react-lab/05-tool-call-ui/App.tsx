// 阶段 4 · 05 工具调用展示：工具卡 + 审批确认 + 历史回看。
// 自包含示例（流式解析与 04 节 sse.ts 相同思路，压缩内联）。
// 运行方式见同目录 README.md（复制为 Vite 项目的 src/App.tsx）。
import { useCallback, useEffect, useState } from "react";

const BASE: string = import.meta.env.VITE_API_BASE ?? "/api";

// ---- 类型：对照 app/agent/models.py 与 app/persistence/models.py ----

type StepStatus =
  | "completed" | "failed" | "rejected" | "pending_approval" | "cancelled";

interface ToolStep {
  step: number;
  tool_call_id: string;
  tool: string;
  arguments: Record<string, unknown>;
  status: StepStatus;
  result: string | null;
  error_code: string | null;
  error_message: string | null;
  duration_ms: number;
}

interface ToolCard {
  toolCallId: string;
  step: number;
  tool: string;
  arguments: Record<string, unknown>;
  status: StepStatus | "running";
  result?: string | null;
  errorCode?: string | null;
  errorMessage?: string | null;
  durationMs?: number;
}

interface Approval {
  id: string;
  task_id: string;
  conversation_id: string;
  tool_call_id: string;
  tool_name: string;
  arguments: Record<string, unknown>;
  status: "pending" | "executing" | "approved" | "rejected" | "failed";
  result: string | null;
  error_code: string | null;
  error_message: string | null;
  expires_at: string | null;
}

interface AgentTask {
  id: string;
  status: string;
  input_text: string;
  output_text: string | null;
  steps: ToolStep[];
}

type AgentEvent =
  | { type: "status"; data: { stage: string; request_id: string } }
  | { type: "tool_call"; data: { step: number; tool_call_id: string; tool: string; arguments: Record<string, unknown> } }
  | { type: "tool_result"; data: { step: ToolStep } }
  | { type: "token"; data: { text: string } }
  | { type: "error"; data: { error: { code: string; message: string; request_id: string } } }
  | {
      type: "done";
      data: {
        ok: boolean;
        conversation_id?: string;
        task_id?: string;
        status?: string;
        approval_id?: string;
        reason?: string;
        result?: { content: string | null; steps: ToolStep[] };
      };
    };

// ---- 极简请求封装（完整版见 03 节 api.ts）----

async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!res.ok) {
    const body = (await res.json().catch(() => null)) as {
      error?: { code?: string; message?: string };
    } | null;
    throw new Error(
      body?.error?.message
        ? `${body.error.message}（${body.error.code ?? res.status}）`
        : `请求失败（HTTP ${res.status}）`,
    );
  }
  return (await res.json()) as T;
}

async function streamAgent(
  text: string,
  conversationId: string | undefined,
  onEvent: (e: AgentEvent) => void,
): Promise<void> {
  const res = await fetch(`${BASE}/agent/stream`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, conversation_id: conversationId ?? null }),
  });
  if (!res.ok || !res.body) {
    const body = (await res.json().catch(() => null)) as {
      error?: { message?: string };
    } | null;
    throw new Error(body?.error?.message ?? `请求失败（HTTP ${res.status}）`);
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    let sep: number;
    while ((sep = buffer.indexOf("\n\n")) >= 0) {
      const frame = buffer.slice(0, sep);
      buffer = buffer.slice(sep + 2);
      let type = "message";
      const data: string[] = [];
      for (const line of frame.split("\n")) {
        if (line.startsWith("event:")) type = line.slice(6).trim();
        else if (line.startsWith("data:")) data.push(line.slice(5).trim());
      }
      if (data.length) {
        onEvent({ type, data: JSON.parse(data.join("\n")) } as AgentEvent);
      }
    }
  }
}

// ---- 卡片状态归并：tool_call 建卡，tool_result 按 tool_call_id 更新 ----

function applyEvent(cards: ToolCard[], e: AgentEvent): ToolCard[] {
  if (e.type === "tool_call") {
    return [
      ...cards,
      {
        toolCallId: e.data.tool_call_id,
        step: e.data.step,
        tool: e.data.tool,
        arguments: e.data.arguments,
        status: "running",
      },
    ];
  }
  if (e.type === "tool_result") {
    const s = e.data.step;
    return cards.map((c) =>
      c.toolCallId === s.tool_call_id
        ? {
            ...c,
            status: s.status,
            result: s.result,
            errorCode: s.error_code,
            errorMessage: s.error_message,
            durationMs: s.duration_ms,
          }
        : c,
    );
  }
  return cards;
}

// 批准后 task.steps 里同一 tool_call_id 有两条（pending_approval
// + completed），去重保留最后一条，避免重复 key 与双卡。
const stepsToCards = (steps: ToolStep[]): ToolCard[] => {
  const byId = new Map<string, ToolCard>();
  for (const s of steps) byId.set(s.tool_call_id, stepToCard(s));
  return [...byId.values()].sort((a, b) => a.step - b.step);
};

const stepToCard = (s: ToolStep): ToolCard => ({
  toolCallId: s.tool_call_id,
  step: s.step,
  tool: s.tool,
  arguments: s.arguments,
  status: s.status,
  result: s.result,
  errorCode: s.error_code,
  errorMessage: s.error_message,
  durationMs: s.duration_ms,
});

const STATUS_LABEL: Record<ToolCard["status"], string> = {
  running: "调用中",
  completed: "已完成",
  failed: "失败",
  rejected: "已拒绝",
  pending_approval: "待审批",
  cancelled: "已取消",
};

function ToolCallCard(props: { card: ToolCard }) {
  const c = props.card;
  // 参数与结果是不可信文本：只作纯文本渲染，绝不用 innerHTML
  return (
    <div style={{ border: "1px solid #ccc", borderRadius: 8, padding: 10, margin: "8px 0" }}>
      <strong>
        #{c.step} {c.tool}
      </strong>{" "}
      <span>{STATUS_LABEL[c.status]}</span>
      {c.durationMs !== undefined && <span> · {Math.round(c.durationMs)} ms</span>}
      <pre style={{ whiteSpace: "pre-wrap", margin: "6px 0" }}>
        参数 {JSON.stringify(c.arguments)}
      </pre>
      {c.result && <p style={{ whiteSpace: "pre-wrap" }}>结果：{c.result}</p>}
      {c.errorCode && (
        <p style={{ color: "crimson" }}>
          {c.errorCode}：{c.errorMessage ?? ""}
        </p>
      )}
    </div>
  );
}

export default function App() {
  const [conversationId, setConversationId] = useState<string | undefined>();
  const [answer, setAnswer] = useState("");
  const [cards, setCards] = useState<ToolCard[]>([]);
  const [approval, setApproval] = useState<Approval | null>(null);
  const [deciding, setDeciding] = useState(false);
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // 刷新后找回未决审批：列表是摘要记录（无 arguments），
  // 先用 GET /approvals?status=pending 找 id，再查详情渲染确认卡
  const loadPending = useCallback(async () => {
    const body = await api<{
      approvals: { id: string; conversation_id: string }[];
    }>("/approvals?status=pending&limit=20&offset=0");
    if (body.approvals.length > 0) {
      const detail = await api<Approval>(
        `/approvals/${encodeURIComponent(body.approvals[0].id)}`,
      );
      setApproval(detail);
      setConversationId(detail.conversation_id);
    }
  }, []);

  useEffect(() => {
    loadPending().catch(() => undefined);
  }, [loadPending]);

  // 历史回看：会话详情的 tasks[].steps 映射成同样的卡片
  const loadHistory = async () => {
    if (!conversationId) return;
    try {
      const detail = await api<{ tasks: AgentTask[] }>(
        `/conversations/${encodeURIComponent(conversationId)}`,
      );
      const last = detail.tasks[detail.tasks.length - 1];
      if (last) {
        setCards(stepsToCards(last.steps));
        setAnswer(last.output_text ?? "");
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    }
  };

  const send = async () => {
    const trimmed = text.trim();
    if (!trimmed || trimmed.length > 500 || busy || approval) return;
    setBusy(true);
    setError(null);
    setText("");
    setAnswer("");
    setCards([]);
    try {
      await streamAgent(trimmed, conversationId, (e) => {
        setCards((prev) => applyEvent(prev, e));
        if (e.type === "token") setAnswer((prev) => prev + e.data.text);
        if (e.type === "error") {
          setError(`${e.data.error.message}（${e.data.error.code}）`);
        }
        if (e.type === "done") {
          if (e.data.conversation_id) setConversationId(e.data.conversation_id);
          if (e.data.result?.content) setAnswer(e.data.result.content);
          if (e.data.status === "approval_required" && e.data.approval_id) {
            // 流式 done 不带 pending_action：查审批详情渲染确认卡
            api<Approval>(`/approvals/${encodeURIComponent(e.data.approval_id)}`)
              .then(setApproval)
              .catch((err: unknown) =>
                setError(err instanceof Error ? err.message : String(err)),
              );
          }
        }
      });
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setBusy(false);
    }
  };

  const decide = async (action: "approve" | "reject") => {
    if (!approval || deciding) return;
    setDeciding(true);
    setError(null);
    try {
      // 批准后工具才执行；响应 {approval, task} 回显结果。
      // 批准不会让模型自动续跑生成新回答。
      const body = await api<{ approval: Approval; task: AgentTask | null }>(
        `/approvals/${encodeURIComponent(approval.id)}/${action}`,
        { method: "POST" },
      );
      setApproval(null);
      if (body.task) setCards(stepsToCards(body.task.steps));
      setAnswer(
        body.approval.status === "approved"
          ? `已批准并执行 ${body.approval.tool_name}：${body.approval.result ?? ""}`
          : `已拒绝 ${body.approval.tool_name}，未执行。`,
      );
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setDeciding(false);
    }
  };

  return (
    <main style={{ fontFamily: "system-ui", padding: 16, maxWidth: 760, margin: "0 auto" }}>
      <h1>工具调用与审批</h1>
      <p>
        试试 calc 12*8+5（直接执行）、multi 23*4 -&gt; review plan（两步）、
        delete record-1（需审批，停在确认卡）。
      </p>
      {error && <p role="alert" style={{ color: "crimson" }}>{error}</p>}
      {cards.map((c) => (
        <ToolCallCard key={c.toolCallId} card={c} />
      ))}
      {answer && <p style={{ whiteSpace: "pre-wrap" }}>Agent：{answer}</p>}
      {approval && (
        <div style={{ border: "2px solid orange", borderRadius: 8, padding: 12 }}>
          <strong>待确认的危险操作</strong>
          <p>
            将要执行 {approval.tool_name}，参数{" "}
            {JSON.stringify(approval.arguments)}
            {approval.expires_at && `（过期时间 ${approval.expires_at}）`}
          </p>
          <button disabled={deciding} onClick={() => decide("approve")}>
            批准执行
          </button>{" "}
          <button disabled={deciding} onClick={() => decide("reject")}>
            拒绝
          </button>
          <p>审批未决期间不能继续发消息（后端会返回 409 CONVERSATION_BUSY）。</p>
        </div>
      )}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void send();
        }}
        style={{ display: "flex", gap: 8, marginTop: 12 }}
      >
        <input
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder={approval ? "先处理上面的审批…" : "输入消息…（1-500 字）"}
          disabled={busy || approval !== null}
          style={{ flex: 1 }}
        />
        <button
          disabled={busy || approval !== null || !text.trim() || text.trim().length > 500}
        >
          发送
        </button>
        <button type="button" disabled={!conversationId} onClick={loadHistory}>
          回看历史
        </button>
      </form>
    </main>
  );
}
