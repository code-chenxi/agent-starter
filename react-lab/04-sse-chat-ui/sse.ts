// 阶段 4 · 04 SSE 流式聊天界面：fetch 读 POST /agent/stream。
// EventSource 只发 GET、带不了请求体与 Authorization 头，
// 本项目流式端点是 POST，只能 fetch + ReadableStream 手动解析。
// 帧格式对照 app/api/sse.py，事件形状对照 app/agent/loop.py。
// 复制为 Vite 项目的 src/sse.ts。

const BASE: string = import.meta.env.VITE_API_BASE ?? "/api";

export interface ToolStep {
  step: number;
  tool_call_id: string;
  tool: string;
  arguments: Record<string, unknown>;
  status: "completed" | "failed" | "rejected" | "pending_approval" | "cancelled";
  result: string | null;
  error_code: string | null;
  error_message: string | null;
  duration_ms: number;
}

export interface DoneData {
  ok: boolean;
  conversation_id?: string;
  task_id?: string;
  // 待审批时 status="approval_required" 并带 approval_id；
  // 注意流式 done 不带 pending_action（那是同步版字段）。
  status?: string;
  approval_id?: string;
  reason?: string;
  request_id?: string;
  result?: {
    request_id: string;
    content: string | null;
    steps: ToolStep[];
    stopped_reason: string;
    usage: { prompt_tokens: number; completion_tokens: number; total_tokens: number };
  };
}

export type AgentEvent =
  | { type: "status"; data: { stage: string; request_id: string; max_steps?: number } }
  | {
      type: "tool_call";
      data: {
        step: number;
        tool_call_id: string;
        tool: string;
        arguments: Record<string, unknown>;
      };
    }
  | { type: "tool_result"; data: { step: ToolStep } }
  | { type: "token"; data: { text: string } }
  | { type: "error"; data: { error: { code: string; message: string; request_id: string } } }
  | { type: "done"; data: DoneData };

/** 解析一帧 SSE 文本（不含结尾空行）；无 data 行返回 null。 */
export function parseFrame(frame: string): AgentEvent | null {
  let type = "message";
  const dataLines: string[] = [];
  for (const line of frame.split("\n")) {
    if (line.startsWith("event:")) type = line.slice("event:".length).trim();
    else if (line.startsWith("data:")) dataLines.push(line.slice("data:".length).trim());
  }
  if (dataLines.length === 0) return null;
  return { type, data: JSON.parse(dataLines.join("\n")) } as AgentEvent;
}

export async function streamAgent(
  text: string,
  conversationId: string | undefined,
  opts: {
    signal?: AbortSignal;
    token?: string | null;
    onEvent: (e: AgentEvent) => void;
  },
): Promise<void> {
  const res = await fetch(`${BASE}/agent/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      ...(opts.token ? { Authorization: `Bearer ${opts.token}` } : {}),
    },
    body: JSON.stringify({ text, conversation_id: conversationId ?? null }),
    signal: opts.signal,
  });
  if (!res.ok || !res.body) {
    // 流开始前的失败（校验/会话不存在/鉴权/限流）：HTTP 错误信封。
    // 流开始后的失败走 error 事件 + ok:false 的 done，不走这里。
    const body = (await res.json().catch(() => null)) as {
      error?: { code?: string; message?: string };
    } | null;
    throw new Error(
      body?.error?.message ?? `请求失败（HTTP ${res.status}）`,
    );
  }
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) break;
    // {stream:true}：多字节中文可能被切在分块边界上
    buffer += decoder.decode(value, { stream: true });
    // 网络分块与帧边界无关：只切完整的帧，余数留回缓冲区
    let sep: number;
    while ((sep = buffer.indexOf("\n\n")) >= 0) {
      const frame = buffer.slice(0, sep);
      buffer = buffer.slice(sep + 2);
      const event = parseFrame(frame);
      if (event) opts.onEvent(event);
    }
  }
  buffer += decoder.decode();
  if (buffer.trim()) {
    const event = parseFrame(buffer);
    if (event) opts.onEvent(event);
  }
}
