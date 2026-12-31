# 04 SSE 流式聊天界面

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套：`react-lab/04-sse-chat-ui/`（`sse.ts` + `App.tsx`）。项目落点：`app/main.py` 的 `POST /agent/stream`、`app/api/sse.py` 的帧格式、`app/agent/models.py` 的 `EventType`、`app/agent/loop.py` 的事件产出顺序。

## 目标

- 用 `fetch` 流式读取 `POST /agent/stream`，逐帧解析 SSE 并增量渲染；
- 按事件类型驱动界面：状态提示、工具进度、回答逐段出现、错误显形；
- 支持中途取消（`AbortController`），并以 `done` 事件的结构化结果收口校准。

## 必要概念

### 为什么不能用 EventSource

浏览器原生 `EventSource` 只发 GET、不能带请求体和自定义头。本项目流式端点是 `POST /agent/stream`，入参 `{text, conversation_id?}` 与同步版相同，还可能要带 `Authorization`——只能用 `fetch` + `response.body.getReader()` 手动读流。好处是取消、错误处理都与普通请求一致。

### 帧格式与事件表

服务端 `format_sse()`（`app/api/sse.py`）每帧固定两行加空行：`event: <类型>\ndata: <单行 JSON>\n\n`。事件共六种（`app/agent/models.py` 的 `EventType`），`data` 形状以产出代码为准：

| 事件 | `data` 形状 | 界面动作 |
|---|---|---|
| `status` | `{stage: "started", request_id, max_steps, max_tool_calls_per_turn}` | 显示「已开始/思考中」 |
| `tool_call` | `{step, tool_call_id, tool, arguments}` | 插入一张「调用中」工具卡（05 节细化） |
| `tool_result` | `{step: ToolExecutionStep}`（含 `status`、`result`、`error_code`、`duration_ms`） | 按 `step.tool_call_id` 更新对应卡 |
| `token` | `{text}` | 把片段追加到当前助手消息 |
| `error` | `{error: {code, message, request_id}}` | 显示错误条；其后必跟 `ok: false` 的 `done` |
| `done` | `{ok, conversation_id, task_id, result?, status?, approval_id?, reason?, request_id?}` | 收口：校准会话 id、结束加载态 |

注意三点。其一，`token` 是完整回答切块后逐段推送（`app/agent/loop.py` 对 `response.content` 切块），不是模型逐 token 生成，界面文案别误导。其二，流开始后的失败改不了 HTTP 状态码，一律走 `error` 事件 + `ok: false` 的 `done`（`reason` 如 `model_error`、`conversation_busy`、`max_steps`）；只有流开始前的失败（校验、会话不存在、鉴权/限流）才是 HTTP 错误信封，封装要两种都处理。其三，`done.result` 是 `AgentRunResult`（含 `content`、`steps`、`stopped_reason`、`usage`），待审批时 `done` 另带 `status: "approval_required"` 与 `approval_id`，但**不带** `pending_action`（那是同步版字段），待审批详情要再查 `GET /approvals/{approval_id}`（05 节）。

### 增量解析：半包与粘包

网络分块与 SSE 帧边界无关：一次 `read()` 可能拿到半帧或多帧。正确做法是维护字符串缓冲区，`TextDecoder` 用 `{stream: true}` 解码（多字节中文可能被切在块边界），按 `\n\n` 切出完整帧、余数留回缓冲区，流结束后再处理残余。每帧内按行取 `event:` 与 `data:`（`data:` 可能多行，按 SSE 规范用 `\n` 拼接后 `JSON.parse`）。

### 取消即断开

`AbortController.abort()` 会断开连接，后端 `app/api/streaming.py` 检测到断开后取消执行并把任务记为失败。所以「停止」按钮不是只停界面动画，而是真的终止这一轮——界面要把已收到的部分标记为「已取消」，不要假装成功。

## 动手任务

把 03 节的同步发送换成流式，其余会话逻辑不变：

