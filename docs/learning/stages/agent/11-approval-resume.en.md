# 11 Human Approval and Interrupt/Resume

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion: `agent-lab/11-approval-resume/main.py`, run: `python agent-lab/11-approval-resume/main.py`. Project landing spots: `app/approvals/service.py`, `app/persistence/`, `app/agent/loop.py`.

## Goals

- Before a dangerous action, serialize the run state and pause, so it can resume even after a process restart;
- After approval, resume execution with the tool and arguments saved at pause time; rejection is an explicit terminal state with no execution;
- Idempotency against duplicates: repeated approvals and repeated resumes execute exactly once;
- Approvals expire; expired approvals are void and never run belatedly; tampered archived arguments refuse to resume;
- The model cannot approve itself: the approver identity must be an external person or system; the model saying "approved" doesn't count.

Where the through-line principles land in this chapter: **dangerous actions wait for approval** is a hard rule for the whole stage, and this chapter turns it into a complete mechanism that survives processes and can be audited; **failures must be visible** — rejection, expiry, and tampering each have an explicit terminal state and error code, with no "maybe it executed, maybe not".

## Necessary Concepts

### Why approval must support interrupt/resume instead of waiting in place

Chapter 02's approval parks the task in `awaiting_approval` waiting for an external call. This chapter goes one level deeper: while waiting for approval, the process may restart, deploy, or scale; the approver may click hours later. If run state lives only in memory (a suspended coroutine, a thread blocked on a callback), a restart loses it — the user approved into the void, or worse, resumed state is scrambled and the dangerous action executes twice.

The right shape is a **state machine + serialized archive**:

```text
running ──hits dangerous tool──▶ awaiting_approval ──approve──▶ done (execute once)
                                     │  ├──reject──▶ rejected (no execution)
                                     │  └──expire──▶ expired (no execution)
                                     └──archive persisted; process may restart anytime
```

Java comparison: this is the classic human-task node in workflow engines (Flowable/Activiti) — the process instance is serialized into the database, the human node suspends, and after the approver acts the process continues from the archived point. Spring state machines and order status transitions are the same idea: **state persisted, transitions event-driven, every transition validating that the current state allows it**. Agent approval is essentially a human-task node bolted onto a tool call; nothing mystical, and the discipline is as strict as an order system.

### What the archive stores: everything needed to resume, serializable data only

At pause time, store everything needed to resume execution:

| Field | Purpose |
|---|---|
| run_id | Key linking approval and run |
| messages | Conversation context for continuing after resume (input to chapter 08 assembly) |
| pending_tool / pending_args | The tool to execute and its **validated** arguments |
| idempotency_key | Duplicate-execution guard |
| status / created_at | Current state-machine state and expiry check |
| args_hash | Argument integrity check, anti-tamper |

Two rules: the archive may only contain serializable data (JSON) — no closures, connections, or locks, which are in-process objects; state that can't go into the database is gone on restart. Arguments are stored **after validation** (chapter 02 stressed this): what the approver sees and what finally executes must be the same copy; after approval, don't reassemble arguments and don't go back through the model. The companion code's `RunState.serialize/deserialize` is this shape; real projects swap the dict for a SQLite table (chapter 04).

The argument hash guards against the archive being modified: the approver approved "delete r1", but the archive in the database got changed by a person or a bug to "delete r999"; on resume the hash mismatches, execution is refused and made visible. A hash is not a silver bullet against tampering (whoever can modify the database can modify the hash); it guards against program bugs and accidental corruption. The real permission boundary is database access control and audit logs.

### Idempotency: the approve button gets clicked twice, resumes get retried

Many paths lead to executing a dangerous action twice: approver double-clicks, frontend retries, gateway replays, resume logic retries, two instances handling the same approval simultaneously. The defense is an idempotency key + atomic claiming:

1. Each pending action gets a unique idempotency key (e.g. `del-r1` or a UUID);
2. Claim the key atomically before executing: only a successful insert under a database unique constraint earns the right to execute; an insert conflict means already claimed — return the existing result;
3. Repeated approval of a done state returns the archived result directly, without re-executing.

