# 01 Calling Large Model APIs and Structured Output

Index: [Learning Index](../../README.en.md) (tick off in the workbench / mind map). Companion: `agent-lab/01-model-api/main.py`. Project landing spot: `app/models/`.

## Goals

- The mock and the real model are switchable, with no changes to the API layer code;
- Model returns are validated before use, and bad data is clearly rejected;
- The key lives only in environment variables, never entering responses, logs, or Git;
- Timeouts / transient failures / rejections / bad data each have stable error codes, and tests run offline.

## Necessary Concepts

### Separation of Contract and Implementation

The upper layer depends only on `ModelClient.generate(messages, tools) -> ModelResponse`; `MockModelClient` (deterministic, offline) and `OpenAICompatibleClient` (httpx calling `/chat/completions`) are two implementations, and `factory.build_model_client(settings)` selects based on configuration. Only if the mock gives the same output for the same input can it enter automated tests; the real model is only manually verified for connectivity.

```python
class ModelClient(ABC):
    mode: str

    @abstractmethod
    async def generate(
        self,
        messages: list[Message],
        tools: list[ToolSchema] | None = None,
    ) -> ModelResponse:
        """Generate one model response from the supplied conversation."""
```

### Configuration Decides the Mode

`AGENT_MODEL_MODE` (auto/mock/real) + whether `AGENT_MODEL_API_KEY` is present → `Settings.effective_model_mode`: mock is always mock; auto/real are real only with a key, and fall back to mock without one (the service can start even without a key). Before verifying a real call, first check the mode in `/health`, to avoid mistakenly thinking you're calling the real model. `base_url` has `/chat/completions` appended after it; whether it ends with `/v1` follows the provider's documentation.

### Structured Output: Validate First, Then Use

Model output is untrusted input. Validation points: `choices[0].message` exists; `finish_reason=length/content_filter` means truncation/filtering and cannot be treated as a complete response; a tool's `function.arguments` is a JSON string on the wire, so parse it first and then validate; tool call ids are unique, names are non-empty, and arguments are an object; content and tool calls cannot both be empty; missing usage counts as 0, and a wrong shape errors out. The tool schema shown to the model is only an instruction manual; at execution time it must be re-validated in the registry (Section 02).

```python
def parse_response(body: dict) -> ModelResponse:
    """把服务商 JSON 校验成内部契约；形状不对明确报错，不猜。"""
    try:
        choice = body["choices"][0]
        message = choice["message"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ModelError("MODEL_RESPONSE_INVALID", retryable=False) from exc
    if choice.get("finish_reason") == "length":
        raise ModelError("MODEL_OUTPUT_TRUNCATED", retryable=False)
    calls = []
    seen_ids = set()
    for raw in message.get("tool_calls") or []:
        function = raw.get("function") or {}
        # 线缆上 arguments 是 JSON 字符串，必须先解析再校验
        try:
            arguments = json.loads(function.get("arguments") or "")
        except json.JSONDecodeError as exc:
            raise ModelError("MODEL_RESPONSE_INVALID",
                             retryable=False) from exc
        call_id, name = raw.get("id"), function.get("name")
        if not call_id or not name or not isinstance(arguments, dict):
            raise ModelError("MODEL_RESPONSE_INVALID", retryable=False)
        if call_id in seen_ids:  # 重复 id 会让结果对不上号
            raise ModelError("MODEL_RESPONSE_INVALID", retryable=False)
        seen_ids.add(call_id)
        calls.append(ToolCall(call_id, name, arguments))
    content = message.get("content")
    if not content and not calls:  # 没内容又没工具调用 = 空响应
        raise ModelError("MODEL_RESPONSE_INVALID", retryable=False)
    usage = body.get("usage") or {}  # usage 缺失按 0，不崩
    return ModelResponse(content, calls, {
        "prompt_tokens": usage.get("prompt_tokens", 0),
        "completion_tokens": usage.get("completion_tokens", 0),
    })
```

### Error Classification

First distinguish "retrying helps" from "only changing the request helps": timeouts, 429, and 5xx are transient failures (`retryable=True`); authentication failures, rejected requests, and bad data are useless to retry. In the project these correspond to `ModelTimeoutError` / `ModelTransientError` / `ModelProviderError` / `ModelResponseError` / `ModelConfigurationError`, mapped via `model_error_spec()` in `app/core/errors.py` to HTTP status codes + stable error codes; upstream error bodies are not passed through verbatim (they may contain credentials). The retry policy is in Section 07.

```python
def classify_http_error(status: int) -> ModelError:
    """先分清「重试有用」还是「改请求才有用」。"""
    if status in (408, 429) or status >= 500:
        return ModelError("MODEL_TRANSIENT", retryable=True)
    return ModelError("MODEL_PROVIDER_REJECTED", retryable=False)
```

## Hands-on Tasks

Implement on `app/` (when a reference implementation already exists, write it yourself first, then compare):

