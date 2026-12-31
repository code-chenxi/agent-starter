# 每周任务与复盘

12 周计划每周一份任务清单：周期、预算投入、任务拆分、验收标准与完成状态。清单是当周执行的依据，写完即存档，完成后只更新状态与复盘，不改任务原文。

> 说明：本目录是 12 周项目的按周记录（存档保留，导图的按周视图也保留）。学习清单已重组为六组——阶段 0 Python 学习、阶段 1 FastAPI 学习、阶段 2 应用开发（`docs/learning/stages/app/`）、阶段 3 Agent 开发（`docs/learning/stages/agent/`）、配套知识、附录 · 杂项，共 155 项；原 12 周项目学习分组的内容已拆入阶段 2 / 阶段 3，配套代码在 `app-lab/` 与 `agent-lab/`。

命名规范：`WEEKN.md`，一周一份，按周次递增（WEEK1、WEEK2、…）。

| 周 | 清单 | 周期 | 状态 |
|---|---|---|---|
| 第 1 周 | [修复 starter，建立 pytest 基础](WEEK1.md) | 2026-12-15 至 12-21 | 已完成（2026-12-16，实际约 2 小时） |
| 第 2 周 | [真实模型 API 与结构化输出](WEEK2.md) | 2026-12-19 | 已完成（53 tests passed） |
| 第 3 周 | [手写多步 Agent Loop](WEEK3.md) | 2026-12-19 | 已完成（70 tests passed） |
| 第 4 周 | [流式响应与统一错误处理](WEEK4.md) | 2026-12-19 | 已完成（80 tests passed） |
| 第 5 周 | [SQLite 会话与任务持久化](WEEK5.md) | 2026-12-19 | 已完成（97 tests passed） |
| 第 6 周 | [工具扩展、人工审批与评估集](WEEK6.md) | 2026-12-19 | 已完成（124 tests passed） |
| 第 7 周 | [最小 RAG](WEEK7.md) | 2026-12-19 | 已完成（161 tests passed） |
| 第 8 周 | [MCP](WEEK8.md) | 2026-12-19 | 已完成（177 tests passed） |
| 第 9 周 | [可选 LangGraph 编排](WEEK9.md) | 2026-12-19 | 已完成（195 tests passed） |
| 第 10 周 | [可靠性与可观测性](WEEK10.md) | 2026-12-19 | 已完成（226 tests passed） |
| 第 11 周 | [Docker 部署](WEEK11.md) | 2026-12-19 | 配置与离线验证完成；当前环境无 Docker，实际构建待有 Docker 主机复验（234 tests passed） |
| 第 12 周 | [项目收尾与发布](WEEK12.md) | 2026-12-19 | 已完成（370 tests passed；Pages 已部署并返回 200） |

## 和其他目录的关系

- 计划定稿：`docs/roadmap/`（03 为 12 周执行版定稿）
- 当周学到的原理笔记：`docs/learning/weeks/`（与这里的周次对应，如 `weeks/week1/`）
- 系统学习清单：`docs/learning/fastapi-prerequisites.md`（六组共 155 项，打勾只在总清单）
- 每任务的 Issue / 分支 / PR 流程：`docs/WORKFLOW.md`
