# 01 调用大模型 API 与结构化输出

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套：`agent-lab/01-model-api/main.py`。项目落点：`app/models/`。

## 目标

- mock 与真实模型可切换，接口层代码不动；
- 模型返回先校验再使用，坏数据明确拒绝；
- Key 只在环境变量，不进响应、日志、Git；
- 超时/临时故障/拒绝/坏数据各有稳定错误码，测试离线可跑。

## 必要概念

### 契约与实现分离

上层只依赖 `ModelClient.generate(messages, tools) -> ModelResponse`；`MockModelClient`（确定性、离线）与 `OpenAICompatibleClient`（httpx 调 `/chat/completions`）是两种实现，`factory.build_model_client(settings)` 按配置选。Mock 同输入同输出才能进自动测试；真实模型只手工验连通。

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

### 配置决定模式

`AGENT_MODEL_MODE`（auto/mock/real）+ `AGENT_MODEL_API_KEY` 有无 → `Settings.effective_model_mode`：mock 恒 mock；auto/real 有 Key 才 real，无 Key 回退 mock（没 Key 也能起服务）。验真实调用前先看 `/health` 的 mode，防误以为在调真实模型。`base_url` 后拼 `/chat/completions`，末尾 `/v1` 以服务商文档为准。

### 结构化输出：先校验，再使用

模型输出是不可信输入。校验要点：`choices[0].message` 存在；`finish_reason=length/content_filter` 是截断/过滤，不能当完整响应；工具 `function.arguments` 线缆上是 JSON 字符串，先解析再校验；工具调用 id 唯一、名称非空、参数是对象；内容与工具调用不能同时为空；usage 缺失按 0、形状错误报错。给模型看的工具 schema 只是说明书，执行期还要在注册表复验（02 节）。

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

### 错误分类

先分清「重试有用」还是「改请求才有用」：超时、429、5xx 是暂时故障（`retryable=True`）；鉴权失败、请求被拒、坏数据重试无用。项目里对应 `ModelTimeoutError` / `ModelTransientError` / `ModelProviderError` / `ModelResponseError` / `ModelConfigurationError`，经 `app/core/errors.py` 的 `model_error_spec()` 映射为 HTTP 状态码 + 稳定错误码；上游错误体不原样透传（可能含凭据）。重试策略在 07 节。

```python
def classify_http_error(status: int) -> ModelError:
    """先分清「重试有用」还是「改请求才有用」。"""
    if status in (408, 429) or status >= 500:
        return ModelError("MODEL_TRANSIENT", retryable=True)
    return ModelError("MODEL_PROVIDER_REJECTED", retryable=False)
```

## 动手任务

在 `app/` 上实现（已有参考实现时先自己写再对照）：

1. 跑配套示例，看四种坏响应为何被拒：`python agent-lab/01-model-api/main.py`。
2. `app/models/base.py`：定义 `Message`、`ToolCall`、`ToolSchema`、`ModelUsage`、`ModelResponse`（Pydantic，含「内容与工具调用不能同时为空」「tool_call id 唯一」「finish_reason 必须完整」校验）与抽象 `ModelClient`。
3. `app/models/mock.py`：实现确定性 `MockModelClient`，至少支持 `calc 12*8+5`、`todo …`、`multi 23*4 -> …` 三种输入的工具调用与最终回答。
4. `app/models/openai_compat.py`：实现 `OpenAICompatibleClient`——组装 messages+tools、带超时 POST `/chat/completions`、`_parse_response()` 逐层校验、按上表分类错误、响应体大小有界。
5. `app/core/config.py` + `app/models/factory.py`：`Settings.effective_model_mode` 与 `build_model_client()`；Key 只从环境变量读，`/health` 只暴露 mode。
6. 接入 `POST /agent` 与 `/health`（`app/main.py`）；测试用假客户端/`httpx.MockTransport` 注入，不连真实服务。
7. 补两个坏响应断言进示例或测试：重复 tool_call id、usage 形状错误。

## 验收标准

- [ ] `python agent-lab/01-model-api/main.py` 断言全过；
- [ ] 无 Key 启动，`curl -s http://127.0.0.1:8000/health` 显示 mock；设 `AGENT_MODEL_MODE=real` + Key 后显示 real，接口代码未改；
- [ ] `curl -s -X POST http://127.0.0.1:8000/agent -H "content-type: application/json" -d '{"text":"calc 12*8+5"}'` 返回含结果 101 的响应；
- [ ] 构造截断、空响应、重复 id、arguments 非 JSON 四种响应，均被拒绝且错误码稳定（不是 500 堆栈）；
- [ ] 429 与 401 分别映射为 retryable / 不可重试；代码、响应、日志里搜不到 Key；
- [ ] 断网或无 Key 时 `.venv/bin/python -m pytest -q` 全绿。

## 进阶任务

- 成本统计：每次调用记录 token 用量与估算费用，按天汇总，超预算告警或拒绝。
- 多模型切换：同一接口可切换两个模型，配置里改，不改代码。
- 结构化输出兜底：模型返回不合 schema 时自动重试一次，再失败返回明确错误。

验收：能查到每次调用花了多少 token；切模型只改配置；构造坏输出能被兜底逻辑接住。

## 常见坑

- Key 进 Git、日志或 `/health`；以为设了 real 就在调真实模型（无 Key 回退 mock）。
- 信任模型 JSON 直接取字段；忽略 `finish_reason`；把 `arguments` 当对象直接用。
- 只给 schema、执行不复验；上游错误体原样透传。
- `base_url` 多/少 `/v1`；usage 缺失就崩。
- 在路由里直接发模型 HTTP 请求，配置/超时/错误分类散落各处。
- 测试依赖真实服务商：不确定还花额度。
