# 第 12 周：项目收尾与发布

参考：配套代码 `app-lab/06-logging-deploy/main.py`；项目代码与材料在 `README.md`、`docs/architecture.md`、`docs/demo.md`，工作台生成器在 `app/workbench/`，结构化数据在 `docs/workbench/progress.json`，发布流水线在 `.github/workflows/pages.yml`。本文为原创表述。

周期：2026-12-19。预算：3–4 小时。
**状态：已完成，依赖环境的检查已注明。** 2026-12-19 全部代码、测试、文档与 Pages 部署工作通过，离线测试 **370 个**。

## 本节目标

- 把文档、最终验证与静态工作台收拢成一个完整的 12 周计划交付物；
- 新读者只看 `README.md` 就能装好、跑起来，不需要问作者；
- 全部能力逐项验收，数字来自真实运行，不编造；
- 发布物可重复生成：工作台由结构化数据生成，而不是手写页面改到哪算哪。

## 这周学什么

第 12 周没有新功能，学的是把十二周成果变成**别人能理解、运行和验证的项目**。路线图的实际任务与 README 清单可以整理成下面的知识点：

| 知识点 | 要理解什么 | 项目落点 |
| --- | --- | --- |
| README 写作 | 新读者只看一份文档就能装好、跑起来、知道边界 | `README.md`：介绍、功能范围、技术栈、环境、配置启动、API、测试、执行流程、评估、限制 |
| 架构文档 | 请求怎么流动、模块归谁、信任边界在哪 | `docs/architecture.md` 的流程图、生命周期与模块归属表 |
| 演示脚本 | 3–5 分钟内把核心能力走一遍，每步有预期输出 | `docs/demo.md` 五分钟演示，离线 mock 模式可跑 |
| 最终评测与回归报告 | 数字来自真实运行，与基线逐项比对 | `app/evaluation/`、`app/rag/evaluation/`、`app/frameworks/benchmark.py` 及 `docs/reports/` |
| 结构化数据与生成器 | 状态存数据、页面靠生成，改数据不改页面 | `docs/workbench/progress.json`、`app/workbench/models.py`、`app/workbench/build.py` |
| 数据校验 | 生成前先用 schema 卡住非法状态，错误不泄漏内容 | `WorkbenchData` 的模型校验器，`load_workbench_data` |
| 确定性生成与过期检查 | 同数据同页面，CI 能发现生成物过期 | `python -m app.workbench --check` |
| 静态发布流水线 | 测试、生成、核对、部署分阶段，权限最小化 | `.github/workflows/pages.yml` 的 verify/build/deploy 三段 |
| 语义化版本与发布清单 | 版本号怎么涨、发版前逐项核对什么 | 配套示例 `next_version` 与 `release_ready` |
| 已知限制与交接 | 没验的明说没验，后续计划写清触发条件 | 本节「仍依赖环境的检查」与验收清单未勾项 |

学习顺序建议：先以陌生人视角通读 `README.md` 并照着从零启动，再读架构文档与演示指南，然后亲手重跑一遍最终验证命令，最后读工作台的数据模型与生成器、看 Pages 流水线如何把它们串起来。这一周的评判标准不在代码量，而在**交接成本**：下一个人接手时需要问作者的问题越少，收尾做得越好。

## 概念讲解

### 收尾不是「写完代码」，而是「别人能接手」

最后一周的活儿看起来不性感：定稿 README、架构文档与五分钟演示指南，重跑最终评测存回归报告，生成工作台并部署，逐项验收交接。但这正是项目从「我机器上能跑」变成「别人能装、能验、能改」的分界线。配套代码 `app-lab/06-logging-deploy/main.py` 把发布纪律压成两个小函数：`next_version` 按语义化版本规则算下一个版本号——功能批次升 minor、纯修复升 patch、major 只在明确决定时才动；`release_ready` 逐项核对发布清单，返回是否就绪以及还缺哪几项。清单没全绿就不发版，缺什么说清楚，这就是收尾的态度。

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

### README 与架构文档各回答什么

两份文档分工明确。`README.md` 回答「这是什么、怎么装、怎么跑、怎么验」：项目介绍与功能范围、技术栈、环境要求、配置与启动步骤、API 说明、测试命令、Agent 执行流程、评估结果与已知限制——正好对应路线图给 README 的十项清单。`docs/architecture.md` 回答「它内部怎么工作、边界在哪」：请求流程图（中间件顺序、执行存储、两种编排、共享运行时、审批与幂等、RAG、追踪）、请求生命周期、模块归属表。写的时候有个检验方法：README 里的每条命令都应该能复制粘贴直接跑，架构文档里的每个模块名都应该能在 `app/` 下找到对应目录。文档与代码对不上，是收尾阶段最常见的腐烂方式。

`docs/demo.md` 则是把能力变成可演示的剧本：健康与就绪、多步 Agent 与追踪、流式与断开取消、审批与幂等、RAG 与 MCP、LangGraph 一致性、验证与部署，每段标注时长与预期现象，全部在 mock 模式离线可跑、无需 API 密钥。演示的价值不只是展示，它还是一次人工冒烟：照着演示走一遍走不通，说明文档或代码至少有一处已经过期。