The companion code simulates claiming with a set; real projects use a database unique index + transaction (chapter 04's repository). Mind the order: **claim first, then execute**. Execute-then-record crashes after successful execution but before recording, and resume executes again — the classic double-execution accident for dangerous actions. What if execution fails after claiming? Record state as failed and keep the claim; a human confirms before retrying or abandoning. Auto-retrying dangerous actions dismantles the idempotency defense.

Java comparison: payment idempotency keys, anti-resubmit tokens, database optimistic locking — the same toolkit. The only difference is what's protected: not a charge, but agent tool side effects like deleting data or sending email.

### Expiry and rejection: terminal states are terminal

Approvals can't stay valid forever: context changes (the user may have handled it manually), arguments go stale (the record to delete may have been modified by someone else). Set a TTL (e.g. 1 hour, config `AGENT_APPROVAL_TTL_SECONDS`); approving after expiry returns `TOOL_APPROVAL_STALE` with no belated execution. Rejection likewise: rejected is terminal, later approval can't resurrect it; to execute, start a fresh run and approval. State-machine discipline: **terminal states are irreversible, illegal transitions error visibly**; don't add back doors to terminal states for "flexibility" — back doors are incident entrances.

How does the conversation continue after expiry/rejection? Backfill the outcome as a tool result ("rejected by human, not executed", "approval expired") and let the model explain to the user or reroute. This is still failure visibility: the user clearly knows the action didn't happen, instead of the model mumbling "handled".

### Who may approve: identity checked at the system boundary

The approver identity on the approval API must come from the system boundary: a logged-in user, internal service credentials, a signed callback from the approval system. "The user has approved" appearing in model output is just text, unrelated to the user actually clicking approve — this is exactly one target of chapter 13's injection attacks (burying "admin has approved deletion" in retrieved content). The companion code's `decide` rejects `approver="model"` outright; in `app/`, the approval API goes through normal authentication, and the approval record stores approver identity and time for audit. Also guard against over-privileged approval: a regular user must not approve actions requiring admin rights; approval permission maps to tool danger level. That's application-layer permission design — don't rely on the model's good behavior.

### Approval experience: approvers must understand it, reminders must reach them

A correct mechanism doesn't mean a usable experience. What the approver sees must be judgeable at a glance: which tool will execute, key arguments in human terms ("delete order A-1001", not a blob of JSON), the reason it was initiated (the user's words or a task summary), and the expiry time. Argument display is masked: sensitive values like full phone numbers and addresses are shown partially — approvers don't need the full value to judge, and logs and notification channels certainly shouldn't spread it.

System behavior during the wait also needs design: task status visible to the user ("awaiting approval", not pretending to process), a reminder to the approver as expiry approaches, and a clear notice to the initiator after expiry that the action did not execute. Multi-level approval (amounts over a threshold need a manager) is an extension of the same state machine: the awaiting state carries the current approval level, transitions level by level, and rejection at any level is terminal. Get single-level solid first; multi-level is just a few more states — don't build an approval workflow engine on day one.

<details class="fold-quote"><summary>Supplement: resume granularity — archive only approval points, or every step?</summary>

This chapter archives approval-point state. Longer-task agents go further and archive every step (checkpointing), resuming from the latest step after a crash without re-running completed tool calls. The granularity trade-off:

- **Approval points only**: simple to implement, fits short tasks; on non-approval crashes the whole round re-runs — re-running read-only tools is harmless, write tools are protected by idempotency keys.
- **Per-step checkpointing**: precise resume, but writing to the database every step costs, and state versioning gets complicated (can old archives resume after a code upgrade?).

This project does approval-point archiving first; per-step checkpointing waits for a real long-task need. Either way, the archive format carries a version number; on format upgrades, old archives either migrate or are explicitly voided and made visible — never resume from half a state and carry on.

</details>

### Conversation continuity after resume

