# 05 工具调用展示

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套：`react-lab/05-tool-call-ui/`。项目落点：`app/agent/loop.py` 的 `tool_call`/`tool_result` 事件、`app/tools/registry.py` 的工具注册（`delete_record` 需审批）、`app/main.py` 的审批端点。

## 目标

- 把工具调用渲染成可读卡片：工具名、参数、状态、结果/错误、耗时；
- 需审批的工具停在确认卡上，用户批准/拒绝后调审批端点并回显结果；
- 历史会话里也能回看每轮的工具步（来自任务记录），不只在流式当下可见。

## 必要概念

### 一张卡的生命周期

流式事件天然给出卡片状态机：`tool_call`（`{step, tool_call_id, tool, arguments}`）建卡、状态「调用中」；`tool_result`（`{step: ToolExecutionStep}`）按 `step.tool_call_id` 找到同一张卡，用步记录收口。步 `status` 共五种（`app/agent/models.py` 的 `StepStatus`）：`completed`（有 `result`）、`failed` / `rejected` / `cancelled`（有 `error_code`、`error_message`）、`pending_approval`（等人工确认）。`arguments` 是后端已做过大小摘要的对象（超大参数会被截断标记），界面直接 `JSON.stringify` 展示即可，不要假设它就是模型原始参数全文。

本地卡片模型把两种事件合并成一份状态，按 `tool_call_id` 索引：

```ts
interface ToolCard {
  toolCallId: string;
  step: number;
  tool: string;
  arguments: Record<string, unknown>;
  status: "running" | "completed" | "failed" | "rejected" | "pending_approval" | "cancelled";
  result?: string | null;
  errorCode?: string | null;
  errorMessage?: string | null;
  durationMs?: number;
}
```

### 审批：流停住，人来决定

注册表里 `delete_record` 标了 `requires_approval=True`、`side_effect=True`（`app/tools/registry.py`）；其余工具（`calculator`、`make_todo`、`word_count`、`convert_units`）直接执行。模型调到需审批工具时，本轮不会执行它：步状态 `pending_approval`，`done` 带 `status: "approval_required"` 与 `approval_id`，会话进入占用态——此时再发消息会收到 `CONVERSATION_BUSY`（409），必须先处理审批。

确认卡的数据来源：流式 `done` 不带 `pending_action`，用 `approval_id` 调 `GET /approvals/{approval_id}` 拿 `{tool_name, arguments, status, expires_at, ...}` 再渲染「将要执行 delete_record，参数 …，批准/拒绝」。决定走 `POST /approvals/{id}/approve` 或 `/reject`（无请求体），返回 `{approval, task}`：批准后工具才真正执行，结果在 `approval.result` 与 `task.steps` 里；拒绝则 `approval.status` 为 `rejected`。重复决定同一审批会返回已决定的结果，不会重复执行——界面仍应防连点，决定后禁用按钮。

### 历史回看

打开历史会话时 `GET /conversations/{id}` 的 `tasks` 数组每项含 `steps`（步记录数组）、`status`（`pending`/`running`/`awaiting_approval`/`completed`/`failed`）、`input_text`、`output_text`。把 `steps` 映射成同样的卡片组件即可复用渲染；`awaiting_approval` 的任务说明还有审批未决，可用 `GET /approvals?status=pending` 找回并继续处理。工具清单 `GET /tools` 返回每项的 `requires_approval`/`side_effect`，适合在界面角落做「可用工具」说明，提前告诉用户哪些动作会停下来确认。

### 展示的安全边界

工具参数与结果都是不可信文本：只当纯文本渲染（React 默认转义），绝不用 `dangerouslySetInnerHTML` 拼。长结果默认折叠/截断显示、点开看全文，避免一张卡撑爆消息区。错误卡显示 `error_code` + `error_message`，方便对照后端日志的 `request_id` 排查。

## 动手任务

在 04 节流式界面上加工具卡与审批确认：

