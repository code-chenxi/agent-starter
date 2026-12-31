# 阶段 3 Agent 开发 · 学习计划

清单：[FastAPI 从零完整学习清单](../../fastapi-prerequisites.md)。前置是 [阶段 2 应用开发](../app/README.md)：结构、配置、数据库、认证、测试、缓存、部署都就绪后，这一阶段只新增一层业务——让大模型调用工具、多步完成任务，并把过程做得可流式、可持久化、可检索、可扩展、可评估。

配套代码在仓库根 `agent-lab/`，每节一个目录、入口 `main.py`，与本文档同编号对应；示例全部纯标准库、离线可运行（`python agent-lab/<节>/main.py`），用假模型/假传输层代替真实服务商——真实调用的形状与校验逻辑与项目一致，但不花额度、结果确定。项目实际代码在 `app/`（`app/models/`、`app/agent/`、`app/tools/`、`app/rag/`、`app/mcp/`、`app/evaluation/` 等），每篇都会指到真实文件与函数。

## 顺序与学法

按编号推进：先接模型（01），再让模型调工具成环（02），然后把执行过程流式推出（03）、落库（04），再给它知识（05 RAG）与外部工具协议（06 MCP，含 LangGraph 编排小节），最后用可靠性与评估收口（07）。每篇学法固定四步：跑示例 → 读讲解并对照项目代码 → 做动手练习 → 按验收清单自测（能演示、能指出证据才勾总清单）。

| 节 | 主题 | 配套代码 | 原周记 |
|---|---|---|---|
| [01 调用大模型 API 与结构化输出](01-model-api.md) | 契约与实现分离、结构化校验、错误分类、mock/real 切换 | `agent-lab/01-model-api/main.py` | [WEEK2](../../../weekly/WEEK2.md) |
| [02 工具调用与 Agent 循环](02-tool-loop.md) | 有界循环、白名单、tool_call_id、高风险审批 | `agent-lab/02-tool-loop/main.py` | [WEEK3](../../../weekly/WEEK3.md) + [WEEK6](../../../weekly/WEEK6.md) 工具/审批 |
| [03 流式响应 SSE](03-streaming-sse.md) | 类型化事件、SSE 帧、断开取消、统一错误 | `agent-lab/03-streaming-sse/main.py` | [WEEK4](../../../weekly/WEEK4.md) |
| [04 对话持久化与任务管理](04-persistence.md) | 三表外键、repository、任务状态机、重启保留 | `agent-lab/04-persistence/main.py` | [WEEK5](../../../weekly/WEEK5.md) |
| [05 RAG](05-rag.md) | 安全加载、切块、bigram+BM25、引用与拒答 | `agent-lab/05-rag/main.py` | [WEEK7](../../../weekly/WEEK7.md) |
| [06 MCP](06-mcp.md) | 协议暴露工具、发现/校验/调用、LangGraph 编排 | `agent-lab/06-mcp/main.py` | [WEEK8](../../../weekly/WEEK8.md) + [WEEK9](../../../weekly/WEEK9.md) |
| [07 可靠性与评估](07-reliability-eval.md) | 重试/超时/幂等/取消/追踪、固定评估集与基线 | `agent-lab/07-reliability-eval/main.py` | [WEEK10](../../../weekly/WEEK10.md) + [WEEK6](../../../weekly/WEEK6.md) 评估 |

## 与原 12 周记录的关系

原 `docs/weekly/WEEK*.md` 是项目推进记录，保留不删；本阶段把 WEEK2–WEEK10 的学习内容按主题重组为 7 篇（WEEK6 的工具/审批进 02、评估进 07；WEEK9 LangGraph 并入 06 单列小节），任务与验收要点逐篇保留并链回周记查证。WEEK1 与 WEEK11 归阶段 2，WEEK12 项目收尾不单独成篇，作发布记录保留。

## 一条贯穿全阶段的原则

模型输出永远是不可信输入：先校验结构再使用、工具执行前审资格、危险动作等外部审批、没证据就拒答、失败要显形而不是包装成成功。七篇的每个设计都是这条原则在不同层面的落地。
