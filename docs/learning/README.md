# 学习笔记

两条线分开，互不混排：总清单管进度，分阶段目录管系统学习。每篇笔记都对应仓库里真实的代码，不写脱离项目的抽象教程。

## 总清单

| 清单 | 内容 |
|---|---|
| [FastAPI 从零完整学习清单](fastapi-prerequisites.md) | 阶段 0 Python 学习、阶段 1 FastAPI 学习、阶段 2 项目实战、阶段 3 Agent 开发、配套知识共 161 项，标注 ⭐ 必学与 ✅ 已学；**打勾只在这里** |
| [思维导图](https://code-chenxi.github.io/agent-starter/mindmap/) | 网页版交互导图：阶段 0 Python 学习、阶段 1 FastAPI 学习、阶段 2 项目实战、阶段 3 Agent 开发、配套知识展开折叠、缩放拖动，点节点跳对应文档，看结构和顺序用，不打勾 |

## 分阶段学习

按总清单顺序系统学，学完一项在总清单打勾，笔记进对应阶段目录。以后新阶段只往 `stages/` 里加，不平铺到外层。

| 阶段 | 入口 | 状态 | 内容 |
|---|---|---|---|
| 阶段 0 Python 学习 | [学习计划](stages/stage0/README.md) | 进行中 | Python 官方教程 3.15 中文版 16 章原文 |
| 阶段 1 FastAPI 学习 | [学习计划](stages/stage1/README.md) | 材料已齐，未开始学 | 一份计划覆盖全部：前置三篇、特性、教程-用户指南、高级用户指南、CLI/编辑器/AI 开发、部署、诀窍，深学 ⭐ 项 |
| 阶段 2 项目实战 | [学习计划](stages/app/README.md) | 材料已齐，未开始学 | 项目结构与配置、数据库与 ORM、认证与 JWT、测试与质量保障、缓存与后台任务、日志部署与发布；代码在 `app-lab/` |
| 阶段 3 Agent 开发 | [学习计划](stages/agent/README.md) | 材料已齐，未开始学 | 模型 API 与结构化输出、工具调用与 Agent Loop、流式响应 SSE、会话持久化、RAG、MCP、可靠性与评估；代码在 `agent-lab/` |
| 阶段 4 前端开发 | [学习计划](stages/frontend/README.md) | 材料已齐，未开始学 | React + TypeScript：Vite、组件状态、调接口、SSE 聊天、工具展示、部署；代码在 `react-lab/` |
| 配套知识 | [学习计划](stages/stage4/README.md) | 材料已齐，未开始学 | pytest、httpx、SQLite、日志、Docker、LLM 接口、Agent Loop、评估；杂项：类型注解、装饰器、上下文管理器、async、HTTP、REST、Pydantic、CLI 与 Git |

## 参考资料

离线备份与原始资料，查证以官方网页为准。

| 资料 | 内容 |
|---|---|
| [Windows 环境安装 FastAPI 及配套操作](reference/windows-fastapi-setup/README.md) | uv、FastAPI、VS Code 环境安装与排障，装饰器/异步/类型注解/Pydantic 基础笔记（2026-12-07 至 12-09） |
| [FastAPI 官方文档整理版](reference/fastapi-official-guides/README.md) | 官方教程/高级/部署离线文档 274 个文件（2026-12-09 整理） |