### 工作台数据模型：先校验，再生成

`docs/workbench/progress.json` 不是随手写的 JSON。`app/workbench/models.py` 用 Pydantic 定义了三层模型并全部 `extra="forbid"`（多写一个字段就报错）：`ProjectInfo`（名称、仓库、更新日期、最新测试数）、`TaskProgress`（任务 id 必须匹配 `W\d{2}-T\d{2}`、状态只能是四种枚举、已完成任务必须有 Issue 号）、`WeekProgress`（周号 1–12、文档路径必须匹配 `docs/weekly/WEEK*.md`、任务 id 前缀必须与周号一致、已完成周不能含未完成任务），最外层 `WorkbenchData` 再校验十二周恰好按 1 到 12 排列、全部任务 id 全局唯一。`app/workbench/build.py` 的 `load_workbench_data` 先用有界读取（`read_bounded_json`，上限 1 MiB）读文件，再 `model_validate`；校验失败只报「数据无效」而不回显文件内容——连错误信息都不泄漏，这是全项目一致的习惯。

为什么进度数据要这么严？因为它同时是**展示数据与验收记录**：62 项任务的状态、Issue/PR 编号、每周测试计数都从这里渲染。schema 卡住格式错误与逻辑矛盾（比如周已完成但任务未完成），页面上就不会出现自相矛盾的状态。这和第 10 周「不变量放构造期」、第 11 周「部署约定写成校验」是同一条工程纪律在收尾阶段的延续。

### 确定性生成与 Pages 流水线

`build_workbench_html` 把校验过的数据渲染成无后端 HTML：同一份数据每次生成逐字节相同的页面，生成物因此可以提交进仓库、可以在 CI 里比对。`app/workbench/__main__.py` 提供 `--check` 模式：重新生成并与现有 `docs/workbench/index.html` 比对，不一致就报错退出——改了 `progress.json` 忘了重新生成，CI 会红。页面本身响应式、支持深色、无 JavaScript 时内容完整、有 JavaScript 时多本地搜索与状态筛选；无 CDN、无统计、无密钥、无网络调用，离线打开与线上一致。

`.github/workflows/pages.yml` 把发布拆成三段且权限递进最小化：`verify` 段只读权限，装开发依赖跑完整测试套件；`build` 段在 verify 通过后生成工作台、跑 `--check` 核对、上传 `docs/workbench` 为 Pages 产物；`deploy` 段才拿 `pages: write` 权限部署。触发路径限定在工作台、文档与相关代码变更时。分段的意义是：测试不过就不构建，构建产物过期就不部署，任何一段红了都知道卡在哪。最终验证里记录的流水线运行编号与三个 URL 的 HTTP 200，就是这条链真实跑通的证据。

### 最终验证：五套数字各证明什么

收尾验证不是只跑一遍 pytest。五套命令各盯一类回归：完整离线测试套件（370 个）证明代码行为；固定评测 `app.evaluation`（25/25）证明 Agent 任务行为相对第 6、10 周基线无回归，比对口径含正确性、工具、参数、异常、token 与成本；RAG 评测 `app.rag.evaluation`（10/10，含 top-k、证据与拒答子项）证明检索与引用质量；框架基准 `app.frameworks.benchmark`（6/6）证明两种编排仍一致；部署文件校验（11/11）证明容器约定未被改坏。报告存进 `docs/reports/` 并带 JSON 版本，数字可复查、可比对。配套示例的 `release_ready` 把这套纪律压成一个函数：清单逐项核对，未就绪就报出缺哪几项——发版判断不靠感觉，靠清单全绿。

### 交接清单：接手者需要知道什么

收尾交接至少要让接手者能回答：怎么启动（README）、结构怎么分（架构文档）、怎么演示（demo）、怎么验证（五套命令与报告位置）、状态在哪看（工作台与 `progress.json`）、什么没验（真实服务商请求、Docker 实机构建）、什么情况下要重估决策（ADR 的 revisit triggers、公网部署的鉴权与 TLS 缺口）。这些都写在仓库里而不是作者脑子里，项目才算交付完成。后续计划也应写触发条件而不是愿望清单：例如「需要持久化图执行时再设计 checkpointer」「公网部署前先做鉴权与限流」，让下一个人知道每件事为什么现在不做、什么时候该做。

### 仍依赖环境的检查

- 当前环境没有 Docker CLI 与守护进程，所以镜像没有实际构建，容器与卷重启也没有执行（第 11 周欠的那一项）；
- 没有发过真实的模型服务商请求。OpenAI 兼容客户端、重试、超时与错误映射用 MockTransport 与注入的客户端覆盖；运行时凭据仍由操作者提供；
- Compose 刻意只绑本地。公网部署仍需要鉴权、TLS、限流与外部密钥管理。

把没验的写明没验，和把验过的写清数字一样重要——验收清单最后一项保持未勾，就是这个道理。

## 动手练习