1. Run the companion example and see why the four kinds of bad responses are rejected: `python agent-lab/01-model-api/main.py`.
2. `app/models/base.py`: define `Message`, `ToolCall`, `ToolSchema`, `ModelUsage`, `ModelResponse` (Pydantic, including the validations "content and tool calls cannot both be empty", "tool_call ids are unique", and "finish_reason must be complete") and the abstract `ModelClient`.
3. `app/models/mock.py`: implement a deterministic `MockModelClient` supporting at least the tool calls and final answers for three kinds of input: `calc 12*8+5`, `todo …`, and `multi 23*4 -> …`.
4. `app/models/openai_compat.py`: implement `OpenAICompatibleClient` — assemble messages+tools, POST to `/chat/completions` with a timeout, validate layer by layer in `_parse_response()`, classify errors according to the table above, and bound the response body size.
5. `app/core/config.py` + `app/models/factory.py`: `Settings.effective_model_mode` and `build_model_client()`; the key is read only from environment variables, and `/health` exposes only the mode.
6. Wire into `POST /agent` and `/health` (`app/main.py`); tests inject a fake client / `httpx.MockTransport` and do not connect to real services.
7. Add two bad-response assertions to the example or tests: duplicate tool_call id, and wrong usage shape.

## Acceptance Criteria

- [ ] All assertions in `python agent-lab/01-model-api/main.py` pass;
- [ ] Starting without a key, `curl -s http://127.0.0.1:8000/health` shows mock; after setting `AGENT_MODEL_MODE=real` + a key it shows real, with no changes to the API code;
- [ ] `curl -s -X POST http://127.0.0.1:8000/agent -H "content-type: application/json" -d '{"text":"calc 12*8+5"}'` returns a response containing the result 101;
- [ ] Construct four kinds of responses — truncated, empty response, duplicate id, arguments not JSON — all are rejected with stable error codes (not a 500 stack trace);
- [ ] 429 and 401 map to retryable / non-retryable respectively; the key cannot be found in code, responses, or logs;
- [ ] With the network disconnected or no key, `.venv/bin/python -m pytest -q` is fully green.

## Advanced Tasks

- Cost statistics: record token usage and estimated cost for each call, aggregate by day, and alert or reject when over budget.
- Multi-model switching: the same API can switch between two models by changing configuration, not code.
- Structured output fallback: when the model's return doesn't conform to the schema, automatically retry once; if it still fails, return a clear error.

Acceptance: you can look up how many tokens each call cost; switching models only changes configuration; constructed bad output is caught by the fallback logic.

## Common Pitfalls

- The key entering Git, logs, or `/health`; assuming that setting real means you're calling the real model (without a key it falls back to mock).
- Trusting model JSON and taking fields directly; ignoring `finish_reason`; using `arguments` directly as an object.
- Only providing a schema without re-validating at execution; passing upstream error bodies through verbatim.
- `base_url` having an extra or missing `/v1`; crashing when usage is missing.
- Sending model HTTP requests directly in routes, with configuration/timeouts/error classification scattered everywhere.
- Tests depending on a real provider: nondeterministic and burns quota.

## Deepening: Structured Output and Validation Retry

Asking the model to "return JSON" is a wish; making the result **trustworthy to code** takes three layers: schema-constrained generation, programmatic validation, and retry with the validation error fed back. Model output is untrusted input; this section makes that concrete.

| Layer | Mechanism | Stops |
|---|---|---|
| Generation constraint | Tool-parameter schema / JSON mode / response format | Most format errors |
| Program validation | Pydantic: types, required fields, enums, ranges, cross-field rules | Missing fields, wrong types, out-of-range values |
| Validation retry | Feed the exact error back, ask for a corrected resend, capped | Occasional non-compliance, auto-repaired |

Spring parallel: schema ≈ API contract (OpenAPI); Pydantic ≈ `@Valid` + Bean Validation; retry feedback ≈ returning `BindingResult` errors to the caller — except the caller is a model, so retries must be capped and costed.

### Tasks

1. Define a Pydantic model for one structured scenario (intent + parameters): enums, ranges, lengths all pinned, no `Any`.
2. Implement the retry loop: parse failure → correction prompt with error path and reason → resend, max 2 retries, then a typed error with the raw output recorded.
3. Separate retryable (format/field errors) from non-retryable (policy, budget, auth).
4. Fake-model tests: bad JSON then fixed; three failures exceed the cap; valid JSON with out-of-enum value rejected.

### Acceptance

- [ ] Structured results are Pydantic-validated before business use; no bare `json.loads`;
- [ ] Retries carry concrete errors, are capped, and record count + tokens;
- [ ] All four fake-model cases pass;
- [ ] Cap-exceeded failure surfaces as a typed error, never an empty success.

<details class="fold-quote"><summary>Supplement: why feed back the exact validation error</summary>

"Invalid format, retry" tells the model nothing and invites the same mistake. Field path, expected type and actual value enable a targeted fix. Feed back validator-generated descriptions, not the whole user input, to avoid widening the injection surface (see section 13).

</details>
