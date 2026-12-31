# 06 MCP（模型上下文协议）

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)（勾选只在总清单）。配套：`agent-lab/06-mcp/main.py`。项目落点：`app/mcp/`，LangGraph 在 `app/frameworks/`。

## 目标

- 说清 MCP 解决什么：工具以协议暴露，先发现再调用；
- 独立启动 stdio MCP 服务端，客户端连接、发现、调用；
- MCP 工具桥接进 Agent 注册表，调用走协议不走本地函数；
- （LangGraph 小节）划清框架边界，用一致性证明等价。

## 必要概念

### 三个角色与一条 stdio 通道

02 节工具是进程内函数，加工具要改代码发版本。MCP（Model Context Protocol）把工具变协议服务：服务端声明工具清单与输入 schema，客户端先发现（list）再调用（call），工具可独立进程/语言/发布；代价是多一层协议与进程管理。服务端 `app/mcp/server.py` 用 FastMCP 暴露 calculator，`python -m app.mcp.server` 独立启动，经 stdio 收发 JSON-RPC。铁律：stdout 是协议通道，服务端日志一律走 stderr，杂散 print 会破帧。客户端 `McpStdioClient` 拉起子进程、初始化、发现、调用，三段都有有界超时。

```python
def create_server() -> FastMCP:
    server = FastMCP(
        SERVER_NAME,
        instructions="Safe local tools exposed by Agent Starter.",
    )

    @server.tool(
        name="calculator",
        description="Safely evaluate a finite arithmetic expression (+, -, *, /).",
        annotations=ToolAnnotations(
            readOnlyHint=True,
            destructiveHint=False,
            idempotentHint=True,
            openWorldHint=False,
        ),
    )
    def calculator_tool(
        expr: Annotated[
            str,
            Field(
                min_length=1,
                max_length=200,
                description="Finite arithmetic expression using +, -, *, and /.",
            ),
        ],
    ) -> str:
        """Evaluate a bounded finite arithmetic expression."""
        return calculate_tool(expr)

    return server
```

### 发现、校验、调用的顺序

桥接层 `app/mcp/bridge.py` 的 `discover()` 发现工具、`register_discovered_tools()` 注册进 `ToolRegistry`，对循环与本地工具无区别，协议细节不漏上层。发现到的 JSON schema 先经 `app/mcp/schema.py` 的 `build_arguments_model()` 转严格 Pydantic 模型，本地校验通过才发请求；转换不了的复杂 schema 显式报错，宁可失败不生成错误校验。示例用 JSON-RPC 形状演示 list/call/错误，握手与能力协商由 SDK 处理。

```python
class ToolServer:
    """模拟 MCP 服务端：工具带输入 schema 暴露，调用前本地校验。"""

    def __init__(self, tools: dict) -> None:
        # tools: 名称 -> (处理函数, 必填参数集合)
        self.tools = tools

    def handle(self, raw: str) -> str:
        request = json.loads(raw)
        method, req_id = request.get("method"), request.get("id")
        try:
            if method == "tools/list":
                result = {"tools": [
                    {"name": name, "inputSchema": {
                        "type": "object", "required": sorted(required)}}
                    for name, (_, required) in sorted(self.tools.items())]}
            elif method == "tools/call":
                params = request["params"]
                handler, required = self.tools[params["name"]]
                arguments = params.get("arguments", {})
                missing = required - arguments.keys()
                if missing:  # 参数不合法不浪费一次协议往返
                    raise ValueError(f"缺少参数：{sorted(missing)}")
                result = {"content": handler(**arguments)}
            else:
                raise ValueError(f"未知方法：{method}")
            return json.dumps({"jsonrpc": "2.0", "id": req_id,
                               "result": result}, ensure_ascii=False)
        except Exception as exc:  # 错误分型走协议返回，不崩进程
            return json.dumps({"jsonrpc": "2.0", "id": req_id,
                               "error": {"message": str(exc)}},
                              ensure_ascii=False)
```

### 失败处理与生命周期

错误分四档：`McpConnectionError`、`McpTimeoutError`、`McpProtocolError`、`McpToolError`，桥接后映射工具层稳定错误。错误文本脱敏（绝对路径打码、子进程 stderr 不外泄）；取消/异常时关会话、退子进程，不留孤儿。冒烟入口：`python -m app.mcp --list`。当前刻意不把 MCP 工具默认挂生产注册表（启动多拉进程，常驻/重连策略未定）——是明写的限制。证明「走了协议」：停掉服务端调用必须失败，还能算说明偷走本地函数。