1. 跑配套示例，练习语义化版本与发布清单核对：

   ```bash
   python app-lab/06-logging-deploy/main.py
   ```

   预期输出断言通过一行。给清单加一项你自己项目的检查（比如「更新日志已写」），确认未就绪时缺失项报得准确。

2. 项目任务要点（对应下方本周任务）：定稿 README、架构文档与五分钟演示指南；重跑最终评测并保存回归报告；加入经校验的结构化工作台数据与确定性 HTML 生成器；构建静态工作台、接上 GitHub Actions 的 Pages 部署并验证 HTTP 200；最后完成总验收、发布文档与交接。

3. 陌生人测试（约 30 分钟）：假装第一次见这个项目，只看 `README.md` 从零走一遍安装、启动、发一个请求、跑测试。记录每处卡壳或需要猜的地方——这些就是 README 的待修项。走完再对照路线图的 README 十项清单逐项打勾，缺哪项补哪项。

4. 重跑最终验证：依次执行本节「运行与验证」的五条命令（输出到临时目录，不要覆盖仓库报告），把得到的数字与 `docs/reports/week12-final-verification.md` 对照。预期：测试、评测、RAG、一致性、部署五组数字一致；若不一致，先判断是环境差异还是真回归，并记录判断依据。

5. 改数据不改页面：在副本里把 `progress.json` 某项任务状态改掉，跑 `python -m app.workbench --data <副本> --output <临时输出>` 重新生成，确认页面随数据变化；再故意把一个已完成任务的 Issue 号删掉，确认生成器在校验阶段就拒绝且不回显文件内容。最后跑 `--check` 体会过期检查如何工作。

6. 五分钟演示演练：照 `docs/demo.md` 计时走一遍，目标五分钟内完成健康检查、多步任务与追踪、流式、审批幂等、RAG 与 MCP、编排切换、验证命令七段。哪一段超时或输出与文档不符，就回头修文档或代码——演示走不通的项目，交接一定出问题。

## 常见坑

- **README 与实际对不上**：命令改了、数字旧了，新读者第一步就卡住。收尾时照着 README 从零走一遍。
- **验证数字凭印象写**：测试数、评测分数必须来自真实运行记录，没跑就写没跑，不猜。
- **手写工作台页面**：状态散落在 HTML 里，改一处漏一处。数据结构化、页面生成，改数据重新生成即可。
- **生成物不提交或不核对**：页面与数据脱节，线上看到的是旧状态。CI 里重新生成并比对，过期就红。
- **把未验项藏起来**：依赖环境的检查没跑就明说，验收清单留空项，比假装全绿可信得多。
- **版本号随手涨**：功能、修复、破坏性变更对应不同的位，规则先定好再发版。

- **只更新代码不更新状态数据**：任务做完了但 `progress.json` 没改，工作台展示的还是旧状态。状态数据与代码同仓提交，改完重新生成并跑 `--check`。
- **报告数字抄旧的**：评测与测试数字必须来自本次真实运行；抄上一周的数字，回归就被藏起来了。报告文件带日期与 JSON 原始数据，就是为了可复查。
- **演示依赖真实密钥**：演示若要先申请 API 密钥才能跑，评审者第一步就放弃。mock 模式离线可跑是刻意设计，真实服务商路径单独说明。
- **流水线权限过大**：构建段就拿部署权限，供应链风险面变大。verify 只读、build 只传产物、deploy 才写 Pages，权限按段最小化。
- **把限制写成脚注藏起来**：未验项要出现在验收清单与限制章节的显眼处，并保持未勾；藏起来的限制会在接手者最不设防的时候爆出来。
- **收尾顺手加功能**：最后一周加新功能会让评测基线、文档与演示同时过期。收尾阶段只修不一致，不扩范围；新想法记进后续计划并写触发条件。

## 验收标准

路线图对第 12 周的最终验收是十二条能力要求，落到本项目即下方验收清单。逐条判断口径如下：

- **陌生人能启动**：只看 `README.md` 能完成安装、启动与第一次请求，不需要问作者；命令可复制、预期输出写明。
- **测试与评测齐备**：完整离线套件通过（370 个），固定 25 项评测与对比报告在 `docs/reports/`，相对基线无回归；RAG 评测与框架一致性数字齐全。
- **核心能力逐项可用**：多步工具调用与关联、SSE 流式与断开取消、会话/任务/审批/追踪/成本持久化、RAG 引用与拒答、MCP 工具发现与调用、两种编排一致、超时重试幂等日志取消追踪——每一项都有代码、测试与演示段落对应，而不是只在文档里声称。
- **工作台可重复生成**：`progress.json` 经 schema 校验，页面确定性生成，`--check` 能发现过期，Pages 流水线三段跑通且线上 URL 返回 HTTP 200。
- **限制诚实标注**：真实服务商请求与 Docker 实机构建未在本环境运行，验收清单对应项未勾，离线覆盖方式与补验方法写明。
- **可交接**：架构、演示、验证、状态、限制与后续触发条件都在仓库文档里；接手者的问题能在仓库内找到答案。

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
