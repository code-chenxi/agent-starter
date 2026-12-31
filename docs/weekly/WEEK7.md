# 第 7 周：最小 RAG

参考：配套代码 `weekly-lab/week07/main.py`；项目代码位置 `app/rag/`，评估语料在 `evaluation/rag_corpus/`。本文为原创表述，例子自写。

周期：2026-12-19。预算：4–5 小时。目标：检索本地 Markdown 知识并保留确定性的出处，生成有依据的回答；文档里证据不足时明确拒答。

**状态：已完成。** 全部 5 项任务与 5 项验收检查已于 2026-12-19 通过，共 **161 个离线测试**。

## 本节目标

- 能说清 RAG 的基本链路：加载文档 → 切块 → 检索 → 带引用生成 → 证据不足时拒答；
- 能安全地加载本地 Markdown：防路径逃逸、跳过隐藏路径、忽略空文件；
- 能理解切块为什么要保留来源、标题与字符偏移，以及块编号为什么要稳定；
- 能解释 BM25 与中文双字组分词（bigram）如何配合完成词法检索；
- 能校验回答里的引用标记，无效引用要剔除、没有证据要拒答而不是编造。

## 概念讲解

### 检索流水线五步

1. `load_markdown_documents` 递归读取 UTF-8 编码的 Markdown，跳过隐藏路径，忽略空白文件，并拒绝逃逸出知识库根目录的符号链接。最后一条是安全边界：知识目录里若混进一个指向外部文件的链接，加载器不能顺着它读到目录之外的东西。
2. `chunk_document` 把文档切成块，切块时追踪围栏代码块、章节与标题、精确的字符偏移，并生成由内容派生的稳定编号。长章节用有界窗口切分，窗口之间带可配置的重叠，避免一句话被切口劈成两半后两边都检索不到。编号由内容派生意味着同一份文档每次切出的块编号一致，引用和评估结果才能对得上。
3. `BM25Retriever` 做分词与排序：拉丁词按词切分，中文按双字组（bigram）切分，去掉常见英文停用词，再用 BM25 打分排序；同分时按块编号打破平局，保证结果顺序确定、可复现。
4. `RagService` 把最多 top-k 个带编号的来源发给真实模型客户端；离线 mock 模式下则直接从排名第一的块里抽取式地拼出确定性回答，不访问网络。
5. 回答里的引用标记会对照实际检索到的来源逐个校验：无效标记被移除；如果模型一个引用都没给，响应会附上排名第一的检索来源；检索为空时直接返回 `insufficient_evidence`，根本不调用模型。

这一阶段刻意停留在词法检索：不需要 embedding 模型、向量数据库、混合检索或重排器。先把「找得到、引得准、没证据就拒答」这条链路做扎实，再谈语义检索。

### 为什么中文用双字组

英文天然以空格分词，中文没有。引入分词词典之前，一个简单有效的办法是把中文切成相邻两字一组（bigram）：「评估成本」切成「评估」「估成」「成本」。查询和文档用同一套切法，词面重叠就能命中，不需要维护词典。代价是切法粗糙、没有中文停用词表，常见虚词也会参与打分——这是当前实现的已知局限之一。

### 接口与状态

- `GET /knowledge/status` 报告 `ready`、`empty` 或 `unavailable`，外加文档数、块数与检索器设置；
- `POST /knowledge/query` 接受 `question` 与可选的 `top_k`（取值 `1–8`）；
- 能回答的查询返回 `status="answered"` 与 `citations` 列表，引用单独成字段，方便前端渲染出处；
- 无匹配的查询返回 `status="insufficient_evidence"` 且 `citations=[]`，明确拒答、不编造引用；
- 语料为空或缺失时返回 HTTP 409 `KNOWLEDGE_BASE_EMPTY`；来源不安全或不可读时返回 HTTP 503 `KNOWLEDGE_UNAVAILABLE`。

默认来源目录是 `knowledge/`，可用环境变量 `AGENT_KNOWLEDGE_DIR` 指定其他目录。仓库自带一个小的演示语料 `knowledge/quickstart.md`。

### 检索评估

`evaluation/rag_corpus/` 是一套多语言的固定语料，含多个文档与标题；`evaluation/rag_questions.json` 含 10 个固定问题：8 个可回答，标注了预期的来源与标题证据；2 个不可回答，专门检验拒答。报告记录 top-k 检索率、预期证据命中率、拒答准确率、每题延迟，以及排名第一的返回证据。把不可回答的问题也放进评估集，是为了防止系统「什么都敢答」——拒答能力同样需要被测量。

### 当前局限

- 检索是词法的，依赖词面重叠；没有共同词的改写说法可能被漏掉；
- 本地小语料每次查询都会重新加载，且没有文档上传接口；
- 停用词表只覆盖常见英文词；中文用字符双字组，没有中文停用词词典；
- 离线回答生成是抽取式的，不是独立的摘要器。

