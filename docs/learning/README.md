# 学习笔记

三条线分开，互不混排：总清单管进度，分阶段目录管系统学习，项目周记管项目推进中的原理回补。每篇笔记都对应仓库里真实的代码，不写脱离项目的抽象教程。

## 总清单

| 清单 | 内容 |
|---|---|
| [FastAPI 从零完整学习清单](fastapi-prerequisites.md) | 阶段 0 Python 学习、阶段 1 FastAPI 学习、阶段 2 应用开发、阶段 3 Agent 开发、配套知识、附录 · 杂项共 155 项，标注 ⭐ 必学与 ✅ 已学；**打勾只在这里** |
| [思维导图](https://code-chenxi.github.io/agent-starter/mindmap/) | 网页版交互导图：阶段 0 Python 学习、阶段 1 FastAPI 学习、阶段 2 应用开发、阶段 3 Agent 开发、配套知识、附录 · 杂项展开折叠、缩放拖动，点节点跳对应文档，看结构和顺序用，不打勾 |

## 分阶段学习

按总清单顺序系统学，学完一项在总清单打勾，笔记进对应阶段目录。以后新阶段只往 `stages/` 里加，不平铺到外层。

| 阶段 | 入口 | 状态 | 内容 |
|---|---|---|---|
| 阶段 0 Python 学习 | [学习计划](stages/stage0/README.md) | 进行中 | Python 官方教程 3.15 中文版 16 章原文 |
| 阶段 1 FastAPI 学习 · 教程-用户指南 | [学习计划](stages/stage1/README.md) | 材料已齐，未开始学 | 学习计划 + 00-async + 01–50 同层，标题即 00-tutorial 文档，深学 ⭐ 项 |
| 阶段 1 FastAPI 学习 · 高级用户指南 | [学习计划](stages/stage2/README.md) | 材料已齐，未开始学 | advanced 39 节，深学 ⭐ 项 |
| 阶段 1 FastAPI 学习 · 部署 | [学习计划](stages/stage3/README.md) | 材料已齐，未开始学 | deployment 9 节 |
| 阶段 1 FastAPI 学习 · 如何操作 - 诀窍 | [学习计划](stages/howto/README.md) | 材料已齐，未开始学 | how-to 8 节：Pydantic 迁移、GraphQL、自定义路由、OpenAPI 与文档 UI 定制 |
| 阶段 2 应用开发 | [学习计划](stages/app/README.md) | 材料已齐，未开始学 | 项目结构与配置、数据库与 ORM、认证与 JWT、测试与质量保障、缓存与后台任务、日志部署与发布；代码在 `app-lab/` |
| 阶段 3 Agent 开发 | [学习计划](stages/agent/README.md) | 材料已齐，未开始学 | 模型 API 与结构化输出、工具调用与 Agent Loop、流式响应 SSE、会话持久化、RAG、MCP、可靠性与评估；代码在 `agent-lab/` |
| 配套知识 | [学习计划](stages/stage4/README.md) | 材料已齐，未开始学 | pytest、httpx、SQLite、日志、Docker、LLM 接口、Agent Loop、评估 |
| 附录 · 杂项 | [学习计划](stages/misc/README.md) | 材料已齐 | 类型注解、装饰器、上下文管理器、async、HTTP、REST、Pydantic、CLI 与 Git |

## 项目笔记

项目推进中回补的原理笔记，与 `docs/weekly/` 的每周任务清单对应。周记里讲过的概念不等于阶段清单学完；阶段学习到对应项时引用周记、验收过关再在总清单打勾。

| 周 | 笔记 | 内容 |
|---|---|---|
| 第 1 周 | [FastAPI 原理回补](weeks/week1/week1-fastapi.md) | 框架分工、装饰器与路由、Pydantic 校验、错误处理、模型选型 |
| 第 1 周 | [pytest 与测试方法](weeks/week1/week1-pytest.md) | 自动发现、TestClient、先红后绿、monkeypatch、边界测试 |
| 第 1 周 | [Python 坑与计算器原理](weeks/week1/week1-python-pitfalls.md) | bool 是 int 子类、浮点非有限值、AST 白名单、虚拟环境 |

## 参考资料

离线备份与原始资料，查证以官方网页为准。

| 资料 | 内容 |
|---|---|
| [Windows 环境安装 FastAPI 及配套操作](reference/windows-fastapi-setup/README.md) | uv、FastAPI、VS Code 环境安装与排障，装饰器/异步/类型注解/Pydantic 基础笔记（2026-12-07 至 12-09） |
| [FastAPI 官方文档整理版](reference/fastapi-official-guides/README.md) | 官方教程/高级/部署离线文档 274 个文件（2026-12-09 整理） |
