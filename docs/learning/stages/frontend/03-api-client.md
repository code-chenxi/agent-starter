# 03 调 FastAPI 接口

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套：`react-lab/03-api-client/`（`api.ts` + `App.tsx`）。项目落点：`app/main.py` 的会话与 `POST /agent` 路由、`app/core/errors.py` 的错误信封、`app/core/auth.py` 的 Bearer Token。

## 目标

- 把 02 节的假数据换成真实接口：会话列表/新建/重命名/删除、打开会话看历史、同步发一轮 `POST /agent`；
- 所有请求收口到一个 `api.ts`：基地址、JSON、错误信封、（可选）Token 只写一处；
- 接口形状用 TypeScript 类型对齐后端，错误按 `error.code` 分支而不是猜状态码。

## 必要概念

### 先对照真实形状，再写类型

本节用到的端点（以 `app/main.py` 为准，`http://127.0.0.1:8000/docs` 可查）：

| 端点 | 入 | 出 |
|---|---|---|
| `GET /conversations?limit=50&offset=0&q=` | 查询参数（`limit` 1–200） | `Conversation[]` 直接数组，无分页信封 |
| `POST /conversations`（201） | `{title?}`（≤200 字） | `Conversation` |
| `GET /conversations/{id}` | — | `{conversation, messages, messages_total, messages_truncated, tasks, tasks_total, tasks_truncated}` |
| `PATCH /conversations/{id}` | `{title}`（必填非空） | `Conversation` |
| `DELETE /conversations/{id}` | — | `{deleted, conversation_id, deleted_counts}` |
| `POST /agent` | `{text, conversation_id?}`（`text` 1–500 字） | `{request_id, status, stopped_reason, tool, args, result, steps, model_calls, usage, conversation_id, task_id, approval_id?, pending_action?}` |

`POST /agent` 的 `result` 是回答文本，`steps` 是工具执行记录数组（每步含 `step`、`tool_call_id`、`tool`、`arguments`、`status`、`result`、`error_code`、`duration_ms`，见 `app/agent/models.py` 的 `ToolExecutionStep`）；省略 `conversation_id` 会新建会话并在响应里返回其 id。待审批时 `status` 为 `approval_required`，另带 `approval_id` 与 `pending_action: {tool, arguments}`——05 节处理。

### 统一错误信封

HTTP 错误体一律是 `{"error": {"code", "message", "request_id"}}`（`app/core/errors.py`），422 校验错误另有 `error.details`。前端封装把非 2xx 统一抛成带 `code` 的 `ApiError`，界面按码分支：`CONVERSATION_NOT_FOUND`（404，会话已被删）就刷新列表，`CONVERSATION_BUSY`（409，该会话有未完成任务/待审批）就提示先处理，`UNAUTHORIZED`（401）提示 Token 问题，`VALIDATION_ERROR`（422）把 `details` 显示在表单旁。`fetch` 本身只在网络层失败时 reject，HTTP 4xx/5xx 不抛——必须自己查 `res.ok`，这是最常见的漏判。

### Token 只在需要时带，且不进代码仓库

后端默认不鉴权；设了 `AGENT_API_TOKEN` 后除 `/health` 外都要求 `Authorization: Bearer <token>`。前端封装预留 `setApiToken()` 注入请求头，Token 来源只能是用户运行时输入（如存 `sessionStorage`），绝不能硬编码或写进 `VITE_` 变量打包发布（01 节铁律）。本地开发默认不设 Token，这条路先留接口不启用。

### 加载、竞态与乐观更新的边界

每个请求都有三态：加载中、成功、失败，界面都要有对应呈现。快速切换会话时旧请求可能后返回盖掉新数据——用递增序号或 `AbortController` 丢弃过期响应。新建/重命名/删除可以先改界面再等确认（乐观更新），但失败必须回滚并提示；发消息这种有副作用且结果不确定的操作不要乐观伪造助手回复，老实等响应（04 节用流式改善体感）。

## 动手任务

在 01 节的 Vite 项目（已配 `/api` 代理）上，把 02 节骨架接上真接口：