## 动手练习

先跑配套示例，体会最小 RAG 的检索与拒答：

```bash
python weekly-lab/week07/main.py
```

示例用词频给两篇内存文档打分：问「启动 端口」命中 `quickstart.md`，回答带上来源名；问「量子物理」无命中，直接返回无法回答。注意示例的分词把中文切成单字，项目实现则用双字组，对照着看能理解分词粒度对命中的影响。

再到项目里动手，任务要点如下：

1. 安全加载 Markdown 文档，构建保留来源的切块；
2. 构建支持中文的 BM25 检索器、摘要片段与引用；
3. 添加有依据的回答、引用校验、拒答与知识库接口；
4. 添加固定的 10 题检索评估与第 7 周基线；
5. 验证离线套件，并记录完整的 RAG 流程。

手动查一遍知识库状态与问答：

```bash
.venv/bin/python -m uvicorn app:app --reload

curl -s http://127.0.0.1:8000/knowledge/status
curl -s -X POST http://127.0.0.1:8000/knowledge/query \
  -H "content-type: application/json" \
  -d '{"question":"评估成本如何计算？","top_k":3}'
```

再问一个语料里肯定没有的问题，确认返回 `insufficient_evidence` 且引用列表为空。

## 常见坑

- **符号链接逃逸**：知识目录里的链接可能指向目录外文件，加载时必须校验真实路径仍在根目录内。
- **切块丢来源**：块不带文档名、标题与偏移，引用就无从核对；切块时把出处信息一并保存。
- **块编号不稳定**：用随机编号会让每次运行的引用和评估结果对不上；编号应由内容派生。
- **引用不校验**：模型可能编造不存在的引用标记；必须对照检索结果校验，无效的剔除。
- **没证据硬答**：检索为空时不要调用模型自由发挥，直接返回 `insufficient_evidence`。
- **只测可回答问题**：评估集要包含不可回答的问题，否则拒答能力退化了也看不出来。
- **指望词法检索懂改写**：没有共同词的同义说法会漏检，这是词法方案的固有边界，要心里有数。

## 本周任务

- [x] W07-T01（[Issue #117](https://github.com/code-chenxi/agent-starter/issues/117) /
  [PR #122](https://github.com/code-chenxi/agent-starter/pull/122)）安全加载
  Markdown 文档，构建保留来源的切块。
- [x] W07-T02（[Issue #118](https://github.com/code-chenxi/agent-starter/issues/118) /
  [PR #123](https://github.com/code-chenxi/agent-starter/pull/123)）构建支持中文的
  BM25 检索器、摘要片段与引用。
- [x] W07-T03（[Issue #119](https://github.com/code-chenxi/agent-starter/issues/119) /
  [PR #124](https://github.com/code-chenxi/agent-starter/pull/124)）添加有依据的
  回答、引用校验、拒答与知识库接口。
- [x] W07-T04（[Issue #120](https://github.com/code-chenxi/agent-starter/issues/120) /
  [PR #125](https://github.com/code-chenxi/agent-starter/pull/125)）添加固定的
  10 题检索评估与第 7 周基线。
- [x] W07-T05（[Issue #121](https://github.com/code-chenxi/agent-starter/issues/121) /
  [PR #126](https://github.com/code-chenxi/agent-starter/pull/126)）验证离线套件，
  并记录完整的 RAG 流程。

## 验收清单

- [x] 可从可配置的知识目录加载 Markdown 文档。
- [x] 文档被切成确定性、保留来源的块，并用 BM25 检索。
- [x] 回答返回来源引用，接口把引用单独暴露成字段。
- [x] 10 个固定问题记录了检索与拒答结果。
- [x] 证据缺失时明确拒答，不编造引用。

## 运行与验证

运行检索评估并生成基线报告：

```bash
.venv/bin/python -m app.rag.evaluation \
  --json-output docs/reports/week7-rag-baseline.json \
  --markdown-output docs/reports/week7-rag-baseline.md
```

运行完整的离线测试套件：

```bash
.venv/bin/python -m pytest -q
```

2026-12-19 的验证结果：

- `161 passed`，只有既有的 Starlette/httpx 弃用警告；
- RAG 检索评估 `10/10` 通过；
- top-k 率 `8/8`、预期证据命中率 `8/8`、拒答准确率 `10/10`；
- 基线报告在 `docs/reports/week7-rag-baseline.md`。

## 小结

本周搭起了一条最小但完整的 RAG 链路：安全加载、保留出处的切块、中文双字组加 BM25 的词法检索、引用校验与证据不足时拒答，并用 10 题固定评估（含 2 题不可回答）量出了检索与拒答的基线。没有上向量库是刻意的——先把可核查的出处与拒答做对。