1. 写 `src/sse.ts`：`streamAgent(text, conversationId, {signal, onEvent})`——发 POST、查 `res.ok`（非 2xx 按错误信封抛 `ApiError`）、用 reader 循环读流、缓冲区切帧、逐帧回调类型化事件。
2. 界面状态：发送时先追加用户消息与一条空的助手消息（本地临时 id）；`token` 到达就往这条消息尾部追加文本；`status`/`tool_call` 显示进度行；`done` 时用 `result.content` 校准全文、用 `conversation_id` 校准会话、清加载态。
3. 取消：生成中显示「停止」按钮，点击 `abort()`；捕获 `AbortError` 后把助手消息标记已取消、恢复输入。
4. 错误：`error` 事件把 `error.message` 显示在消息区并保留已收到的部分文本；给不存在的 `conversation_id` 发消息，验证流前 404 走 HTTP 信封分支。
5. 验证：mock 模式发 `calc 12*8+5`，应依次看到状态、工具调用、工具结果、回答逐段出现、完成；发 `delete record-1`，应在 `done` 收到 `approval_required` 与 `approval_id`（先显示提示，05 节接确认）。

## 代码示例

节选自配套 `sse.ts`：缓冲区切帧是核心，其余是搬运。

```ts
export type AgentEvent =
  | { type: "status"; data: { stage: string; request_id: string } }
  | { type: "tool_call"; data: { step: number; tool_call_id: string; tool: string; arguments: Record<string, unknown> } }
  | { type: "tool_result"; data: { step: ToolStep } }
  | { type: "token"; data: { text: string } }
  | { type: "error"; data: { error: { code: string; message: string; request_id: string } } }
  | { type: "done"; data: DoneData };

export async function streamAgent(
  text: string,
  conversationId: string | undefined,
  opts: { signal?: AbortSignal; onEvent: (e: AgentEvent) => void },
): Promise<void> {
  const res = await fetch("/api/agent/stream", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, conversation_id: conversationId ?? null }),
    signal: opts.signal,
  });
  if (!res.ok || !res.body) {
    // 流开始前的失败：HTTP 错误信封（与 03 节同一形状）
    const body = await res.json().catch(() => null);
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
      const event = parseFrame(frame);
      if (event) opts.onEvent(event);
    }
  }
}

function parseFrame(frame: string): AgentEvent | null {
  let type = "message";
  const dataLines: string[] = [];
  for (const line of frame.split("\n")) {
    if (line.startsWith("event:")) type = line.slice(6).trim();
    else if (line.startsWith("data:")) dataLines.push(line.slice(5).trim());
  }
  if (!dataLines.length) return null;
  return { type, data: JSON.parse(dataLines.join("\n")) } as AgentEvent;
}
```

## 官方文档

- React 中文：[使用 ref 引用值](https://zh-hans.react.dev/learn/referencing-values-with-refs)、[useRef 参考](https://zh-hans.react.dev/reference/react/useRef)
- MDN：[Server-Sent Events](https://developer.mozilla.org/zh-CN/docs/Web/API/Server-sent_events)、[ReadableStream](https://developer.mozilla.org/zh-CN/docs/Web/API/ReadableStream)、[TextDecoder](https://developer.mozilla.org/zh-CN/docs/Web/API/TextDecoder)
- Vite：[server.proxy 配置](https://vite.dev/config/server-options)（代理默认透传流式响应）

## 验收标准

- [ ] 发送后回答逐段出现（不是等全部完成才一次性显示），工具轮次能看到进度事件；
- [ ] 帧解析扛得住半包/粘包：人为在解析函数上喂切碎的帧文本，结果与整帧一致；
- [ ] 点「停止」后界面恢复可输入、部分文本保留并标记取消，后端任务不报成功；
- [ ] 流前错误（坏会话 id）与流中错误（`error` 事件）都有明确提示，且 `done` 后加载态必清。

## 常见坑

- **拿 EventSource 硬套 POST 接口**：它发不了请求体；本项目必须 fetch 读流。
- **假设一次 read 一帧**：分块边界任意，必须缓冲区切帧；`TextDecoder` 忘 `{stream: true}` 会把切开的中文解成乱码。
- **只处理 token 不处理 done/error**：加载态永远不清、错误被吞；`done` 是唯一收口信号。
- **代理/网关缓冲**：经反向代理部署时响应被攒齐才下发就失去流式意义（06 节关缓冲）；本地 Vite 代理默认透传。
- **取消后当成功**：abort 后已收到的文本只是部分结果，必须标记取消，别写入「已完成」状态。