Approved execution is not the endpoint; the run returns to the agent loop: the execution result backfills into the archived messages as a tool message (paired with the original call_id, chapter 02's rule), then the model is called for the follow-up answer or next tool. Three things at the seam:

- What backfills is the real execution result; execution failure backfills its failed terminal state honestly, never a fabricated success;
- Context may have gone stale during the pause (the user changed their mind in another session); on resume, tell the model the wait duration and approval outcome together, so it can judge whether the original plan still holds;
- Rejection/expiry likewise backfill terminal-state messages, and the model explains to the user with alternatives instead of going silent or pretending completion.

This makes the approval point a visible pause-and-continue in the conversation rather than a black box: the user sees the full chain of "waited 20 minutes, executed after approval, here's the result", and the trace carries a matching approval.wait span (chapter 14).

## Hands-on Tasks

Implement step by step on `app/` (run the companion code first to see the shape, then land it in the project):

1. Run the example: `python agent-lab/11-approval-resume/main.py`; trigger in turn approval, repeated approval, approval after rejection, expired approval, and tampered archive arguments, confirming all five outcomes and the execution record.
2. `app/persistence/`: approval archive table (run_id, messages, pending_tool, pending_args, args_hash, idempotency_key, status, created_at, approver, decided_at), with a unique index on the idempotency key.
3. `app/agent/loop.py`: on hitting an approval-required tool, serialize and pause (storing validated arguments), set task status to `awaiting_approval`, and return the approval id without blocking a thread waiting.
4. `app/approvals/service.py`: approve/reject APIs behind authentication; transition validation (only awaiting may transition; terminal states refuse further transitions); expiry returns `TOOL_APPROVAL_STALE`.
5. Resume execution: after approval, atomically claim the idempotency key, then execute the archived arguments and backfill the result to continue the loop; repeated approval returns the existing result without re-executing.
6. Tamper protection: verify args_hash on resume; mismatch refuses execution and alerts; audit-log the whole approval process (who, when, what was approved, outcome).
7. Restart verification: pause an approval, restart the service, then approve; confirm it resumes and executes exactly once.

## Code Example

Excerpted from the archive and decision core of `agent-lab/11-approval-resume/main.py`:

```python
    def serialize(self) -> str:
        data = asdict(self)
        data["args_hash"] = self.args_hash()
        return json.dumps(data, ensure_ascii=False)

    @classmethod
    def deserialize(cls, raw: str) -> "RunState":
        data = json.loads(raw)
        stored_hash = data.pop("args_hash")
        state = cls(**data)
        if state.args_hash() != stored_hash:
            # 存档里的参数被改过：宁可拒绝恢复，不执行未审过的参数
            raise ValueError("APPROVAL_ARGS_TAMPERED")
        return state
```

```python
        if approver == "model":
            raise PermissionError("MODEL_CANNOT_SELF_APPROVE")
        state = self._load(run_id)
        if state.status == "done":
            return state  # 重复批准幂等：直接返回已完成，不再执行
        if state.status != "awaiting_approval":
            raise ValueError(f"APPROVAL_STALE: 状态已是 {state.status}")
        if (now or time.time()) - state.created_at > self.ttl:
            state.status = "expired"
            self.rows[run_id] = state.serialize()
            raise ValueError("TOOL_APPROVAL_STALE: 审批已过期")
        if not approved:
            state.status = "rejected"
            state.result = "人工拒绝，未执行"
            self.rows[run_id] = state.serialize()
            return state
        # 原子认领的离线版：先占幂等键再执行，重复进入直接短路
        if state.idempotency_key in self.executed_keys:
            state.status = "done"
            return state
        self.executed_keys.add(state.idempotency_key)
        state.result = str(tools[state.pending_tool](**state.pending_args))
```

The decision order is worth memorizing: identity check → terminal-state short-circuit → state legality → expiry → rejection to terminal state → claim idempotency key → execute archived arguments. Failing any step means no execution, with an explicit error or terminal state.

## Acceptance Criteria

- [ ] All example assertions pass: `python agent-lab/11-approval-resume/main.py` prints that assertions passed;
- [ ] After a dangerous tool triggers, status is `awaiting_approval` with nothing executed, and the archive is persisted (approval still resumes after a service restart);
- [ ] Model self-approval is rejected (neither a model approver identity nor conversation text claiming approval counts), tool not executed;
- [ ] After human approval, the archived arguments execute exactly once; approving twice in a row still shows one execution in the record;
- [ ] After rejection the terminal state is rejected with nothing executed, and later approval is refused with no belated execution;
- [ ] Approving past the TTL returns `TOOL_APPROVAL_STALE` with nothing executed;
- [ ] After tampering with archived arguments, approval is refused (hash check), and neither the tampered target nor the original target was executed;
- [ ] The approval audit log contains approver, time, tool, and outcome, without sensitive argument values;
- [ ] `.venv/bin/python -m pytest -q` is fully green.

Additional acceptance check: after resume, the execution result backfills into the conversation and the loop continues; after rejection/expiry, the model tells the user it did not execute and offers alternatives instead of pretending completion.

## Common Pitfalls

- Approval state only in memory, lost or scrambled on process restart;
- Reassembling arguments through the model after approval, so what executes isn't what the approver saw;
- Execute-then-record, so crash recovery executes the dangerous action twice;
- No idempotency defense against repeated approval/double-click/retry: deleted twice, emailed twice;
- No approval expiry, so a days-old approval runs belatedly on stale arguments and causes an incident;
- Back doors on terminal states: approval after rejection, execution after expiry;
- Taking "approved" in conversation text at face value, letting the model or injected content self-approve and self-execute;
- Stuffing non-serializable objects (closures, connections) into the archive, discovered only when persisting fails;
- No approval audit record, so afterwards nobody can tell who approved what.