### 小节：LangGraph 编排

先手写循环（02 节）再选一个框架。选型理由在 ADR（`docs/adr/0001-agent-framework.md`）：显式状态与条件路由对应既有 `model → tools → model`、能调自有 `ModelClient` 与 `ToolRegistry`、不绑定服务商。图三要素：状态（`AgentGraphState`，只放可序列化数据）、节点（只返回局部更新）、条件边（只路由不做业务）；有环必须有步数上限。开关 `AGENT_ORCHESTRATOR`（manual/langgraph）校验后在 `/health` 暴露，手动为默认。边界：框架管状态合并/路由/事件分发，应用管凭据、白名单、校验、审批、持久化、SSE、错误码——先问「删掉框架还剩什么」。等价用证据：`app/frameworks/benchmark.py` 六个 parity 场景（多步成功、白名单拒绝、未知工具、工具失败、审批暂停、步数上限）逐项比对，只测正常路径不算等价。

```python
    def _build_graph(self):
        builder = StateGraph(AgentGraphState)
        builder.add_node("model", self._model_node)
        builder.add_node("tools", self._tools_node)
        builder.add_node("finalize", self._finalize_node)
        builder.add_edge(START, "model")
        builder.add_conditional_edges(
            "model",
            self._route_after_model,
            {"tools": "tools", "finalize": "finalize"},
        )
        builder.add_conditional_edges(
            "tools",
            self._route_after_tools,
            {"model": "model", "finalize": "finalize"},
        )
        builder.add_edge("finalize", END)
        return builder.compile()
```

## 动手任务

在 `app/` 上实现（已有参考实现时先自己写再对照）：

1. 跑示例，对照发现/schema、协议调用、错误返回、图编排环四组断言：`python agent-lab/06-mcp/main.py`。
2. `app/mcp/server.py`：FastMCP 暴露 calculator（带注解与参数约束），stdio 启动，日志走 stderr。
3. `app/mcp/client.py`：异步 stdio 客户端——拉子进程、初始化、发现、调用；连接/发现/调用三段超时；四档错误类型；取消时干净关闭。
4. `app/mcp/schema.py` + `bridge.py`：JSON schema 转严格 Pydantic 模型（不支持则显式报错）；发现到的工具注册进 `ToolRegistry`。
5. 冒烟：`python -m app.mcp --list` 看工具与 schema；经桥接调用 calculator 算 `12*8+5`；停服务端再调用确认失败。
6. LangGraph：`app/frameworks/langgraph_adapter.py` 用既有契约实现 model/tools/finalize 节点与条件边；`AGENT_ORCHESTRATOR` 开关校验；跑 parity 基准。

## 验收标准

- [ ] 示例断言全过；`python -m app.mcp --list` 列出 calculator 及输入 schema；
- [ ] 经协议调用返回 101；停掉服务端后调用失败（证明走协议）；非法参数在本地被拒、不发协议请求；
- [ ] 连接失败/超时/协议错误/工具错误映射稳定错误，文本无绝对路径；取消后无孤儿子进程；
- [ ] `AGENT_ORCHESTRATOR=langgraph` 启动跑 multi 任务 steps 与 manual 一致，`/health` 显示当前编排；写错开关值启动即报错；
- [ ] parity 6/6 一致；手动仍为默认；`.venv/bin/python -m pytest -q` 全绿。

## 进阶任务

- MCP 自建 server：把自己项目的一个能力（如查任务、查日志）做成 MCP server，Agent 能调用。
- 权限控制：server 侧校验调用方，危险工具默认不暴露。
- 多 server 管理：同时接 2 个以上 server，工具重名时能区分来源。

验收：自建 server 被 Agent 成功调用并完成任务；未授权调用被拒。

## 常见坑

- 往 stdout 打日志破 stdio 帧；发现后不校验直接调用。
- 超时只设在调用上；取消后不关子进程留孤儿。
- 错误带绝对路径/stderr 外泄；不支持的 schema 悄悄放行。
- 协议细节漏到上层；MCP 工具默认挂生产不考虑常驻重连。
- （LangGraph）框架当平台替换、两个框架都上、等价靠口头、图忘步数上限、状态塞不可序列化对象、节点回写整份状态、路由做业务、只测正常 parity、节点事件当 token 流。