1. 写 `src/api.ts`：`request<T>()` 封装（基地址默认 `/api`，可由 `VITE_API_BASE` 覆盖）、`ApiError`、以及 `listConversations` / `createConversation` / `getConversation` / `renameConversation` / `deleteConversation` / `runAgent` 六个函数与对应类型。
2. 会话列表：页面加载时拉 `GET /conversations`；「新建」调 `POST /conversations` 后把返回记录插到列表头并选中；重命名、删除走 `PATCH`/`DELETE`，删除前二次确认。
3. 历史消息：选中会话时拉 `GET /conversations/{id}`，渲染 `messages`（只显示 `user`/`assistant`）；注意响应是信封对象、消息在 `messages` 字段里，别把整个响应当数组。
4. 同步发送：调 `POST /agent`，期间禁用输入并显示「思考中」；成功后把用户消息与 `result` 追加进消息列表，并用响应 `conversation_id` 校准当前会话（新建会话场景）；失败按 `error.code` 显示后端 `message`。
5. 验证工具轮次：mock 模式发 `calc 12*8+5`，确认 `steps` 里有一条 `calculator` 的 `completed` 记录、回答含结果；发 `delete record-1`，确认响应 `status` 为 `approval_required` 且带 `approval_id`（先只显示提示，05 节做确认按钮）。

## 代码示例

节选自配套 `api.ts`：一个封装吃掉所有端点的共性。

```ts
const BASE = import.meta.env.VITE_API_BASE ?? "/api";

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
    const body = (await res.json().catch(() => null)) as
      | { error?: { code?: string; message?: string; request_id?: string } }
      | null;
    throw new ApiError(
      res.status,
      body?.error?.code ?? "HTTP_ERROR",
      body?.error?.message ?? `请求失败（HTTP ${res.status}）`,
      body?.error?.request_id,
    );
  }
  return (await res.json()) as T;
}

export interface AgentResponse {
  request_id: string;
  status: string;
  stopped_reason: string;
  result: string;
  steps: ToolStep[];
  conversation_id: string;
  task_id: string;
  approval_id?: string;
  pending_action?: { tool: string; arguments: Record<string, unknown> };
}

export const runAgent = (text: string, conversationId?: string) =>
  request<AgentResponse>("/agent", {
    method: "POST",
    body: JSON.stringify({ text, conversation_id: conversationId ?? null }),
  });
```

## 官方文档

- React 中文：[与 Effect 同步](https://zh-hans.react.dev/learn/synchronizing-with-effects)、[你可能不需要 Effect](https://zh-hans.react.dev/learn/you-might-not-need-an-effect)
- MDN：[使用 Fetch API](https://developer.mozilla.org/zh-CN/docs/Web/API/Fetch_API/Using_Fetch)、[AbortController](https://developer.mozilla.org/zh-CN/docs/Web/API/AbortController)
- TypeScript：[泛型](https://www.typescriptlang.org/docs/handbook/2/generics.html)

## 验收标准

- [ ] 会话的增删改查与历史加载全部走真实接口，刷新页面数据仍在（后端已持久化）；
- [ ] 所有请求经 `api.ts` 一处封装，组件里没有散落的 `fetch` 与硬编码地址；
- [ ] 停掉后端或传错会话 id 时，界面显示后端 `error.message`（或明确的网络失败提示），不白屏、不吞错；
- [ ] `calc 12*8+5` 能看到工具步记录；快速切换会话不串数据。

## 常见坑

- **以为 fetch 对 404 会抛错**：不会，必须查 `res.ok` 并解析错误信封。
- **把列表响应和详情响应搞混**：`GET /conversations` 直接是数组，`GET /conversations/{id}` 是含 `messages` 的信封。
- **`conversation_id` 传空字符串**：后端校验非空，省略字段或传 `null` 才是新建会话。
- **竞态盖数据**：连点两个会话，慢的旧响应后到覆盖新列表——序号/Abort 丢弃过期结果。
- **Token 硬编码进前端**：打包即公开；只允许运行时输入，本地默认不开鉴权。
