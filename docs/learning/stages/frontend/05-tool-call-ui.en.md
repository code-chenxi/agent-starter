# 05 Tool-Call Display

Index: [Learning index](../../README.en.md) (check items off in the workbench / mind map). Companion: `react-lab/05-tool-call-ui/`. Project anchors: the `tool_call`/`tool_result` events in `app/agent/loop.py`, the tool registry in `app/tools/registry.py` (`delete_record` requires approval), and the approval endpoints in `app/main.py`.

## Goals

- Render tool calls as readable cards: tool name, arguments, status, result/error, and duration;
- Stop approval-requiring tools on a confirmation card, call the approval endpoint after the user approves/rejects, and echo the outcome;
- Let past conversations show each turn's tool steps too (from the task records), not only during streaming.

## Essential concepts

### The life cycle of a card

Streaming events naturally define the card state machine: `tool_call` (`{step, tool_call_id, tool, arguments}`) creates the card with status "running"; `tool_result` (`{step: ToolExecutionStep}`) finds the same card by `step.tool_call_id` and closes it out with the step record. A step `status` has five values (`StepStatus` in `app/agent/models.py`): `completed` (has `result`), `failed` / `rejected` / `cancelled` (have `error_code` and `error_message`), and `pending_approval` (waiting for human confirmation). `arguments` is an object the backend has already size-summarized (oversized arguments are truncated and marked); the UI can display it directly with `JSON.stringify` and must not assume it is the model's full raw arguments.

The local card model merges the two event kinds into one state, indexed by `tool_call_id`:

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

### Approval: the stream stops, a human decides

In the registry, `delete_record` is marked `requires_approval=True` and `side_effect=True` (`app/tools/registry.py`); the other tools (`calculator`, `make_todo`, `word_count`, `convert_units`) execute directly. When the model calls an approval-requiring tool, that turn does not execute it: the step status is `pending_approval`, `done` carries `status: "approval_required"` and `approval_id`, and the conversation enters an occupied state — sending another message now returns `CONVERSATION_BUSY` (409), so the approval must be dealt with first.

Where the confirmation card gets its data: the streaming `done` carries no `pending_action`, so use `approval_id` to call `GET /approvals/{approval_id}` for `{tool_name, arguments, status, expires_at, ...}`, then render "About to run delete_record with arguments …, Approve / Reject". The decision goes through `POST /approvals/{id}/approve` or `/reject` (no request body), returning `{approval, task}`: only after approval does the tool actually run, with the result in `approval.result` and `task.steps`; on rejection, `approval.status` is `rejected`. Deciding the same approval twice returns the already-decided result without re-executing — the UI should still guard against double-clicks and disable the buttons after a decision.

### Looking back at history

When opening a past conversation, each item in the `tasks` array of `GET /conversations/{id}` contains `steps` (the array of step records), `status` (`pending`/`running`/`awaiting_approval`/`completed`/`failed`), `input_text`, and `output_text`. Mapping `steps` into the same card component reuses the rendering; an `awaiting_approval` task means an approval is still undecided, which can be found again via `GET /approvals?status=pending` and handled from there. The tool list `GET /tools` returns each tool's `requires_approval`/`side_effect`, well suited to an "available tools" note in a corner of the UI, telling users in advance which actions will pause for confirmation.

### Safety boundaries for display

Tool arguments and results are untrusted text: render them as plain text only (React escapes by default) and never splice them in with `dangerouslySetInnerHTML`. Long results are collapsed/truncated by default and expandable on click, so one card cannot blow up the message area. Error cards show `error_code` + `error_message`, making it easy to cross-check the `request_id` in the backend logs.

## Hands-on task

Add tool cards and approval confirmation on top of lesson 04's streaming UI:

1. Card component `ToolCallCard`: render icon text per the statuses above (running/completed/failed/pending approval/rejected/cancelled), the tool name, argument JSON, result or error, and duration (`duration_ms` rounded, shown in ms).
2. Event wiring: `tool_call` creates a card appended to the current turn, `tool_result` updates by `tool_call_id`; a multi-step tool turn (e.g. `multi 23*4 -> review plan`, calculating first then creating a todo) should show two cards in `step` order.
3. Approval flow: when `done` carries `approval_required`, call `GET /approvals/{approval_id}` and render the confirmation card; after approve/reject, call the corresponding POST, update the card and message area from the returned `approval`/`task`, and restore input.
4. Occupied hint: while an approval is undecided, disable sending and explain why; if a 409 `CONVERSATION_BUSY` still comes back, show the backend `message` instead of failing silently.
5. History review: refresh the page and reopen the conversation — past turns' tool cards are still there; leave an approval undecided, refresh, and recover it via the pending-approvals list to finish deciding.

## Code examples

Excerpted from the companion `App.tsx`: events fold into card state, and approval decisions go through the real endpoints.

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
    throw new Error(body?.error?.message ?? `Approval request failed (HTTP ${res.status})`);
  }
  return (await res.json()) as { approval: Approval; task: AgentTask | null };
}
```

## Official docs

- React (Chinese): [Conditional Rendering](https://zh-hans.react.dev/learn/conditional-rendering), [Choosing the State Structure](https://zh-hans.react.dev/learn/choosing-the-state-structure)
- MDN: [JSON.stringify](https://developer.mozilla.org/zh-CN/docs/Web/JavaScript/Reference/Global_Objects/JSON/stringify)
- TypeScript: [Union types and literal types](https://www.typescriptlang.org/docs/handbook/2/everyday-types.html#union-types)

## Acceptance criteria

- [ ] `calc 12*8+5` shows one `calculator` card with arguments, result, and duration complete, its status moving from running to completed;
- [ ] `delete record-1` stops on the confirmation card; before approval the tool has not run (card shows pending approval), after approval the execution result shows, after rejection it shows rejected;
- [ ] While an approval is undecided, messages cannot be sent and the reason is clearly explained; decision buttons guard against double-clicks;
- [ ] After refreshing and reopening the conversation, historical tool cards and undecided approvals can both be recovered;
- [ ] Tool arguments/results render as plain text; crafted input containing `<script>` neither executes nor breaks the layout.

## Common pitfalls

- **Updating cards by array index**: order goes wrong with multi-step/parallel calls; always align `tool_call` with `tool_result` by `tool_call_id`.
- **Waiting for `pending_action` in the streaming `done`**: the streaming version has no such field; query `GET /approvals/{id}` instead. Only the synchronous `POST /agent` carries it.
- **Assuming the turn auto-resumes after approval**: approval only executes the paused tool call and updates the task; it does not make the model generate a new answer. Echo the result from the approval response and the task record. Also, after approval `task.steps` holds two entries with the same `tool_call_id` (`pending_approval` + `completed`); when mapping to cards, dedupe by id keeping the last, or you get duplicate keys and double cards.
- **Letting sends through while an approval is undecided**: the backend returns 409 `CONVERSATION_BUSY`; the UI should disable sending first and explain.
- **Rendering tool results as HTML**: untrusted text in `dangerouslySetInnerHTML` opens an XSS hole for model output.
