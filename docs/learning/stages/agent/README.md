# 阶段 3 Agent 开发 · 学习计划

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)。前置：[阶段 2 应用开发](../app/README.md)。

本阶段以**任务单**为主线：每篇先给必要概念（阶段 1 没学过的才讲，精简配代码），然后在 `app/` 上分步实现，最后按验收标准逐条判定。仓库 `app/` 是参考实现——先按任务单自己写/改，再对照，不要只读。配套 `agent-lab/<节>/main.py` 纯标准库、离线可运行（假模型/假传输层），先跑它看清形状，再落到 `app/`。

每篇固定结构：目标 → 必要概念 → 动手任务 → 验收标准 → 常见坑。

| 节 | 动手任务（在 app/ 上实现） | 配套代码 |
|---|---|---|
| [01 调用大模型 API 与结构化输出](01-model-api.md) | `app/models/` 契约、mock、真实客户端、配置切换、错误分类 | `agent-lab/01-model-api/main.py` |
| [02 工具调用与 Agent 循环](02-tool-loop.md) | `app/agent/` 有界循环、白名单、失败收容；`app/tools/` 五工具；`app/approvals/` 审批 | `agent-lab/02-tool-loop/main.py` |
| [03 流式响应 SSE](03-streaming-sse.md) | 类型化事件、SSE 编解码、断开取消、request_id 贯穿 | `agent-lab/03-streaming-sse/main.py` |
| [04 对话持久化与任务管理](04-persistence.md) | 三表+repository、任务状态机、重启保留、故障映射 | `agent-lab/04-persistence/main.py` |
| [05 RAG](05-rag.md) | 安全加载、切块、bigram+BM25、引用校验与拒答 | `agent-lab/05-rag/main.py` |
| [06 MCP](06-mcp.md) | stdio 服务端/客户端、schema 转换、桥接注册表；LangGraph 编排小节 | `agent-lab/06-mcp/main.py` |
| [07 可靠性与评估](07-reliability-eval.md) | 重试/超时/幂等/取消/追踪；固定评估集与基线 | `agent-lab/07-reliability-eval/main.py` |

顺序：接模型（01）→ 工具成环（02）→ 流式推出（03）→ 落库（04）→ 给知识（05）→ 外部工具协议（06）→ 可靠性与评估收口（07）。

贯穿原则：模型输出永远是不可信输入——先校验再使用、工具执行前审资格、危险动作等外部审批、没证据就拒答、失败要显形而不是包装成成功。

本阶段按主题组织为 7 篇：工具/审批进 02、评估进 07，LangGraph 编排并入 06。
