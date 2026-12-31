# 第 12 周：项目收尾与发布

参考：配套代码 `weekly-lab/week12/main.py`；项目代码与材料在 `README.md`、`docs/architecture.md`、`docs/demo.md`，工作台生成器在 `app/workbench/`，结构化数据在 `docs/workbench/progress.json`，发布流水线在 `.github/workflows/pages.yml`。本文为原创表述。

周期：2026-12-19。预算：3–4 小时。
**状态：已完成，依赖环境的检查已注明。** 2026-12-19 全部代码、测试、文档与 Pages 部署工作通过，离线测试 **370 个**。

## 本节目标

- 把文档、最终验证与静态工作台收拢成一个完整的 12 周计划交付物；
- 新读者只看 `README.md` 就能装好、跑起来，不需要问作者；
- 全部能力逐项验收，数字来自真实运行，不编造；
- 发布物可重复生成：工作台由结构化数据生成，而不是手写页面改到哪算哪。

## 概念讲解

### 收尾不是「写完代码」，而是「别人能接手」

最后一周的活儿看起来不性感：定稿 README、架构文档与五分钟演示指南，重跑最终评测存回归报告，生成工作台并部署，逐项验收交接。但这正是项目从「我机器上能跑」变成「别人能装、能验、能改」的分界线。配套代码 `weekly-lab/week12/main.py` 把发布纪律压成两个小函数：`next_version` 按语义化版本规则算下一个版本号——功能批次升 minor、纯修复升 patch、major 只在明确决定时才动；`release_ready` 逐项核对发布清单，返回是否就绪以及还缺哪几项。清单没全绿就不发版，缺什么说清楚，这就是收尾的态度。

### 工作台：结构化数据生成页面

`app.workbench` 用 Pydantic 校验 `docs/workbench/progress.json`，再渲染出确定性的、转义过的、无后端的 HTML 页面。数据里包含全部 12 个周里程碑、62 项任务、状态、测试计数与 Issue/PR 编号。「确定性」的意思是同一份数据每次生成同样的页面，差异只来自数据变化，这样生成物可以提交进仓库、可以在 CI 里比对是否过期。

提交的页面是响应式的，支持深色配色，没有 JavaScript 时内容也完整可见，有 JavaScript 时多出本地搜索与状态筛选。没有 CDN 资源、没有统计、没有密钥、没有网络调用——静态页就该是静态的，离线打开也一样。

GitHub Actions 流水线跑完整测试套件，重新生成并核对页面，只上传 `docs/workbench`，用仓库范围的 Pages 权限部署。GitHub Pages 是通过 REST API 启用的。

### 最终入口一览

- 项目指南：`README.md`
- 架构与信任边界：`docs/architecture.md`
- 五分钟演示：`docs/demo.md`
- 验证报告：`docs/reports/week12-final-verification.md` 与 `docs/reports/week12-final-verification.json`
- 工作台结构化数据源：`docs/workbench/progress.json`
- 工作台地址：<https://code-chenxi.github.io/agent-starter/>
- Pages 流水线：`.github/workflows/pages.yml`

### 仍依赖环境的检查

- 当前环境没有 Docker CLI 与守护进程，所以镜像没有实际构建，容器与卷重启也没有执行（第 11 周欠的那一项）；
- 没有发过真实的模型服务商请求。OpenAI 兼容客户端、重试、超时与错误映射用 MockTransport 与注入的客户端覆盖；运行时凭据仍由操作者提供；
- Compose 刻意只绑本地。公网部署仍需要鉴权、TLS、限流与外部密钥管理。

把没验的写明没验，和把验过的写清数字一样重要——验收清单最后一项保持未勾，就是这个道理。

## 动手练习

1. 跑配套示例，练习语义化版本与发布清单核对：

   ```bash
   python weekly-lab/week12/main.py
   ```

   预期输出断言通过一行。给清单加一项你自己项目的检查（比如「更新日志已写」），确认未就绪时缺失项报得准确。

2. 项目任务要点（对应下方本周任务）：定稿 README、架构文档与五分钟演示指南；重跑最终评测并保存回归报告；加入经校验的结构化工作台数据与确定性 HTML 生成器；构建静态工作台、接上 GitHub Actions 的 Pages 部署并验证 HTTP 200；最后完成总验收、发布文档与交接。

## 常见坑

