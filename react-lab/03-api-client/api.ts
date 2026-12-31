// 阶段 4 · 03 调 FastAPI 接口：所有请求收口到这一处。
// 端点与形状对照 app/main.py；错误信封对照 app/core/errors.py。
// 复制为 Vite 项目的 src/api.ts。

const BASE: string = import.meta.env.VITE_API_BASE ?? "/api";

export class ApiError extends Error {
  status: number;
  code: string;
  requestId?: string;

  constructor(status: number, code: string, message: string, requestId?: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.requestId = requestId;
  }
}

// 后端默认不鉴权；设了 AGENT_API_TOKEN 后除 /health 外要求
// Authorization: Bearer <token>。Token 只能运行时注入
// （用户输入），绝不能硬编码或写进 VITE_ 变量打包发布。
let apiToken: string | null = null;
export function setApiToken(token: string | null) {
  apiToken = token;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(apiToken ? { Authorization: `Bearer ${apiToken}` } : {}),
      ...init?.headers,
    },
  });
  if (!res.ok) {
    // fetch 对 HTTP 4xx/5xx 不抛错，必须自己查 res.ok 并解析
    // 统一错误信封 {error: {code, message, request_id}}。
    const body = (await res.json().catch(() => null)) as {
      error?: { code?: string; message?: string; request_id?: string };
    } | null;
    throw new ApiError(
      res.status,
      body?.error?.code ?? "HTTP_ERROR",
      body?.error?.message ?? `请求失败（HTTP ${res.status}）`,
      body?.error?.request_id,
    );
  }
  return (await res.json()) as T;
}

// ---- 与后端记录对齐的类型（app/persistence/models.py 等）----

export interface Conversation {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

export interface StoredMessage {
  id: string;
  conversation_id: string;
  role: "system" | "user" | "assistant" | "tool";
  content: string;
  created_at: string;
}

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

export interface ConversationDetail {
  conversation: Conversation;
  messages: StoredMessage[];
  messages_total: number;
  messages_truncated: boolean;
  tasks: unknown[];
  tasks_total: number;
  tasks_truncated: boolean;
}

export interface AgentResponse {
  request_id: string;
  status: string;
  stopped_reason: string;
  tool: string | null;
  args: Record<string, unknown>;
  result: string;
  steps: ToolStep[];
  model_calls: number;
  usage: { prompt_tokens: number; completion_tokens: number; total_tokens: number };
  conversation_id: string;
  task_id: string;
  approval_id?: string;
  pending_action?: { tool: string; arguments: Record<string, unknown> };
}

// ---- 端点函数 ----

// GET /conversations 直接返回数组（无分页信封）
export const listConversations = () =>
  request<Conversation[]>("/conversations?limit=50&offset=0");

export const createConversation = (title?: string) =>
  request<Conversation>("/conversations", {
    method: "POST",
    body: JSON.stringify({ title: title ?? null }),
  });

export const getConversation = (id: string) =>
  request<ConversationDetail>(`/conversations/${encodeURIComponent(id)}`);

export const renameConversation = (id: string, title: string) =>
  request<Conversation>(`/conversations/${encodeURIComponent(id)}`, {
    method: "PATCH",
    body: JSON.stringify({ title }),
  });

export const deleteConversation = (id: string) =>
  request<{ deleted: boolean; conversation_id: string }>(
    `/conversations/${encodeURIComponent(id)}`,
    { method: "DELETE" },
  );

// 省略 conversation_id（传 null）= 新建会话，响应带回其 id
export const runAgent = (text: string, conversationId?: string) =>
  request<AgentResponse>("/agent", {
    method: "POST",
    body: JSON.stringify({ text, conversation_id: conversationId ?? null }),
  });
