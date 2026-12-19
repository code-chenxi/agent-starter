# Agent Runtime

## Multi-step loop

The agent loop calls the model, executes allowed tools, appends each tool
result as a tool message, and repeats until final content or max_steps. The
loop stops at the configured step limit when no final answer is produced.

## Call correlation

Every tool call receives a unique call ID. Each tool result preserves the
tool_call_id field so the model can correlate a tool response with its
original call.

## Persistence

Conversations, messages, agent tasks, token usage, and approval records are
persisted in SQLite. The repository commits task lifecycle changes so a
restart can recover completed history.

## Approval security

High-risk tools require human approval before execution. The model cannot
approve its own request, and repeating an approval decision does not execute
the side effect twice.
