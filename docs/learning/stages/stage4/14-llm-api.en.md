# LLM APIs (Checklist: Companion Knowledge 14-llm-api)

> Note: this lesson covers API shape and programming method; all examples are mocks and never really connect to any model service. Specific providers' model names, prices, and quotas follow their official documentation — do not fabricate from memory.

## 1. The basic Chat Completions shape

Mainstream LLM APIs (OpenAI and its compatible services) all use the Chat Completions shape: POST a JSON containing the model name and a message array, and receive the message the model generates.

```python
payload = {
    "model": "<model name>",
    "messages": [
        {"role": "system", "content": "你是一个简洁的助手"},
        {"role": "user", "content": "用一句话解释什么是向量数据库"},
    ],
}
# Core response fields:
# choices[0].message.content  the model's reply text
# usage.prompt_tokens / completion_tokens  consumption this time
```

Key insight: **the model is stateless**. So-called "multi-turn conversation" is the client resending the full history every time. Context management, memory, and trimming are all application-layer concerns.

## 2. The three roles

- `system`: the system prompt, setting role, rules, and output format; highest priority, invisible to the user;
- `user`: user input;
- `assistant`: the model's previous replies, backfilled into the array to form history;
- `tool`: tool execution results (appearing in the Tool Calling flow, below).

How well the system prompt is written directly determines Agent behavior stability: responsibility boundaries, output format, and prohibitions must all be spelled out.

## 3. The full Tool Calling flow

```text
1. Declare the tool list in the request (name, description, parameter JSON Schema)
2. The model decides it needs a tool → returns tool_calls (tool name + argument JSON), not a direct answer
3. Your code validates the arguments and executes the tool function
4. Feed the result back as a role=tool message and request the model again
5. The model generates the final answer from the tool result (or keeps calling tools)
```

Tool declaration example:

```python
tools = [{
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": "查询指定城市的当前天气",
        "parameters": {
            "type": "object",
            "properties": {"city": {"type": "string", "description": "城市名"}},
            "required": ["city"],
        },
    },
}]
```

Key points: **descriptions are written for the model** — state the purpose and parameter meanings clearly, since the model's tool-selection accuracy depends on them; arguments must be validated again on the code side (the model may supply wrong types or out-of-range values), and dangerous operations (deleting data, controlling a vehicle) need confirmation or an allowlist.

## 4. Structured output

When a program must process model results, do not parse free text; require structured JSON:

- Approach one: agree on a JSON format in the prompt + parse and validate on the code side; best compatibility;
- Approach two: the provider's structured-output parameters (response_format + JSON Schema); stronger constraints.

Either way, **validate with a Pydantic model after receiving it**, and route validation failures to retry/degradation. Treat model output as untrusted input, to the same standard as user input.

## 5. Tokens and context management

- Tokens are the unit of billing and length limits; Chinese is roughly 1–2 characters per token (tokenizers differ per model; the usage returned is authoritative);
- The context window is the total input+output cap; exceeding it errors;
- Cost grows linearly with input length: the system prompt, tool declarations, and history messages are re-billed every turn;
- Long-conversation strategies: keep system + the most recent N turns, summarize and compress old conversation, extract important facts to external storage (a memory system).

Log usage on every call (04-logging), so cost and context occupancy optimization have data behind them.

## 6. Streaming output

Add `"stream": true` to the request and the response becomes SSE pushing incremental text chunks; the client assembles them into the typewriter effect. Note: under streaming, Tool Calling arguments also arrive in fragments and must be assembled completely before parsing; a mid-stream disconnect must handle a half-finished reply. On the FastAPI side, forward streams with StreamingResponse/SSE (tutorial-user guide 43/44).

## 7. Sampling parameters

- `temperature`: randomness; 0 is most deterministic, higher is more divergent. Use low values for tool calling/structured output, high values for creative writing;
- `max_tokens`: caps output length, preventing runaway long replies and cost explosions;
- Parameters are trade-offs, not mysticism: fix parameters for the same task so evaluation is comparable (08-evaluation).

## 8. Errors and retries

Common failures: timeouts, rate limiting (429), provider 5xx, content-moderation blocks. Strategy: timeouts/5xx/429 can retry with backoff (capped attempts), parameter errors do not retry, and moderation blocks need a clear message to the user. Keys live only in environment variables and request logs are redacted (the 02-httpx discipline applies equally).

## 9. Relation to this project

In week 2 the starter connects a model: first get plain conversation working, then add Tool Calling to the project tools, finally structured output for information extraction. Wrap your own LLM client module: unified timeouts and retries, usage recording, and a mock injection point — both testing and evaluation depend on this abstraction layer.

## Common pitfalls

- **Piling history into the context without limit**: cost and latency grow linearly until the window is exceeded and it errors.
- **Executing tool arguments without validation**: hallucinated model arguments cause mistaken deletions/operations.
- **Parsing free text as structured data**: one format change collapses everything; use structured output + Pydantic.
- **Not recording usage**: costs run out of control and you do not even know where the money went.
- **Setting temperature carelessly**: high randomness in tool-calling scenarios makes arguments drift wildly.
- **Keys in code/logs**: a leak means stolen usage; environment variables + redaction are the iron rule.

## Chapter self-check

- [ ] Can explain the relationship between the message array and model statelessness;
- [ ] Can recite the five-step Tool Calling flow and each side's responsibilities;
- [ ] Knows the two structured-output approaches and why Pydantic validation is necessary;
- [ ] Can explain token billing and context management strategies;
- [ ] Knows the use cases for streaming and sampling parameters.