1. 卡片组件 `ToolCallCard`：按上表状态渲染图标文案（调用中/已完成/失败/待审批/已拒绝/已取消）、工具名、参数 JSON、结果或错误、耗时（`duration_ms` 取整显示 ms）。
2. 事件接线：`tool_call` 建卡追加到当前轮次，`tool_result` 按 `tool_call_id` 更新；多步工具（如 `multi 23*4 -> review plan` 先算后建待办）应出现两张卡、顺序与 `step` 一致。
3. 审批流：`done` 收到 `approval_required` 时调 `GET /approvals/{approval_id}` 渲染确认卡；批准/拒绝后调对应 POST，用返回的 `approval`/`task` 更新卡片与消息区，并恢复输入。
4. 占用提示：审批未决时禁用发送并说明原因；若仍收到 409 `CONVERSATION_BUSY`，把后端 `message` 显示出来而不是静默失败。
5. 历史回看：刷新页面重开会话，历史轮次的工具卡仍在；留一个未决审批刷新后，能通过待审批列表找回并继续决定。

## 代码示例

节选自配套 `App.tsx`：事件归并成卡片状态，审批决定走真实端点。

```tsx
function applyEvent(cards: ToolCard[], e: AgentEvent): ToolCard[] {
  if (e.type === "tool_call") {
    return [...cards, {
      toolCallId: e.data.tool_call_id,
      step: e.data.step,
      tool: e.data.tool,
      arguments: e.data.arguments,
      status: "running",
    }];
  }
  if (e.type === "tool_result") {
    const s = e.data.step;
    return cards.map((c) =>
      c.toolCallId === s.tool_call_id
        ? { ...c, status: s.status, result: s.result,
            errorCode: s.error_code, errorMessage: s.error_message,
            durationMs: s.duration_ms }
        : c,
    );
  }
  return cards;
}

async function decideApproval(id: string, action: "approve" | "reject") {
  const res = await fetch(`/api/approvals/${id}/${action}`, { method: "POST" });
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    throw new Error(body?.error?.message ?? `审批请求失败（HTTP ${res.status}）`);
  }
  return (await res.json()) as { approval: Approval; task: AgentTask | null };
}
```

## 官方文档

- React 中文：[条件渲染](https://zh-hans.react.dev/learn/conditional-rendering)、[状态结构选择](https://zh-hans.react.dev/learn/choosing-the-state-structure)
- MDN：[JSON.stringify](https://developer.mozilla.org/zh-CN/docs/Web/JavaScript/Reference/Global_Objects/JSON/stringify)
- TypeScript：[联合类型与字面量类型](https://www.typescriptlang.org/docs/handbook/2/everyday-types.html#union-types)

## 验收标准

- [ ] `calc 12*8+5` 显示一张 `calculator` 卡：参数、结果、耗时齐全，状态从调用中变已完成；
- [ ] `delete record-1` 停在确认卡，批准前工具未执行（卡片为待审批），批准后显示执行结果，拒绝后显示已拒绝；
- [ ] 审批未决时不能继续发消息，原因有明确提示；决定按钮防连点；
- [ ] 刷新重开会话，历史工具卡与未决审批都能找回；
- [ ] 工具参数/结果按纯文本渲染，构造含 `<script>` 的输入不执行、不破版。

## 常见坑

- **按数组下标更新卡片**：多步/并行时顺序会错；一律用 `tool_call_id` 对齐 `tool_call` 与 `tool_result`。
- **等流式 done 里的 pending_action**：流式版没有这个字段，要查 `GET /approvals/{id}`；同步版 `POST /agent` 才带。
- **批准后以为本轮自动续跑**：批准只执行被停住的那次工具调用并更新任务，不会让模型接着生成新回答；结果从审批响应与任务记录回显。且批准后 `task.steps` 里同一 `tool_call_id` 有两条（`pending_approval` + `completed`），映射成卡片时按 id 去重保留最后一条，否则重复 key、双卡。
- **审批未决还放行发送**：后端会 409 `CONVERSATION_BUSY`，界面应先禁用并说明。
- **把工具结果当 HTML 渲染**：不可信文本进 `dangerouslySetInnerHTML` 等于给模型输出开 XSS 口子。
