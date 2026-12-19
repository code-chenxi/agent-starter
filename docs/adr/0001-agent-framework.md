# ADR 0001: Use LangGraph for the optional orchestrated Agent path

- Status: Accepted
- Date: 2026-12-19

## Context

Week 9 asks the project to learn one Agent framework after implementing the
framework-free loop. The existing loop already owns contracts, persistence,
approval, retries, and public errors. The framework integration must therefore
prove a bounded use case without replacing stable components or adding a hosted
service to the offline test path.

The 12-week roadmap narrows the choice to OpenAI Agents SDK or LangGraph.

## Decision

Use **LangGraph `>=0.2.74,<0.3`** as the optional orchestrated Agent path. Keep
the framework-free loop as the default and as the parity oracle.

Only the graph primitives from the core `langgraph` package are integrated.
Checkpoint databases, LangGraph Server, external tracers, and LangSmith are not
used by the application or its tests.

## Options

| Criterion | LangGraph | OpenAI Agents SDK |
| --- | --- | --- |
| Workflow model | Explicit state, nodes, and conditional edges | Agent loop with handoffs and guardrails |
| Fit for this project | Maps directly to model → tools → model | Faster for assistant/agent handoffs |
| Provider neutrality | Graph nodes can call the existing `ModelClient` | SDK is centered on OpenAI model/client abstractions |
| Tests | Compile and run with fake async nodes and clients | Requires adapting SDK model/tool objects to the existing fakes |
| State inspection | Typed graph state can be asserted per transition | Higher-level run items are convenient but less explicit |
| Integration footprint | One adapter around the core `StateGraph` | Would add an OpenAI SDK dependency for a provider-neutral project |

LangGraph is the better fit for this milestone because the interesting
engineering problem is explicit control flow over the project's own
`ModelClient` and `ToolRegistry`. It also avoids adding an OpenAI client
dependency or contacting OpenAI in a project whose default path is offline and
whose real provider is already encapsulated behind an OpenAI-compatible HTTP
contract.

## Consequences

- The application gains graph state and conditional routing while retaining its
  existing message, step, usage, approval, and error models.
- The manual loop remains available for teaching, rollback, and parity tests.
- Application code still owns tool authorization, argument validation,
  persistence, idempotency, and API errors. LangGraph does not replace those
  boundaries.
- The dependency is constrained to the 0.2 series and confined to
  `app/frameworks/`; tests use a deterministic fake model and never start a
  LangGraph service or contact a model provider.

## Revisit triggers

Reconsider the framework or pin when an upgrade is needed for security or Python
support, when streamed graph events become a product requirement that the
adapter cannot meet, or when persisted human-in-the-loop workflows require an
approved checkpointer design.