- **README 与实际对不上**：命令改了、数字旧了，新读者第一步就卡住。收尾时照着 README 从零走一遍。
- **验证数字凭印象写**：测试数、评测分数必须来自真实运行记录，没跑就写没跑，不猜。
- **手写工作台页面**：状态散落在 HTML 里，改一处漏一处。数据结构化、页面生成，改数据重新生成即可。
- **生成物不提交或不核对**：页面与数据脱节，线上看到的是旧状态。CI 里重新生成并比对，过期就红。
- **把未验项藏起来**：依赖环境的检查没跑就明说，验收清单留空项，比假装全绿可信得多。
- **版本号随手涨**：功能、修复、破坏性变更对应不同的位，规则先定好再发版。

## 本周任务

- [x] W12-T01（[Issue #167](https://github.com/code-chenxi/agent-starter/issues/167) /
  [PR #172](https://github.com/code-chenxi/agent-starter/pull/172)）定稿 README、
  架构文档与五分钟演示指南。
- [x] W12-T02（[Issue #168](https://github.com/code-chenxi/agent-starter/issues/168) /
  [PR #173](https://github.com/code-chenxi/agent-starter/pull/173)）重跑最终评测，
  保存回归报告。
- [x] W12-T03（[Issue #169](https://github.com/code-chenxi/agent-starter/issues/169) /
  [PR #174](https://github.com/code-chenxi/agent-starter/pull/174)）加入经校验的
  结构化工作台数据与确定性 HTML 生成器。
- [x] W12-T04（[Issue #170](https://github.com/code-chenxi/agent-starter/issues/170) /
  [PR #175](https://github.com/code-chenxi/agent-starter/pull/175)）构建静态工作台，
  加入 GitHub Actions 的 Pages 部署，并验证 HTTP 200。
- [x] W12-T05（[Issue #171](https://github.com/code-chenxi/agent-starter/issues/171) /
  [PR #176](https://github.com/code-chenxi/agent-starter/pull/176)）
  完成最终验收、发布文档与交接。

## 验收清单

- [x] 新读者能照 `README.md` 安装并启动项目。
- [x] 完整离线 pytest 套件通过（`370 passed`）。
- [x] 多步工具调用与调用/结果关联可用。
- [x] SSE 流式响应与断开取消可用。
- [x] 会话、消息、任务、审批、追踪与成本都能持久化。
- [x] 固定的 25 项任务评测与对比报告齐备。
- [x] Markdown RAG 能给出引用，无证据时拒答。
- [x] Agent 能通过 MCP 发现并调用工具。
- [x] 手动与 LangGraph 两种编排通过六场景一致性套件。
- [x] 超时、重试、幂等、日志、取消与任务追踪齐备。
- [x] 12 周工作台由结构化数据生成并部署到 GitHub Pages。
- [ ] 真实服务商请求与实际 Docker 镜像构建/重启未在本环境运行；两条路径都有离线覆盖与文档说明。

## 运行与验证

生成工作台并本地预览：

```bash
.venv/bin/python -m app.workbench \
  --data docs/workbench/progress.json \
  --output docs/workbench/index.html

.venv/bin/python -m http.server 8080 --directory docs/workbench
```

打开 `http://127.0.0.1:8080/`。

最终验证全套命令：

```bash
.venv/bin/python -m pytest -q
.venv/bin/python -m app.evaluation \
  --json-output /tmp/evaluation.json \
  --markdown-output /tmp/evaluation.md
.venv/bin/python -m app.rag.evaluation \
  --json-output /tmp/rag.json \
  --markdown-output /tmp/rag.md
.venv/bin/python -m app.frameworks.benchmark --iterations 15 \
  --json-output /tmp/framework.json \
  --markdown-output /tmp/framework.md
.venv/bin/python -m app.deployment --files-only --root .
```

2026-12-19 的验证结果：

- `370 passed`，完全离线；
- 固定评测 `25/25`；相对第 6 周与第 10 周，正确性、工具、参数、异常、token 与成本均无回归；
- RAG 评测 `10/10`；top-k `8/8`；证据 `8/8`；拒答 `10/10`；
- 手动与 LangGraph 一致性 `6/6`；
- 部署配置 `11/11`；
- Pages 流水线运行 `50443142458` 成功完成；
- `https://code-chenxi.github.io/agent-starter/`、`styles.css` 与 `app.js` 均返回 HTTP 200。

## 小结

12 周走完，交付的不只是一个能跑的 Agent，而是一套可交接的工程：手动循环打底、框架可选接入、可靠性与可观测性兜底、容器部署收口，最后用文档、评测报告与结构化生成的工作台把状态讲清楚。收尾的纪律就三条——数字来自真实运行、生成物可重复生成、没验的明说没验。做到这三条，项目才算真正发布。
